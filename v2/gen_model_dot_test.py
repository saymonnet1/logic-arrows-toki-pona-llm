#!/usr/bin/env python3
"""Тест v2 dot-ядра на настоящих q4-весах уменьшенной модели."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, MAIN, build_table, db_lines  # noqa: E402
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402
from tokenizer import BOS  # noqa: E402


def decode_sm(row):
    row = np.asarray(row, dtype=np.int64)
    mag = row & 7
    return np.where(row & 8, -mag, mag)


def write_case(base, x_q, h_q, weight_sm, expected):
    table = build_table()
    data = table + x_q.tolist() + h_q.tolist() + [0] * 16
    bank3 = [0] * 96 + list(weight_sm) + [0] * 16
    abase = "0xC0" if base == "x" else "0xD0"
    main_code = MAIN.replace("  ldi a, 0xD0", f"  ldi a, {abase}")
    source = "\n".join([
        f"; real-model dot test [{base}]",
        COMMON,
        main_code,
        ".bank 2",
        db_lines(data, prefix=f"model_dot_{base}_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retbank_s db 0",
        "  retaddr_s db 0",
        ".bank 3",
        db_lines(bank3, prefix=f"model_dot_{base}_bank3"),
        "",
    ])
    path = os.path.join(HERE, f"model_dot_{base}.asm")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    return path, expected


def main():
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    manifest = json.load(open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), encoding="utf-8"))
    token_id = manifest["vocab"].index("toki")
    xq = z["xq_sm"]
    ih_sm = z["ih_q_sm"]
    hh_sm = z["hh_q_sm"]

    # h-вектор после BOS и токена toki, полученный целочисленным эталоном.
    params = load_q4_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    ref = Q4FixedPointGRU(params)
    hq = np.zeros((1, params["hidden_size"]), dtype=np.int64)
    hq = ref.step_q(hq, ref.xq[np.array([BOS])])
    hq = ref.step_q(hq, ref.xq[np.array([token_id])])
    h_vec = hq[0]

    x_vec = xq[token_id]
    x_expected = int(np.dot(decode_sm(x_vec), decode_sm(ih_sm[0])))
    h_expected = int(np.dot(h_vec, decode_sm(hh_sm[0])))
    h_buf = (np.abs(h_vec) | np.where(h_vec < 0, 8, 0)).astype(np.uint8)
    cases = {
        "x": (x_vec, np.zeros_like(h_vec, dtype=np.uint8), ih_sm[0], x_expected),
        "h": (np.zeros_like(x_vec, dtype=np.uint8), h_buf, hh_sm[0], h_expected),
    }
    results = {}
    for base, (x_q, h_q, weight_sm, expected) in cases.items():
        path, _ = write_case(base, x_q, h_q, weight_sm, expected)
        results[base] = {"expected": expected, "asm": os.path.basename(path)}
    out = os.path.join(HERE, "model_dot_expected.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
