"""Две крошечные языковые модели: causal Transformer и GRU."""

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


class CausalSelfAttention(nn.Module):
    def __init__(self, d_model, n_heads, dropout=0.1):
        super().__init__()
        assert d_model % n_heads == 0
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.proj = nn.Linear(d_model, d_model, bias=False)
        self.attn_drop = nn.Dropout(dropout)
        self.out_drop = nn.Dropout(dropout)

    def forward(self, x):
        b, t, d = x.shape
        qkv = self.qkv(x)
        q, k, v = qkv.split(d, dim=-1)
        q = q.view(b, t, self.n_heads, self.head_dim).transpose(1, 2)
        k = k.view(b, t, self.n_heads, self.head_dim).transpose(1, 2)
        v = v.view(b, t, self.n_heads, self.head_dim).transpose(1, 2)

        att = (q @ k.transpose(-2, -1)) * (self.head_dim ** -0.5)
        mask = torch.triu(torch.ones(t, t, device=x.device, dtype=torch.bool), diagonal=1)
        att = att.masked_fill(mask, float("-inf"))
        att = F.softmax(att, dim=-1)
        att = self.attn_drop(att)

        out = att @ v
        out = out.transpose(1, 2).contiguous().view(b, t, d)
        return self.out_drop(self.proj(out))


class TransformerBlock(nn.Module):
    def __init__(self, d_model, n_heads, d_ff, dropout=0.1):
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = CausalSelfAttention(d_model, n_heads, dropout)
        self.ln2 = nn.LayerNorm(d_model)
        self.mlp = nn.Sequential(
            nn.Linear(d_model, d_ff, bias=False),
            nn.GELU(),
            nn.Linear(d_ff, d_model, bias=False),
        )
        self.mlp_drop = nn.Dropout(dropout)

    def forward(self, x):
        x = x + self.attn(self.ln1(x))
        x = x + self.mlp_drop(self.mlp(self.ln2(x)))
        return x


class TinyTransformerLM(nn.Module):
    def __init__(self, vocab_size, d_model=32, n_layers=2, n_heads=4,
                 d_ff=64, max_seq_len=16, dropout=0.1):
        super().__init__()
        self.vocab_size = vocab_size
        self.d_model = d_model
        self.max_seq_len = max_seq_len
        self.tok_emb = nn.Embedding(vocab_size, d_model)
        self.pos_emb = nn.Embedding(max_seq_len, d_model)
        self.drop = nn.Dropout(dropout)
        self.blocks = nn.ModuleList([
            TransformerBlock(d_model, n_heads, d_ff, dropout)
            for _ in range(n_layers)
        ])
        self.ln_f = nn.LayerNorm(d_model)
        self.apply(self._init_weights)

    @staticmethod
    def _init_weights(module):
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(self, idx):
        b, t = idx.shape
        pos = torch.arange(t, device=idx.device)
        x = self.tok_emb(idx) + self.pos_emb(pos)[None, :, :]
        x = self.drop(x)
        for block in self.blocks:
            x = block(x)
        x = self.ln_f(x)
        # Tied output head.
        return x @ self.tok_emb.weight.T


class TinyGRULM(nn.Module):
    def __init__(self, vocab_size, emb_dim=48, hidden_size=48, num_layers=1,
                 dropout=0.1, tie_weights=True, max_seq_len=16):
        super().__init__()
        if tie_weights and emb_dim != hidden_size:
            raise ValueError("tie_weights требует emb_dim == hidden_size")
        self.vocab_size = vocab_size
        self.emb_dim = emb_dim
        self.hidden_size = hidden_size
        self.tie_weights = tie_weights
        self.max_seq_len = max_seq_len
        self.tok_emb = nn.Embedding(vocab_size, emb_dim)
        self.drop = nn.Dropout(dropout)
        self.gru = nn.GRU(
            emb_dim, hidden_size, num_layers=num_layers, batch_first=True,
            bias=False, dropout=dropout if num_layers > 1 else 0.0,
        )
        if not tie_weights:
            self.head = nn.Linear(hidden_size, vocab_size, bias=False)
        else:
            self.head = None
        self.apply(self._init_weights)

    @staticmethod
    def _init_weights(module):
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(self, idx):
        x = self.drop(self.tok_emb(idx))
        out, _ = self.gru(x)
        if self.tie_weights:
            return out @ self.tok_emb.weight.T
        return self.head(out)


def count_parameters(model):
    return sum(p.numel() for p in model.parameters())


def model_config(name):
    """Вернуть конфигурацию прототипа по имени."""
    if name == "transformer":
        return {
            "kind": "transformer",
            "d_model": 32,
            "n_layers": 2,
            "n_heads": 4,
            "d_ff": 64,
            "max_seq_len": 16,
            "dropout": 0.1,
        }
    if name == "gru":
        return {
            "kind": "gru",
            "emb_dim": 48,
            "hidden_size": 48,
            "num_layers": 1,
            "dropout": 0.1,
            "tie_weights": True,
            "max_seq_len": 16,
        }
    raise ValueError(f"неизвестная модель: {name}")


def make_model(name, vocab_size, **overrides):
    cfg = model_config(name)
    kind = cfg.pop("kind")
    cfg.update(overrides)
    cfg["vocab_size"] = vocab_size
    if kind == "transformer":
        return TinyTransformerLM(**cfg), cfg
    return TinyGRULM(**cfg), cfg
