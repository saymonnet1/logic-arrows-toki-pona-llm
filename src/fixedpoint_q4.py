#!/usr/bin/env python3
"""Целочисленный q4-эталон для v2: глобальный масштаб и только сдвиги.

Схема специально упрощена под движок:
- все веса имеют масштаб 1/4, q4 sign-magnitude;
- входные активации x — это те же q4-веса embedding (S_x=1/4);
- h имеет масштаб 1/4 (S_h=1/4, значения -4..4);
- пред-активации: S_pre=1/8, насыщение ±64;
- вклады x и h в пред-активации сдвигаются вправо на 1;
- вентили r,z квантуются в 0..4, n и h — в -4..4;
- выход для argmax — сырой dot-product без сдвигов.
"""

import json
import os
import sys

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from data import WindowDataset  # noqa: E402
from tokenizer import BOS, EOS, PAD, Tokenizer  # noqa: E402

WEIGHT_EXP = -2  # scale = 1/4
KX = 2  # S_x = 1/4
KH = 2  # S_h = 1/4
KPRE = 3  # S_pre = 1/8
PRE_CLAMP = 64
ACT_MAX = 4  # h,n в -4..4; r,z в 0..4


def round_shift_np(x, shift):
    x = np.asarray(x, dtype=np.int64)
    if shift <= 0:
        return x << (-shift)
    return (x + (1 << (shift - 1))) >> shift


def quantize_weight(weight, exp=WEIGHT_EXP):
    scale = 2.0 ** exp
    return torch.clamp(torch.round(weight.detach().float() / scale), -7, 7).to(torch.int64)


def build_luts():
    i = np.arange(-PRE_CLAMP, PRE_CLAMP + 1, dtype=np.float64)
    pre = i / 8.0
    sig = np.clip(np.round(4.0 / (1.0 + np.exp(-pre))), 0, ACT_MAX).astype(np.int64)
    tanh = np.clip(np.round(4.0 * np.tanh(pre)), -ACT_MAX, ACT_MAX).astype(np.int64)
    return sig, tanh


def load_q4_params(path):
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    state = ckpt["state_dict"]
    params = {
        "vocab_size": ckpt["vocab_size"],
        "hidden_size": ckpt["config"]["hidden_size"],
    }
    for name, key in (
        ("emb", "tok_emb.weight"),
        ("ih", "weight_ih"),
        ("hh", "weight_hh"),
    ):
        params[name + "_q"] = quantize_weight(state[key]).numpy()
    params["emb_real"] = params["emb_q"].astype(np.float64) * (2.0 ** WEIGHT_EXP)
    params["xq"] = params["emb_q"].copy()  # S_x совпадает с масштабом весов
    params["sig_lut"], params["tanh_lut"] = build_luts()
    return params


