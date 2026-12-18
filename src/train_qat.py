#!/usr/bin/env python3
"""QAT-дообучение GRU с 4-битными весами."""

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
from evaluate import evaluate_loss  # noqa: E402
from qat_model import TinyGRUQAT  # noqa: E402
from tokenizer import Tokenizer  # noqa: E402


def set_seed(seed):
    random.seed(seed)
    torch.manual_seed(seed)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", default=os.path.join(ROOT, "models", "gru.pt"))
    parser.add_argument("--qbits", type=int, default=4)
    parser.add_argument("--epochs", type=int, default=6)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--patience", type=int, default=3)
    parser.add_argument("--max-train-windows", type=int, default=0)
    parser.add_argument("--out", default=os.path.join(ROOT, "models", "gru_qat4.pt"))
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    set_seed(args.seed)
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "tokenizer.json"))
    vocab_size = len(tokenizer)
    init_ckpt = torch.load(args.init, map_location="cpu", weights_only=False)
    if args.resume:
        cfg = init_ckpt["config"]
        model = TinyGRUQAT(
            vocab_size=init_ckpt["vocab_size"],
            emb_dim=cfg["emb_dim"],
            hidden_size=cfg["hidden_size"],
            dropout=cfg.get("dropout", 0.1),
            qbits=init_ckpt.get("qbits", args.qbits),
            quantize=True,
            max_seq_len=cfg.get("max_seq_len", 16),
        )
        model.load_state_dict(init_ckpt["state_dict"])
    else:
        model = TinyGRUQAT.from_float_checkpoint(init_ckpt, qbits=args.qbits, quantize=True)
    params = sum(p.numel() for p in model.parameters())
    print(f"QAT GRU: {params} параметров, qbits={args.qbits}")

    train_stream = load_stream("train")
    val_stream = load_stream("val")
    context = model.max_seq_len
    train_ds = WindowDataset(train_stream, context)
    val_ds = WindowDataset(val_stream, context)
    if args.max_train_windows:
        train_ds.starts = train_ds.starts[:args.max_train_windows]
    print(f"окон: train={len(train_ds)}, val={len(val_ds)}")

    train_loader = DataLoader(
        train_ds, batch_size=args.batch_size, shuffle=True,
        generator=torch.Generator().manual_seed(args.seed), num_workers=0,
    )
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer, T_max=max(args.epochs, 1), eta_min=args.lr * 0.1
    )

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

        model.eval()
        train_loss = total_loss / max(total_tokens, 1)
        val_loss = evaluate_loss(model, val_loader, vocab_size)
        model.train()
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
            f"epoch {epoch:2d}/{args.epochs}: train_loss={train_loss:.4f} "
            f"val_loss={val_loss:.4f} val_ppl={row['val_ppl']:.2f} "
            f"time={elapsed:.1f}s"
        )

        if val_loss < best_val:
            best_val = val_loss
            best_epoch = epoch
            patience = 0
            torch.save(
                {
                    "model_name": "gru_qat",
                    "qbits": args.qbits,
                    "config": {
                        "emb_dim": model.emb_dim,
                        "hidden_size": model.hidden_size,
                        "max_seq_len": model.max_seq_len,
                        "dropout": model.drop.p,
                    },
                    "vocab_size": vocab_size,
                    "state_dict": model.state_dict(),
                    "val_loss": val_loss,
                    "epoch": epoch,
                    "seed": args.seed,
                },
                args.out,
            )
        else:
            patience += 1
            if patience >= args.patience:
                print(f"ранняя остановка: нет улучшения {patience} эпох")
                break

    total_time = time.perf_counter() - started
    meta = {
        "model": "gru_qat",
        "qbits": args.qbits,
        "params": params,
        "vocab_size": vocab_size,
        "context": context,
        "best_epoch": best_epoch,
        "best_val_loss": best_val,
        "best_val_ppl": math.exp(min(best_val, 50)),
        "total_seconds": total_time,
        "args": vars(args),
        "history": history,
    }
    with open(os.path.join(ROOT, "results", "gru_qat4_train.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    print(f"лучшая эпоха {best_epoch}, val_loss={best_val:.4f}, "
          f"val_ppl={meta['best_val_ppl']:.2f}; всего {total_time:.1f}s")


if __name__ == "__main__":
    main()
