#!/usr/bin/env python3
"""Целочисленный q4-эталон для v2: степени двойки, только сдвиги.

Веса квантуются по строкам с масштабом 2^e, e — целое.
Активации q4 со сдвигами:
- x: S_x = 1/4 (kx=2), значения x_q предвычислены для каждого токена;
- h: S_h = 1/8 (kh=3);
- пред-активации: S_pre = 1/8 (kpre=3), насыщение на ±64.

Это не тот int8-эталон из fixedpoint.py: здесь именно та схема, которую
предполагается реализовать на v2 (q4-активации, сдвиги, LUT).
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

HIDDEN = 16
VOCAB = 128
KX = 2  # S_x = 2^-2 = 1/4
KH = 3  # S_h = 2^-3 = 1/8
KPRE = 3  # S_pre = 2^-3 = 1/8
PRE_CLAMP = 64


def round_shift_np(x, shift):
    x = np.asarray(x, dtype=np.int64)
    if shift <= 0:
        return x << (-shift)
    return (x + (1 << (shift - 1))) >> shift


def round_shift_t(x, shift):
    if shift <= 0:
        return x << (-shift)
    return (x + (1 << (shift - 1))) >> shift


def pow2_quantize_rows(weight):
    """Вернуть q4-веса [-7,7] и целочисленные показатели e масштаба 2^e."""
    weight = weight.detach().float()
    amax = weight.abs().amax(dim=1, keepdim=True).clamp(min=1e-12)
    e = torch.ceil(torch.log2(amax / 7.0))
    scale = torch.pow(2.0, e)
    q = torch.clamp(torch.round(weight / scale), -7, 7).to(torch.int64)
    return q, e.squeeze(1).to(torch.int64)


def build_luts():
    i = np.arange(-PRE_CLAMP, PRE_CLAMP + 1, dtype=np.float64)
    pre = i / 8.0
    sig = np.clip(np.round(8.0 / (1.0 + np.exp(-pre))), 0, 7).astype(np.int64)
    tanh = np.clip(np.round(8.0 * np.tanh(pre)), -7, 7).astype(np.int64)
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
        q, e = pow2_quantize_rows(state[key])
        params[name + "_q"] = q.numpy()
        params[name + "_e"] = e.numpy()
    emb_real = params["emb_q"].astype(np.float64) * (2.0 ** params["emb_e"])[:, None]
    params["emb_real"] = emb_real
    params["xq"] = np.clip(
        np.round(emb_real / (2.0 ** (-KX))), -7, 7
    ).astype(np.int64)
    params["sig_lut"], params["tanh_lut"] = build_luts()
    return params


class Q4FixedPointGRU:
    def __init__(self, params):
        self.p = params
        self.hidden = params["hidden_size"]
        self.vocab = params["vocab_size"]
        self.xq = params["xq"]
        self.qe = params["emb_q"]
        self.qi = params["ih_q"]
        self.qh = params["hh_q"]
        self.ee = params["emb_e"]
        self.ei = params["ih_e"]
        self.eh = params["hh_e"]
        self.sig_lut = params["sig_lut"]
        self.tanh_lut = params["tanh_lut"]

    def step_q(self, hq, xq_batch):
        """hq (B,H), xq_batch (B,H) int64 -> новый hq (B,H) int64."""
        araw = xq_batch @ self.qi.T
        braw = hq @ self.qh.T
        sa = self.ei + (KPRE - KX)
        sb = self.eh + (KPRE - KH)
        pa = np.empty_like(araw)
        pb = np.empty_like(braw)
        for r in range(araw.shape[1]):
            pa[:, r] = round_shift_np(araw[:, r], -int(sa[r]))
            pb[:, r] = round_shift_np(braw[:, r], -int(sb[r]))
        hs = self.hidden
        pr = np.clip(pa[:, :hs] + pb[:, :hs], -PRE_CLAMP, PRE_CLAMP)
        pz = np.clip(pa[:, hs:2 * hs] + pb[:, hs:2 * hs], -PRE_CLAMP, PRE_CLAMP)
        r = self.sig_lut[pr + PRE_CLAMP]
        z = self.sig_lut[pz + PRE_CLAMP]
        pn = np.clip(
            pa[:, 2 * hs:] + round_shift_np(r * pb[:, 2 * hs:], 3),
            -PRE_CLAMP,
            PRE_CLAMP,
        )
        n = self.tanh_lut[pn + PRE_CLAMP]
        num = (8 - z) * n + z * hq
        hnew = np.clip(round_shift_np(num, 3), -7, 7)
        return hnew

    def logits_from_h(self, hq):
        """Обучающие/валидационные логиты из целого h (float, для PPL)."""
        return (hq.astype(np.float64) * (2.0 ** (-KH))) @ (self.qe * (2.0 ** self.ee)[:, None]).T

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
        """Целые оценки для argmax: общий множитель 2^6."""
        hq = np.asarray(hq)
        raw = hq @ self.qe.T
        scores = []
        for v in range(self.vocab):
            shift = int(self.ee[v]) + 3
            scores.append(raw[:, v] << shift)
        return np.stack(scores, axis=1)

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
        "vs": {
            "kx": KX,
            "kh": KH,
            "kpre": KPRE,
            "pre_clamp": PRE_CLAMP,
        },
        "valid_ppl_floatlogits": ppl,
        "sample_ids": sample,
        "prompt": prompt,
        "prompt_sample_ids": prompt_sample,
        "weight_exponents": {
            "emb": [int(params["emb_e"].min()), int(params["emb_e"].max())],
            "ih": [int(params["ih_e"].min()), int(params["ih_e"].max())],
            "hh": [int(params["hh_e"].min()), int(params["hh_e"].max())],
        },
    }


def main():
    path = os.path.join(ROOT, "models", "gru_v2_qat4.pt")
    params = load_q4_params(path)
    # Для читаемого примера используем decode из eval_fixedpoint.
    from eval_fixedpoint import decode_ids

    result = evaluate(params)
    if result.get("sample_ids") is not None:
        tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
        result["sample"] = decode_ids(result["sample_ids"], tokenizer)
        result["prompt_sample"] = decode_ids(result["prompt_sample_ids"], tokenizer)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    with open(os.path.join(ROOT, "results", "gru_v2_q4_fixedpoint.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
