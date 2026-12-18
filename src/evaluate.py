#!/usr/bin/env python3
"""Оценить оба прототипа: perplexity, квантизация, память, MAC/token, примеры."""

import copy
import json
import math
import os
import sys

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from data import WindowDataset, load_stream  # noqa: E402
from models import make_model  # noqa: E402
from quant import activation_memory, fake_quantize_model_, macs_per_token, weight_memory  # noqa: E402
from tokenizer import BOS, EOS, PAD, PUNCTUATION, Tokenizer, normalize_text  # noqa: E402

MODELS = ["transformer", "gru"]


def load_checkpoint(name):
    path = os.path.join(ROOT, "models", f"{name}.pt")
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    cfg = dict(ckpt["config"])
    vocab_size = cfg.pop("vocab_size")
    model, _ = make_model(name, vocab_size, **cfg)
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    return model, ckpt


def evaluate_loss(model, loader, vocab_size):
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


def format_tokens(tokens):
    text = ""
    for token in tokens:
        if token in PUNCTUATION:
            text += token
        else:
            if text and not text.endswith(" "):
                text += " "
            text += token
    return text.strip()


def decode_generated(ids, tokenizer):
    tokens = []
    for idx in ids:
        token = tokenizer.itos[int(idx)]
        if token == "<eos>":
            break
        if token in ("<pad>", "<bos>"):
            continue
        tokens.append(token)
    return format_tokens(tokens)


def generate(model, tokenizer, prompt="", max_new_tokens=32, temperature=0.8, top_k=40, seed=0):
    torch.manual_seed(seed)
    ids = [BOS] + tokenizer.encode_tokens(normalize_text(prompt))
    generated = []
    for _ in range(max_new_tokens):
        x = torch.tensor([ids[-model.max_seq_len:]], dtype=torch.long)
        with torch.no_grad():
            logits = model(x)[0, -1]
        logits[PAD] = float("-inf")
        logits[BOS] = float("-inf")
        logits = logits / max(temperature, 1e-6)
        if top_k > 0:
            k = min(top_k, logits.numel())
            values, indices = torch.topk(logits, k)
            filtered = torch.full_like(logits, float("-inf"))
            filtered[indices] = values
            logits = filtered
        probs = torch.softmax(logits, dim=-1)
        next_id = torch.multinomial(probs, 1).item()
        if next_id == EOS:
            break
        ids.append(next_id)
        generated.append(next_id)
    return decode_generated(generated, tokenizer)


def main():
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "tokenizer.json"))
    val_stream = load_stream("val")
    context = 16
    val_ds = WindowDataset(val_stream, context)
    val_loader = DataLoader(val_ds, batch_size=64, shuffle=False)

    metrics = {"models": {}}
    sample_lines = []

    for name in MODELS:
        model, ckpt = load_checkpoint(name)
        vocab_size = model.vocab_size
        float_loss = evaluate_loss(model, val_loader, vocab_size)
        info = {
            "params": sum(p.numel() for p in model.parameters()),
            "config": ckpt["config"],
            "float_loss": float_loss,
            "float_ppl": math.exp(min(float_loss, 50)),
            "best_epoch": ckpt.get("epoch"),
            "weight_memory": {},
            "quantized": {},
            "activation_memory": activation_memory(model),
            "macs": macs_per_token(model),
        }
        for bits in (8, 4, 2, 1):
            qmodel = copy.deepcopy(model)
            fake_quantize_model_(qmodel, bits)
            qloss = evaluate_loss(qmodel, val_loader, vocab_size)
            info["quantized"][str(bits)] = {
                "loss": qloss,
                "ppl": math.exp(min(qloss, 50)),
            }
            info["weight_memory"][str(bits)] = weight_memory(model, bits)

        # Примеры: одинаковые seed'ы для обеих моделей.
        samples = []
        for seed in range(5):
            text = generate(model, tokenizer, max_new_tokens=32, temperature=0.8,
                            top_k=40, seed=seed)
            samples.append({"seed": seed, "prompt": "", "text": text})
        for prompt in ["mi wile", "toki pona li"]:
            text = generate(model, tokenizer, prompt=prompt, max_new_tokens=24,
                            temperature=0.8, top_k=40, seed=123)
            samples.append({"seed": 123, "prompt": prompt, "text": text})
        info["samples"] = samples

        qmodel = copy.deepcopy(model)
        fake_quantize_model_(qmodel, 4)
        info["sample_4bit"] = generate(
            qmodel, tokenizer, max_new_tokens=32, temperature=0.8,
            top_k=40, seed=0,
        )
        metrics["models"][name] = info

        sample_lines.append(f"=== {name} ===")
        for sample in samples:
            prefix = f"[{sample['prompt']}] " if sample["prompt"] else ""
            sample_lines.append(prefix + sample["text"])
        sample_lines.append(f"[4-bit] {info['sample_4bit']}")
        sample_lines.append("")

        print(name, "params", info["params"], "float ppl", info["float_ppl"])
        for bits in (8, 4, 2, 1):
            print("  ", bits, "bit ppl", info["quantized"][str(bits)]["ppl"])

    with open(os.path.join(ROOT, "results", "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ROOT, "results", "samples.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(sample_lines))
    print("записано: results/metrics.json, results/samples.txt")


if __name__ == "__main__":
    main()
