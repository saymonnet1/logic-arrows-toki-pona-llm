"""QAT-версия крошечной GRU с 4-битными весами."""

import torch
import torch.nn as nn
import torch.nn.functional as F


def fake_quantize_rows(weight, qbits=4):
    """Симметричное гомогенное квантование по строкам со straight-through."""
    qmax = 2 ** (qbits - 1) - 1
    scale = weight.abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / qmax
    quantized = torch.clamp(torch.round(weight / scale), -qmax, qmax)
    dequantized = quantized * scale
    return weight + (dequantized - weight).detach()


class TinyGRUQAT(nn.Module):
    """GRU с ручным циклом, чтобы квантовать веса в forward."""

    def __init__(self, vocab_size, emb_dim=48, hidden_size=48, dropout=0.1,
                 qbits=4, quantize=True, max_seq_len=16):
        super().__init__()
        self.vocab_size = vocab_size
        self.emb_dim = emb_dim
        self.hidden_size = hidden_size
        self.qbits = qbits
        self.quantize = quantize
        self.max_seq_len = max_seq_len
        self.tok_emb = nn.Embedding(vocab_size, emb_dim)
        self.weight_ih = nn.Parameter(torch.empty(3 * hidden_size, emb_dim))
        self.weight_hh = nn.Parameter(torch.empty(3 * hidden_size, hidden_size))
        self.drop = nn.Dropout(dropout)
        nn.init.normal_(self.tok_emb.weight, mean=0.0, std=0.02)
        nn.init.normal_(self.weight_ih, mean=0.0, std=0.02)
        nn.init.normal_(self.weight_hh, mean=0.0, std=0.02)

    @classmethod
    def from_float_checkpoint(cls, checkpoint, qbits=4, quantize=True):
        cfg = checkpoint["config"]
        model = cls(
            vocab_size=checkpoint["vocab_size"],
            emb_dim=cfg["emb_dim"],
            hidden_size=cfg["hidden_size"],
            dropout=cfg.get("dropout", 0.1),
            qbits=qbits,
            quantize=quantize,
            max_seq_len=cfg.get("max_seq_len", 16),
        )
        state = checkpoint["state_dict"]
        with torch.no_grad():
            model.tok_emb.weight.copy_(state["tok_emb.weight"])
            model.weight_ih.copy_(state["gru.weight_ih_l0"])
            model.weight_hh.copy_(state["gru.weight_hh_l0"])
        return model

    def quantized_weights(self):
        """Вернуть (q, scale) для экспорта/фиксированной арифметики."""
        if self.qbits != 4:
            raise ValueError("экспорт пока рассчитан на 4 бита")
        out = {}
        qmax = 7
        for name, weight in (
            ("embedding", self.tok_emb.weight),
            ("weight_ih", self.weight_ih),
            ("weight_hh", self.weight_hh),
        ):
            scale = weight.detach().abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / qmax
            q = torch.clamp(torch.round(weight.detach() / scale), -qmax, qmax).to(torch.int8)
            out[name] = (q, scale.squeeze(1).to(torch.float32))
        return out

    def forward(self, idx):
        w_emb = fake_quantize_rows(self.tok_emb.weight, self.qbits) if self.quantize else self.tok_emb.weight
        w_ih = fake_quantize_rows(self.weight_ih, self.qbits) if self.quantize else self.weight_ih
        w_hh = fake_quantize_rows(self.weight_hh, self.qbits) if self.quantize else self.weight_hh

        x = self.drop(F.embedding(idx, w_emb))
        b, t = idx.shape
        gi_all = F.linear(x, w_ih)
        h = x.new_zeros(b, self.hidden_size)
        outputs = []
        for step in range(t):
            gi = gi_all[:, step]
            gh = F.linear(h, w_hh)
            r = torch.sigmoid(gi[:, :self.hidden_size] + gh[:, :self.hidden_size])
            z = torch.sigmoid(gi[:, self.hidden_size:2 * self.hidden_size]
                              + gh[:, self.hidden_size:2 * self.hidden_size])
            n = torch.tanh(gi[:, 2 * self.hidden_size:]
                           + r * gh[:, 2 * self.hidden_size:])
            h = (1.0 - z) * n + z * h
            outputs.append(h)
        out = torch.stack(outputs, dim=1)
        return out @ w_emb.T
