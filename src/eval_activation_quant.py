#!/usr/bin/env python3
"""Оценить GRU с 4-битными весами и int8-активациями."""

import argparse
import json
import math
import os
import sys

import torch
from torch.utils.data import DataLoader

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from act_quant import ActivationQuantGRU  # noqa: E402
from data import WindowDataset, load_stream  # noqa: E402
from evaluate import evaluate_loss, generate  # noqa: E402
from qat_model import TinyGRUQAT  # noqa: E402
from tokenizer import Tokenizer  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--act-bits", type=int, default=8)
    args = parser.parse_args()
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "tokenizer.json"))
    ckpt = torch.load(os.path.join(ROOT, "models", "gru_qat4.pt"), map_location="cpu", weights_only=False)
    base = TinyGRUQAT(
        vocab_size=ckpt["vocab_size"],
        emb_dim=ckpt["config"]["emb_dim"],
        hidden_size=ckpt["config"]["hidden_size"],
        dropout=ckpt["config"].get("dropout", 0.1),
        qbits=ckpt["qbits"],
        quantize=True,
        max_seq_len=ckpt["config"].get("max_seq_len", 16),
    )
    base.load_state_dict(ckpt["state_dict"])
    base.eval()
    model = ActivationQuantGRU(base, act_bits=args.act_bits)
    model.eval()

    val_loader = DataLoader(WindowDataset(load_stream("val"), base.max_seq_len), batch_size=64, shuffle=False)
    loss = evaluate_loss(model, val_loader, base.vocab_size)
    ppl = math.exp(min(loss, 50))
    sample = generate(model, tokenizer, max_new_tokens=32, temperature=0.8, top_k=40, seed=0)
    print(f"q4 weights + int{args.act_bits} activations: PPL={ppl:.2f}")
    print("sample:", sample)
    with open(os.path.join(ROOT, "results", f"gru_qat4_int{args.act_bits}act.json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "val_loss": loss,
                "val_ppl": ppl,
                "act_bits": args.act_bits,
                "x_scale": model.x_scale,
                "h_scale": model.h_scale,
                "sample": sample,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )


if __name__ == "__main__":
    main()
