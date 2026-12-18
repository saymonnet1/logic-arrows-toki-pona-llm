#!/usr/bin/env python3
"""Экспорт q4-модели для v2: глобальный масштаб 1/4, только сдвиги.

Формат весов — sign-magnitude: бит 3 = знак, биты 0..2 = модуль.
"""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from fixedpoint_q4 import (  # noqa: E402
    ACT_MAX,
    KH,
    KPRE,
    KX,
    PRE_CLAMP,
    WEIGHT_EXP,
    load_q4_params,
)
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
    out["xq"] = params["xq"].astype(np.int8)
    out["xq_sm"] = signmag(params["xq"])
    out["sig_lut"] = params["sig_lut"].astype(np.int8)
    out["tanh_lut"] = params["tanh_lut"].astype(np.int8)
    npz = os.path.join(ROOT, "models", "gru_v2_q4pow2.npz")
    np.savez_compressed(npz, **out)
    manifest = {
        "vocab_size": params["vocab_size"],
        "hidden_size": params["hidden_size"],
        "weight_format": "int4 sign-magnitude in a byte (bit3 sign, bits0..2 magnitude)",
        "weight_scale": 2.0 ** WEIGHT_EXP,
        "activation": {
            "x_scale": 2.0 ** (-KX),
            "h_scale": 2.0 ** (-KH),
            "pre_scale": 2.0 ** (-KPRE),
            "pre_clamp": PRE_CLAMP,
            "gate_qmax": ACT_MAX,
            "xq": "same as embedding q4 weights",
        },
        "arithmetic": {
            "x_contribution": "round_shift(dot, 1)",
            "h_contribution": "round_shift(dot, 1)",
            "pre_n": "pa + round_shift(r * pb, 2)",
            "gate_update": "num = (4-z)*n + z*h; h = round_shift(num,2), clamp -4..4",
            "output_argmax": "raw dot(h, embedding_row)",
        },
        "shapes": {
            "emb_q": list(params["emb_q"].shape),
            "ih_q": list(params["ih_q"].shape),
            "hh_q": list(params["hh_q"].shape),
            "xq": list(params["xq"].shape),
        },
        "vocab": [tokenizer.itos[i] for i in range(params["vocab_size"])],
        "npz": os.path.basename(npz),
    }
    with open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    print("written", npz)


if __name__ == "__main__":
    main()
