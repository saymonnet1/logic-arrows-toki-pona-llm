#!/usr/bin/env python3
"""Оценить целочисленный fixed-point эталон GRU на валидации."""

import argparse
import json
import math
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from data import WindowDataset, load_stream  # noqa: E402
from fixedpoint import FixedPointGRU, load_qat_params  # noqa: E402
from tokenizer import Tokenizer, normalize_text  # noqa: E402


def format_tokens(tokens):
    text = ""
    for token in tokens:
        if token in {".", "!", "?", ",", ";", ":"}:
            text += token
        else:
            if text and not text.endswith(" "):
                text += " "
            text += token
    return text.strip()


def decode_ids(ids, tokenizer):
    tokens = []
    for idx in ids:
        token = tokenizer.itos[int(idx)]
        if token == "<eos>":
            break
        if token in ("<pad>", "<bos>"):
            continue
        tokens.append(token)
    return format_tokens(tokens)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=512)
    parser.add_argument("--batch-size", type=int, default=64)
    args = parser.parse_args()

    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "tokenizer.json"))
    params = load_qat_params(os.path.join(ROOT, "models", "gru_qat4.pt"))
    model = FixedPointGRU(params)

    ds = WindowDataset(load_stream("val"), 16)
    n = min(args.limit, len(ds))
    inputs = np.stack([ds[i][0].numpy() for i in range(n)], axis=0)
    targets = np.stack([ds[i][1].numpy() for i in range(n)], axis=0)

    logits = model.forward_logits(inputs, batch_size=args.batch_size)
    loss = torch.nn.functional.cross_entropy(
        torch.from_numpy(logits.reshape(-1, params["vocab_size"])).float(),
        torch.from_numpy(targets.reshape(-1)).long(),
        reduction="mean",
    ).item()
    ppl = math.exp(min(loss, 50))

    sample = []
    for prompt, seed in (("", 0), ("mi wile", 123)):
        prompt_ids = tokenizer.encode_tokens(normalize_text(prompt)) if prompt else []
        generated = model.greedy_generate(tokenizer, prompt_ids=prompt_ids, max_new_tokens=32)
        sample.append({"prompt": prompt, "text": decode_ids(generated, tokenizer)})

    print(f"fixed-point PPL on {n} windows: {ppl:.2f}")
    for item in sample:
        print(f"[{item['prompt']}] {item['text']}")

    with open(os.path.join(ROOT, "results", "gru_qat4_fixedpoint.json"), "w", encoding="utf-8") as f:
        json.dump(
            {
                "evaluated_windows": n,
                "val_loss": loss,
                "val_ppl": ppl,
                "samples": sample,
                "activation_scales": {
                    "x": model.S_x,
                    "h": model.S_h,
                    "pre": model.S_pre,
                },
            },
            f,
            ensure_ascii=False,
            indent=2,
        )


if __name__ == "__main__":
    main()
