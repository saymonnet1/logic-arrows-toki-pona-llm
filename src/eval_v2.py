#!/usr/bin/env python3
"""Оценить уменьшенную v2-модель GRU: float, QAT, активации, fixed-point."""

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
from data import WindowDataset  # noqa: E402
from evaluate import evaluate_loss, generate  # noqa: E402
from fixedpoint import FixedPointGRU, load_qat_params  # noqa: E402
from eval_fixedpoint import decode_ids  # noqa: E402
from qat_model import TinyGRUQAT  # noqa: E402
from tokenizer import Tokenizer  # noqa: E402


def main():
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    val_stream = torch.load(os.path.join(ROOT, "data", "v2_processed", "val_ids.pt"), weights_only=True)
    val_loader = DataLoader(WindowDataset(val_stream, 16), batch_size=64, shuffle=False)
    ckpt = torch.load(os.path.join(ROOT, "models", "gru_v2_qat4.pt"), map_location="cpu", weights_only=False)
    cfg = ckpt["config"]
    base = TinyGRUQAT(
        vocab_size=ckpt["vocab_size"], emb_dim=cfg["emb_dim"], hidden_size=cfg["hidden_size"],
        dropout=cfg.get("dropout", 0.1), qbits=ckpt["qbits"], quantize=True,
        max_seq_len=cfg.get("max_seq_len", 16),
    )
    base.load_state_dict(ckpt["state_dict"])
    base.eval()
    result = {
        "vocab_size": ckpt["vocab_size"],
        "hidden_size": cfg["hidden_size"],
        "params": sum(p.numel() for p in base.parameters()),
    }
    loss = evaluate_loss(base, val_loader, base.vocab_size)
    result["qat_ppl"] = math.exp(min(loss, 50))
    samples = {}
    for bits in (8, 4):
        model = ActivationQuantGRU(base, act_bits=bits)
        model.eval()
        loss_q = evaluate_loss(model, val_loader, base.vocab_size)
        result[f"act{bits}_ppl"] = math.exp(min(loss_q, 50))
        samples[f"act{bits}"] = generate(model, tokenizer, max_new_tokens=32,
                                         temperature=0.8, top_k=40, seed=0)
    fp_params = load_qat_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    fp = FixedPointGRU(fp_params)
    ds = WindowDataset(val_stream, 16)
    inputs = torch.stack([ds[i][0] for i in range(len(ds))])
    targets = torch.stack([ds[i][1] for i in range(len(ds))])
    logits = fp.forward_logits(inputs.numpy())
    loss_fp = torch.nn.functional.cross_entropy(
        torch.from_numpy(logits.reshape(-1, fp_params["vocab_size"])).float(),
        targets.reshape(-1), reduction="mean",
    ).item()
    result["fixedpoint_ppl"] = math.exp(min(loss_fp, 50))
    fp_ids = fp.greedy_generate(tokenizer, max_new_tokens=32)
    result["fixedpoint_sample"] = decode_ids(fp_ids, tokenizer)
    result["samples"] = {k: v for k, v in samples.items()}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    with open(os.path.join(ROOT, "results", "gru_v2_eval.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
