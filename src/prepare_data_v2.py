#!/usr/bin/env python3
"""Подготовить уменьшенный словарь (128 токенов) для v2-варианта GRU."""

import json
import os
import sys

import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from prepare_data import encode_stream, load_sentences  # noqa: E402
from tokenizer import Tokenizer  # noqa: E402

VOCAB_SIZE = 128


def main():
    train_sentences = load_sentences(os.path.join(ROOT, "data", "train.parquet"), shuffle=True)
    val_sentences = load_sentences(os.path.join(ROOT, "data", "validation.parquet"))
    tokenizer, _ = Tokenizer.build(train_sentences, VOCAB_SIZE)
    train_stream = encode_stream(train_sentences, tokenizer)
    val_stream = encode_stream(val_sentences, tokenizer)
    out_dir = os.path.join(ROOT, "data", "v2_processed")
    os.makedirs(out_dir, exist_ok=True)
    tokenizer.save(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    torch.save(train_stream, os.path.join(out_dir, "train_ids.pt"))
    torch.save(val_stream, os.path.join(out_dir, "val_ids.pt"))
    train_tokens = sum(len(s) for s in train_sentences)
    val_tokens = sum(len(s) for s in val_sentences)
    known = set(tokenizer.stoi) - {"<pad>", "<bos>", "<eos>", "<unk>", "<num>"}
    train_unknown = sum(1 for s in train_sentences for t in s if t not in known and t != "<num>")
    val_unknown = sum(1 for s in val_sentences for t in s if t not in known and t != "<num>")
    stats = {
        "vocab_size": len(tokenizer),
        "train_sentences": len(train_sentences),
        "val_sentences": len(val_sentences),
        "train_tokens": train_tokens,
        "val_tokens": val_tokens,
        "train_unknown_rate": train_unknown / train_tokens,
        "val_unknown_rate": val_unknown / val_tokens,
    }
    with open(os.path.join(ROOT, "data", "v2_stats128.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
