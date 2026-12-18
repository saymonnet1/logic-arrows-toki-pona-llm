#!/usr/bin/env python3
"""Проверить максимальные целочисленные dot-product в fixed-point GRU."""

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from data import WindowDataset, load_stream  # noqa: E402
from fixedpoint import FixedPointGRU, load_qat_params  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=200)
    args = parser.parse_args()

    params = load_qat_params(os.path.join(ROOT, "models", "gru_qat4.pt"))
    model = FixedPointGRU(params)
    ds = WindowDataset(load_stream("val"), 16)
    ids = np.stack([ds[i][0].numpy() for i in range(min(args.limit, len(ds)))], axis=0)

    max_ih = max_hh = max_out = 0
    for start in range(0, len(ids), 64):
        batch = ids[start:start + 64]
        x = model.embed_int(batch)
        h = np.zeros((len(batch), model.hidden), dtype=np.int64)
        for step in range(16):
            max_ih = max(max_ih, int(np.abs(x[:, step] @ params["ih_q"].T).max()))
            max_hh = max(max_hh, int(np.abs(h @ params["hh_q"].T).max()))
            h = model.step(h, x[:, step])
            max_out = max(max_out, int(np.abs(h @ params["emb_q"].T).max()))

    result = {
        "evaluated_windows": min(args.limit, len(ds)),
        "max_abs_W_ih_times_x": max_ih,
        "max_abs_W_hh_times_h": max_hh,
        "max_abs_output_times_embedding": max_out,
        "int16_limit": 32767,
    }
    print(json.dumps(result, indent=2))
    with open(os.path.join(ROOT, "results", "gru_qat4_integer_ranges.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
