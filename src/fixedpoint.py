"""Целочисленный (fixed-point) эталон GRU для будущего порта на v2.

Веса: q4 с масштабом строки Q16.
Активации: int8, S_x=1/64, S_h=1/128.
Пред-активации: S_pre=1/8, LUT sigmoid/tanh с насыщением при |pre|>=8.
Все умножения и сдвиги в основной части — целочисленные.
"""

import numpy as np
import torch


def round_shift(x, shift):
    if shift <= 0:
        return x << (-shift)
    return (x + (1 << (shift - 1))) >> shift


def load_qat_params(path):
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    state = ckpt["state_dict"]
    params = {}
    for name, key in (
        ("emb", "tok_emb.weight"),
        ("ih", "weight_ih"),
        ("hh", "weight_hh"),
    ):
        weight = state[key].detach().float()
        scale = weight.abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / 7.0
        scale_q = torch.round(scale.squeeze(1) * 65536.0).to(torch.int64)
        # Реквантуем с тем же Q16-масштабом, который будет храниться на v2.
        q = torch.clamp(torch.round(weight / (scale_q[:, None].float() / 65536.0)), -7, 7)
        params[name + "_q"] = q.to(torch.int64).numpy()
        params[name + "_scale_q"] = scale_q.numpy()
    params["vocab_size"] = ckpt["vocab_size"]
    params["hidden_size"] = ckpt["config"]["hidden_size"]
    return params


def build_luts():
    i = np.arange(-64, 65, dtype=np.float64)
    pre = i / 8.0
    sig = np.clip(np.round(128.0 / (1.0 + np.exp(-pre))), 0, 127).astype(np.int64)
    tanh = np.clip(np.round(128.0 * np.tanh(pre)), -127, 127).astype(np.int64)
    return sig, tanh


class FixedPointGRU:
    def __init__(self, params, act_bits=8, sp=3):
        self.p = params
        self.hidden = params["hidden_size"]
        self.vocab = params["vocab_size"]
        self.sig_lut, self.tanh_lut = build_luts()
        self.S_h = 1.0 / 128.0
        self.S_x = 1.0 / 64.0
        self.S_pre = 1.0 / 8.0
        self.shift_x = 10  # 16 - 6
        self.shift_ih = 19  # 16 + 6 - 3
        self.shift_hh = 20  # 16 + 7 - 3

    def embed_int(self, ids):
        q = self.p["emb_q"][ids]
        s = self.p["emb_scale_q"][ids]
        x = round_shift(q * s[..., None], self.shift_x)
        return np.clip(x, -127, 127)

    def step(self, h, x):
        """x: (B,H) int, h: (B,H) int -> новый h (B,H) int."""
        q_ih = self.p["ih_q"]
        q_hh = self.p["hh_q"]
        s_ih = self.p["ih_scale_q"]
        s_hh = self.p["hh_scale_q"]
        hs = self.hidden

        gi = x @ q_ih.T
        gh = h @ q_hh.T
        a = round_shift(gi * s_ih[None, :], self.shift_ih)
        b = round_shift(gh * s_hh[None, :], self.shift_hh)

        pre_r = np.clip(a[:, :hs] + b[:, :hs], -64, 64)
        pre_z = np.clip(a[:, hs:2 * hs] + b[:, hs:2 * hs], -64, 64)
        r = self.sig_lut[pre_r + 64]
        z = self.sig_lut[pre_z + 64]
        pre_n = a[:, 2 * hs:] + round_shift(r * b[:, 2 * hs:], 7)
        pre_n = np.clip(pre_n, -64, 64)
        n = self.tanh_lut[pre_n + 64]

        h_new = round_shift((128 - z) * n + z * h, 7)
        return np.clip(h_new, -127, 127)

    def logits_from_h(self, h):
        """h: (B,H) -> (B,V) float32, только для оценки качества."""
        q = self.p["emb_q"]
        s = self.p["emb_scale_q"]
        d = h @ q.T
        return (d * s[None, :]) * (self.S_h / 65536.0)

    def forward_logits(self, ids, batch_size=64):
        ids = np.asarray(ids)
        n = ids.shape[0]
        out = []
        for start in range(0, n, batch_size):
            batch = ids[start:start + batch_size]
            b, t = batch.shape
            x = self.embed_int(batch)
            h = np.zeros((b, self.hidden), dtype=np.int64)
            logits = []
            for step in range(t):
                h = self.step(h, x[:, step])
                logits.append(self.logits_from_h(h))
            out.append(np.stack(logits, axis=1).astype(np.float32))
        return np.concatenate(out, axis=0)

    def greedy_generate(self, tokenizer, prompt_ids=(), max_new_tokens=32):
        from tokenizer import EOS, PAD, BOS

        h = np.zeros((1, self.hidden), dtype=np.int64)
        ids = [BOS] + list(prompt_ids)
        for token in ids:
            x = self.embed_int(np.array([[token]], dtype=np.int64))
            h = self.step(h, x[:, 0])
        generated = []
        for _ in range(max_new_tokens):
            d = h @ self.p["emb_q"].T
            score = d[0] * self.p["emb_scale_q"]
            score[PAD] = -(1 << 60)
            score[BOS] = -(1 << 60)
            next_id = int(np.argmax(score))
            if next_id == EOS:
                break
            generated.append(next_id)
            x = self.embed_int(np.array([[next_id]], dtype=np.int64))
            h = self.step(h, x[:, 0])
        return generated