class Q4FixedPointGRU:
    def __init__(self, params):
        self.p = params
        self.hidden = params["hidden_size"]
        self.vocab = params["vocab_size"]
        self.qe = params["emb_q"]
        self.qi = params["ih_q"]
        self.qh = params["hh_q"]
        self.xq = params["xq"]
        self.sig_lut = params["sig_lut"]
        self.tanh_lut = params["tanh_lut"]

    def step_q(self, hq, xq_batch):
        """hq (B,H), xq_batch (B,H) int64 -> новый hq (B,H) int64."""
        araw = xq_batch @ self.qi.T
        braw = hq @ self.qh.T
        pa = round_shift_np(araw, 1)  # e=-2, kpre=3, kx=2 -> right shift 1
        pb = round_shift_np(braw, 1)  # e=-2, kpre=3, kh=2 -> right shift 1
        hs = self.hidden
        pr = np.clip(pa[:, :hs] + pb[:, :hs], -PRE_CLAMP, PRE_CLAMP)
        pz = np.clip(pa[:, hs:2 * hs] + pb[:, hs:2 * hs], -PRE_CLAMP, PRE_CLAMP)
        r = self.sig_lut[pr + PRE_CLAMP]
        z = self.sig_lut[pz + PRE_CLAMP]
        pn = np.clip(
            pa[:, 2 * hs:] + round_shift_np(r * pb[:, 2 * hs:], 2),
            -PRE_CLAMP,
            PRE_CLAMP,
        )
        n = self.tanh_lut[pn + PRE_CLAMP]
        num = (4 - z) * n + z * hq
        hnew = np.clip(round_shift_np(num, 2), -ACT_MAX, ACT_MAX)
        return hnew

    def logits_from_h(self, hq):
        """Логиты для PPL: вещественные q4-веса и float-сложение."""
        return (hq.astype(np.float64) * 0.25) @ self.qe.T * 0.25

    def forward_logits(self, ids):
        ids = np.asarray(ids)
        n = ids.shape[0]
        out = []
        for start in range(0, n, 64):
            batch = ids[start:start + 64]
            b, t = batch.shape
            hq = np.zeros((b, self.hidden), dtype=np.int64)
            logits = []
            for step in range(t):
                hq = self.step_q(hq, self.xq[batch[:, step]])
                logits.append(self.logits_from_h(hq))
            out.append(np.stack(logits, axis=1).astype(np.float32))
        return np.concatenate(out, axis=0)

    def token_scores(self, hq):
        """Оценки для argmax: сырой dot-product."""
        return hq @ self.qe.T

    def greedy_generate(self, tokenizer, prompt_ids=(), max_new_tokens=32):
        hq = np.zeros((1, self.hidden), dtype=np.int64)
        for token in [BOS] + list(prompt_ids):
            hq = self.step_q(hq, self.xq[np.array([token])])
        generated = []
        for _ in range(max_new_tokens):
            scores = self.token_scores(hq)[0].copy()
            scores[PAD] = -(1 << 60)
            scores[BOS] = -(1 << 60)
            nxt = int(np.argmax(scores))
            if nxt == EOS:
                break
            generated.append(nxt)
            hq = self.step_q(hq, self.xq[np.array([nxt])])
        return generated


def evaluate(params):
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    val_stream = torch.load(
        os.path.join(ROOT, "data", "v2_processed", "val_ids.pt"), weights_only=True
    )
    loader = DataLoader(WindowDataset(val_stream, 16), batch_size=64, shuffle=False)
    ref = Q4FixedPointGRU(params)
    total_loss = 0.0
    total_tokens = 0
    for x, y in loader:
        logits = torch.from_numpy(ref.forward_logits(x.numpy())).float()
        loss = F.cross_entropy(logits.reshape(-1, ref.vocab), y.reshape(-1), reduction="sum")
        total_loss += loss.item()
        total_tokens += y.numel()
    ppl = float(np.exp(min(total_loss / max(total_tokens, 1), 50.0)))
    sample = ref.greedy_generate(tokenizer, max_new_tokens=32)
    prompt = "toki pona li"
    prompt_ids = tokenizer.encode_tokens(prompt.split())
    prompt_sample = ref.greedy_generate(tokenizer, prompt_ids=prompt_ids, max_new_tokens=20)
    return {
        "scheme": {
            "weight_scale": 2.0 ** WEIGHT_EXP,
            "x_scale": 2.0 ** -KX,
            "h_scale": 2.0 ** -KH,
            "pre_scale": 2.0 ** -KPRE,
            "pre_clamp": PRE_CLAMP,
            "gate_qmax": ACT_MAX,
        },
        "valid_ppl_floatlogits": ppl,
        "sample_ids": sample,
        "prompt": prompt,
        "prompt_sample_ids": prompt_sample,
    }


def main():
    path = os.path.join(ROOT, "models", "gru_v2_qat4.pt")
    params = load_q4_params(path)
    from eval_fixedpoint import decode_ids

    result = evaluate(params)
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    result["sample"] = decode_ids(result["sample_ids"], tokenizer)
    result["prompt_sample"] = decode_ids(result["prompt_sample_ids"], tokenizer)
    out = os.path.join(ROOT, "results", "gru_v2_q4_fixedpoint.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
