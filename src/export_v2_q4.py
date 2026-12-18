#!/usr/bin/env python3
"""Экспорт q4-модели со степенями двойки для v2.

Формат весов — sign-magnitude: бит 3 = знак, биты 0..2 = модуль.
"""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from fixedpoint_q4 import KPRE, KX, KH, PRE_CLAMP, load_q4_params  # noqa: E402
from tokenizer import Tokenizer  # noqa: E402


def signmag(q):
    q = np.asarray(q, dtype=np.int64)
    mag = np.abs(q)
    if np.any(mag > 7):
        raise ValueError("q вне диапазона sign-magnitude")
    return (mag | np.where(q < 0, 8, 0)).astype(np.uint8)


def main():
    path = os.path.join(ROOT, "models", "gru_v2_qat4.pt")
    params = load_q4_params(path)
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    out = {}
    for name in ("emb", "ih", "hh"):
        q = params[name + "_q"]
        out[f"{name}_q"] = q.astype(np.int8)
        out[f"{name}_q_sm"] = signmag(q)
        out[f"{name}_e"] = params[name + "_e"].astype(np.int8)
    out["xq"] = params["xq"].astype(np.int8)
    out["xq_sm"] = signmag(params["xq"])
    out["sig_lut"] = params["sig_lut"].astype(np.int8)
    out["tanh_lut"] = params["tanh_lut"].astype(np.int8)
    out["ih_x_shift"] = np.asarray(
        [int(-(e + (KPRE - KX))) for e in params["ih_e"]], dtype=np.int8
    )
    out["hh_h_shift"] = np.asarray(
        [int(-(e + (KPRE - KH))) for e in params["hh_e"]], dtype=np.int8
    )
    out["emb_out_shift"] = (params["emb_e"] + 3).astype(np.int8)
    npz = os.path.join(ROOT, "models", "gru_v2_q4pow2.npz")
    np.savez_compressed(npz, **out)
    manifest = {
        "vocab_size": params["vocab_size"],
        "hidden_size": params["hidden_size"],
        "weight_format": "int4 sign-magnitude in a byte (bit3 sign, bits0..2 magnitude)",
        "weight_scales": "per-row power of two: scale = 2^e",
        "activation": {
            "x_scale": 2.0 ** (-KX),
            "h_scale": 2.0 ** (-KH),
            "pre_scale": 2.0 ** (-KPRE),
            "pre_clamp": PRE_CLAMP,
            "xq": "precomputed per token",
        },
        "shifts": {
            "ih_x": "round_shift(dot, ih_x_shift[r])",
            "hh_h": "round_shift(dot, hh_h_shift[r])",
            "output_score": "dot << emb_out_shift[v] (common scale 2^6)",
            "gate_update": "num = (8-zq)*nq + zq*hq; hnew = round_shift(num,3), clamp -7..7",
        },
        "shapes": {
            "emb_q": list(params["emb_q"].shape),
            "ih_q": list(params["ih_q"].shape),
            "hh_q": list(params["hh_q"].shape),
            "xq": list(params["xq"].shape),
        },
        "exponent_ranges": {
            "emb": [int(params["emb_e"].min()), int(params["emb_e"].max())],
            "ih": [int(params["ih_e"].min()), int(params["ih_e"].max())],
            "hh": [int(params["hh_e"].min()), int(params["hh_e"].max())],
        },
        "vocab": [
            tokenizer.itos[i] for i in range(params["vocab_size"])
        ],
        "npz": os.path.basename(npz),
    }
    with open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("written", npz)


if __name__ == "__main__":
    main()
