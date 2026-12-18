#!/usr/bin/env python3
"""Подготовить train/validation потоки токенов из parquet-датасета."""

import json
import os
import random
import sys

import pyarrow.parquet as pq
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from tokenizer import BOS, EOS, Tokenizer, normalize_text, split_sentences  # noqa: E402

VOCAB_SIZE = 256
SEED = 42


def load_sentences(path, shuffle=False):
    table = pq.read_table(path, columns=["text"])
    rows = table.column("text").to_pylist()
    sentences = []
    for text in rows:
        tokens = normalize_text(text)
        sentences.extend(split_sentences(tokens))
    if shuffle:
        random.Random(SEED).shuffle(sentences)
    return sentences


def encode_stream(sentences, tokenizer):
    ids = []
    for sentence in sentences:
        ids.extend(tokenizer.encode_sentence(sentence))
    return torch.tensor(ids, dtype=torch.long)


def main():
    train_sentences = load_sentences(os.path.join(ROOT, "data", "train.parquet"), shuffle=True)
    val_sentences = load_sentences(os.path.join(ROOT, "data", "validation.parquet"))

    tokenizer, counts = Tokenizer.build(train_sentences, VOCAB_SIZE)
    train_stream = encode_stream(train_sentences, tokenizer)
    val_stream = encode_stream(val_sentences, tokenizer)

    os.makedirs(os.path.join(ROOT, "data", "processed"), exist_ok=True)
    tokenizer.save(os.path.join(ROOT, "data", "tokenizer.json"))
    torch.save(train_stream, os.path.join(ROOT, "data", "processed", "train_ids.pt"))
    torch.save(val_stream, os.path.join(ROOT, "data", "processed", "val_ids.pt"))

    # Статистика покрытия словаря.
    train_tokens = sum(len(s) for s in train_sentences)
    val_tokens = sum(len(s) for s in val_sentences)
    known = set(tokenizer.stoi) - {"<pad>", "<bos>", "<eos>", "<unk>", "<num>"}
    train_unknown = sum(1 for s in train_sentences for t in s if t not in known and t != "<num>")
    val_unknown = sum(1 for s in val_sentences for t in s if t not in known and t != "<num>")
    stats = {
        "vocab_size": len(tokenizer),
        "train_rows": 15868,
        "val_rows": 783,
        "train_sentences": len(train_sentences),
        "val_sentences": len(val_sentences),
        "train_tokens": train_tokens,
        "val_tokens": val_tokens,
        "train_stream_tokens": int(train_stream.numel()),
        "val_stream_tokens": int(val_stream.numel()),
        "train_unknown_rate": train_unknown / train_tokens,
        "val_unknown_rate": val_unknown / val_tokens,
        "avg_sentence_tokens": train_tokens / len(train_sentences),
        "vocab": tokenizer.itos,
    }
    with open(os.path.join(ROOT, "data", "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    print(f"vocab: {len(tokenizer)}")
    print(f"train: {len(train_sentences)} предложений, {train_tokens} токенов, "
          f"unknown {stats['train_unknown_rate']:.2%}")
    print(f"val:   {len(val_sentences)} предложений, {val_tokens} токенов, "
          f"unknown {stats['val_unknown_rate']:.2%}")

    # Небольшой пример токенизации.
    sample = tokenizer.encode_sentence(train_sentences[0])
    print("пример:", train_sentences[0])
    print("ids:   ", sample)


if __name__ == "__main__":
    main()
