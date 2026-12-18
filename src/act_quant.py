"""Имитация int8-активаций поверх квантованной GRU."""

import torch
import torch.nn as nn
import torch.nn.functional as F

from qat_model import fake_quantize_rows


def quant_dequant(value, scale, lo=-127.0, hi=127.0):
    return torch.clamp(torch.round(value / scale), lo, hi) * scale


class ActivationQuantGRU(nn.Module):
    """Обёртка: веса квантуются QAT-моделью, активации — заданным числом бит."""

    def __init__(self, base, act_bits=8):
        super().__init__()
        self.base = base
        self.act_bits = act_bits
        self.max_seq_len = base.max_seq_len
        self.vocab_size = base.vocab_size
        self.qmax = 2 ** (act_bits - 1) - 1
        self.h_scale = 1.0 / self.qmax
        with torch.no_grad():
            w_emb = fake_quantize_rows(base.tok_emb.weight, base.qbits)
            self.x_scale = float(w_emb.abs().max().clamp(min=1e-8) / self.qmax)

    def forward(self, idx):
        base = self.base
        w_emb = fake_quantize_rows(base.tok_emb.weight, base.qbits)
        w_ih = fake_quantize_rows(base.weight_ih, base.qbits)
        w_hh = fake_quantize_rows(base.weight_hh, base.qbits)

        x = quant_dequant(F.embedding(idx, w_emb), self.x_scale, -self.qmax, self.qmax)
        b, t = idx.shape
        gi_all = F.linear(x, w_ih)
        h = x.new_zeros(b, base.hidden_size)
        outputs = []
        hs = base.hidden_size
        for step in range(t):
            gi = gi_all[:, step]
            gh = F.linear(h, w_hh)
            r = torch.sigmoid(gi[:, :hs] + gh[:, :hs])
            z = torch.sigmoid(gi[:, hs:2 * hs] + gh[:, hs:2 * hs])
            n = torch.tanh(gi[:, 2 * hs:] + r * gh[:, 2 * hs:])
            r = quant_dequant(r, self.h_scale, 0, self.qmax)
            z = quant_dequant(z, self.h_scale, 0, self.qmax)
            n = quant_dequant(n, self.h_scale, -self.qmax, self.qmax)
            h = (1.0 - z) * n + z * h
            h = quant_dequant(h, self.h_scale, -self.qmax, self.qmax)
            outputs.append(h)
        out = torch.stack(outputs, dim=1)
        logits = out @ w_emb.T
        return logits
