#!/usr/bin/env python3
"""Обучить tiny Transformer или GRU на подготовленном toki pona корпусе."""

import argparse
import json
import math
import os
import random
import sys
import time

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from data import WindowDataset, load_stream  # noqa: E402
from models import count_parameters, make_model  # noqa: E402
from tokenizer import Tokenizer  # noqa: E402


def set_seed(seed):
    random.seed(seed)
    torch.manual_seed(seed)


def evaluate(model, loader, vocab_size):
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    with torch.no_grad():
        for x, y in loader:
            logits = model(x)
            loss = F.cross_entropy(
                logits.reshape(-1, vocab_size), y.reshape(-1), reduction="sum"
            )
            total_loss += loss.item()
            total_tokens += y.numel()
    return total_loss / max(total_tokens, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=["transformer", "gru"], required=True)
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=3e-3)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--max-train-windows", type=int, default=0)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    set_seed(args.seed)
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "tokenizer.json"))
    vocab_size = len(tokenizer)
    model, cfg = make_model(args.model, vocab_size)
    params = count_parameters(model)
    print(f"модель: {args.model}, параметров: {params}, vocab: {vocab_size}")

    train_stream = load_stream("train")
    val_stream = load_stream("val")
    context = cfg["max_seq_len"]
    train_ds = WindowDataset(train_stream, context)
    val_ds = WindowDataset(val_stream, context)
    if args.max_train_windows:
        train_ds.starts = train_ds.starts[:args.max_train_windows]
    print(f"окон: train={len(train_ds)}, val={len(val_ds)}, context={context}")

    train_loader = DataLoader(
        train_ds, batch_size=args.batch_size, shuffle=True,
        generator=torch.Generator().manual_seed(args.seed), num_workers=0,
    )
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=max(args.epochs, 1), eta_min=args.lr * 0.1
    )

    out_path = args.out or os.path.join(ROOT, "models", f"{args.model}.pt")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)

    history = []
    best_val = float("inf")
    best_epoch = 0
    patience = 0
    started = time.perf_counter()

    for epoch in range(1, args.epochs + 1):
        model.train()
        total_loss = 0.0
        total_tokens = 0
        epoch_started = time.perf_counter()
        for x, y in train_loader:
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, vocab_size), y.reshape(-1))
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            total_loss += loss.item() * y.numel()
            total_tokens += y.numel()

        train_loss = total_loss / max(total_tokens, 1)
        val_loss = evaluate(model, val_loader, vocab_size)
        scheduler.step()
        elapsed = time.perf_counter() - epoch_started
        row = {
            "epoch": epoch,
            "train_loss": train_loss,
            "train_ppl": math.exp(min(train_loss, 50)),
            "val_loss": val_loss,
            "val_ppl": math.exp(min(val_loss, 50)),
            "lr": optimizer.param_groups[0]["lr"],
            "seconds": elapsed,
        }
        history.append(row)
        print(
            f"epoch {epoch:2d}/{args.epochs}: "
            f"train_loss={train_loss:.4f} val_loss={val_loss:.4f} "
            f"val_ppl={row['val_ppl']:.2f} lr={row['lr']:.5f} "
            f"time={elapsed:.1f}s"
        )

        if val_loss < best_val:
            best_val = val_loss
            best_epoch = epoch
            patience = 0
            torch.save(
                {
                    "model_name": args.model,
                    "config": cfg,
                    "vocab_size": vocab_size,
                    "state_dict": model.state_dict(),
                    "val_loss": val_loss,
                    "epoch": epoch,
                    "seed": args.seed,
                },
                out_path,
            )
        else:
            patience += 1
            if patience >= args.patience:
                print(f"ранняя остановка: val_loss не улучшается {patience} эпох")
                break

    total_time = time.perf_counter() - started
    meta = {
        "model": args.model,
        "params": params,
        "vocab_size": vocab_size,
        "context": context,
        "best_epoch": best_epoch,
        "best_val_loss": best_val,
        "best_val_ppl": math.exp(min(best_val, 50)),
        "total_seconds": total_time,
        "args": vars(args),
        "history": history,
        "config": cfg,
    }
    with open(os.path.join(ROOT, "results", f"{args.model}_train.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"лучшая эпоха {best_epoch}, val_loss={best_val:.4f}, "
          f"val_ppl={meta['best_val_ppl']:.2f}; всего {total_time:.1f}s")
    print(f"checkpoint: {out_path}")


if __name__ == "__main__":
    main()
