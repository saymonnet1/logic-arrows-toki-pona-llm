#!/usr/bin/env python3
"""Обучить уменьшенную GRU для v2: float-модель, затем QAT4."""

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

from data import WindowDataset  # noqa: E402
from models import TinyGRULM  # noqa: E402
from qat_model import TinyGRUQAT  # noqa: E402
from tokenizer import Tokenizer  # noqa: E402


def set_seed(seed):
    random.seed(seed)
    torch.manual_seed(seed)


def data_length(stream, context):
    return len(WindowDataset(stream, context))


def eval_loss(model, loader, vocab_size):
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    with torch.no_grad():
        for x, y in loader:
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, vocab_size), y.reshape(-1), reduction="sum")
            total_loss += loss.item()
            total_tokens += y.numel()
    return total_loss / max(total_tokens, 1)


def train_phase(model, train_loader, val_loader, vocab_size, epochs, lr, seed,
                patience, checkpoint_path, model_name, extra_checkpoint=None):
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(epochs, 1), eta_min=lr * 0.1)
    best_val = float("inf")
    best_epoch = 0
    bad = 0
    history = []
    started = time.perf_counter()
    for epoch in range(1, epochs + 1):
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
        val_loss = eval_loss(model, val_loader, vocab_size)
        scheduler.step()
        row = {
            "epoch": epoch,
            "train_loss": train_loss,
            "train_ppl": math.exp(min(train_loss, 50)),
            "val_loss": val_loss,
            "val_ppl": math.exp(min(val_loss, 50)),
            "lr": optimizer.param_groups[0]["lr"],
            "seconds": time.perf_counter() - epoch_started,
        }
        history.append(row)
        print(f"[{model_name}] epoch {epoch:2d}/{epochs}: "
              f"train_loss={train_loss:.4f} val_loss={val_loss:.4f} "
              f"val_ppl={row['val_ppl']:.2f} time={row['seconds']:.1f}s")
        if val_loss < best_val:
            best_val = val_loss
            best_epoch = epoch
            bad = 0
            payload = {
                "model_name": model_name,
                "config": {
                    "emb_dim": model.emb_dim,
                    "hidden_size": model.hidden_size,
                    "max_seq_len": model.max_seq_len,
                    "dropout": model.drop.p if hasattr(model, "drop") else 0.0,
                    "tie_weights": True,
                },
                "vocab_size": vocab_size,
                "state_dict": model.state_dict(),
                "val_loss": val_loss,
                "epoch": epoch,
                "seed": seed,
            }
            if extra_checkpoint:
                payload.update(extra_checkpoint)
            torch.save(payload, checkpoint_path)
        else:
            bad += 1
            if bad >= patience:
                print(f"[{model_name}] ранняя остановка")
                break
    return {
        "model": model_name,
        "params": sum(p.numel() for p in model.parameters()),
        "vocab_size": vocab_size,
        "context": model.max_seq_len,
        "best_epoch": best_epoch,
        "best_val_loss": best_val,
        "best_val_ppl": math.exp(min(best_val, 50)),
        "total_seconds": time.perf_counter() - started,
        "history": history,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dim", type=int, default=16)
    parser.add_argument("--float-epochs", type=int, default=15)
    parser.add_argument("--qat-epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--patience", type=int, default=3)
    args = parser.parse_args()

    set_seed(args.seed)
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    vocab_size = len(tokenizer)
    train_stream = torch.load(os.path.join(ROOT, "data", "v2_processed", "train_ids.pt"), weights_only=True)
    val_stream = torch.load(os.path.join(ROOT, "data", "v2_processed", "val_ids.pt"), weights_only=True)
    context = 16
    train_ds = WindowDataset(train_stream, context)
    val_ds = WindowDataset(val_stream, context)
    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True,
                              generator=torch.Generator().manual_seed(args.seed))
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False)
    print(f"V={vocab_size} H={args.dim} windows train={len(train_ds)} val={len(val_ds)}")

    float_model = TinyGRULM(
        vocab_size=vocab_size, emb_dim=args.dim, hidden_size=args.dim,
        num_layers=1, dropout=0.1, tie_weights=True, max_seq_len=context,
    )
    float_meta = train_phase(
        float_model, train_loader, val_loader, vocab_size, args.float_epochs,
        3e-3, args.seed, args.patience,
        os.path.join(ROOT, "models", "gru_v2_float.pt"), "gru_v2_float",
    )
    with open(os.path.join(ROOT, "results", "gru_v2_float_train.json"), "w", encoding="utf-8") as f:
        json.dump(float_meta, f, ensure_ascii=False, indent=2)

    float_ckpt = torch.load(os.path.join(ROOT, "models", "gru_v2_float.pt"), map_location="cpu", weights_only=False)
    qat_model = TinyGRUQAT.from_float_checkpoint(float_ckpt, qbits=4, quantize=True)
    qat_meta = train_phase(
        qat_model, train_loader, val_loader, vocab_size, args.qat_epochs,
        1e-3, args.seed, args.patience,
        os.path.join(ROOT, "models", "gru_v2_qat4.pt"), "gru_v2_qat4",
        extra_checkpoint={"qbits": 4},
    )
    with open(os.path.join(ROOT, "results", "gru_v2_qat4_train.json"), "w", encoding="utf-8") as f:
        json.dump(qat_meta, f, ensure_ascii=False, indent=2)
    print("готово")


if __name__ == "__main__":
    main()
