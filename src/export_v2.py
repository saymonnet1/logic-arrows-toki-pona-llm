#!/usr/bin/env python3
"""Экспортировать QAT-веса GRU в упакованный 4-битный вид для v2."""

import json
import os
import sys

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from fixedpoint import load_qat_params  # noqa: E402


def pack_q4(q):
    q = np.asarray(q, dtype=np.int16) & 0x0F
    if q.shape[1] % 2:
        raise ValueError("для упаковки нужно чётное число столбцов")
    return (q[:, 0::2] | (q[:, 1::2] << 4)).astype(np.uint8)


def main():
    params = load_qat_params(os.path.join(ROOT, "models", "gru_qat4.pt"))
    out = {}
    sizes = {}
    for name in ("emb", "ih", "hh"):
        q = params[name + "_q"]
        packed = pack_q4(q)
        out[name + "_packed"] = packed
        scales = params[name + "_scale_q"].astype(np.uint16)
        out[name + "_scale_q"] = scales
        sizes[name] = {
            "shape": list(q.shape),
            "packed_bytes": int(packed.nbytes),
            "scale_bytes": int(scales.nbytes),
        }
    path = os.path.join(ROOT, "models", "gru_qat4_v2pack.npz")
    np.savez_compressed(path, **out)
    manifest = {
        "vocab_size": params["vocab_size"],
        "hidden_size": params["hidden_size"],
        "weight_format": "int4 signed, two per byte, low nibble first",
        "scale_format": "uint16 Q16 (scale = scale_q / 65536)",
        "activation_format": "int8; x_scale=1/64, h_scale=1/128",
        "preactivation_format": "S_pre=1/8; sigmoid/tanh LUT, clamp +-64",
        "sizes": sizes,
        "npz": os.path.basename(path),
    }
    with open(os.path.join(ROOT, "models", "gru_qat4_v2pack.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("written", path)


if __name__ == "__main__":
    main()
