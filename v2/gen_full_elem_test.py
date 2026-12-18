#!/usr/bin/env python3
"""Полный GRU-шаг для одного элемента: r, z, n, h_new."""

import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from gen_gate_h_test import BANK12, BANK14, build_bank13  # noqa: E402
from gen_gate_n_test import BANK16, BANK17  # noqa: E402
from gen_lut_helper_test import HELPER  # noqa: E402
from gen_h_update_elem_test import BANK19  # noqa: E402
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402


def build_bank18_unique():
    h = HELPER
    h = h.replace(".bank 6", ".bank 18", 1)
    h = h.replace("  ldi c, 6\n  ldi d, nh_read_ret", "  ldi c, 18\n  ldi d, nh_read_ret")
    h = h.replace("  ldi a, 1\n  ldi c, 1\n  ldi d, bank1_ret\n  jmp read_byte_bank",
                  "  ldi a, 16\n  ldi d, lut16_ret\n  jmp return_bank")
    labels = [
        "lookup_sig", "lookup_tanh", "lookup_common", "nh_pos_clamp", "nh_neg",
        "nh_neg_clamp", "nh_lookup", "nh_read_ret", "nh_tanh", "nh_pos_result",
        "nh_final", "pre_high_s", "lutbank", "sigflag",
    ]
    for name in sorted(labels, key=len, reverse=True):
        h = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", "h18_" + name, h)
    return h


TOKEN = 18  # toki
ELEM = 0

BANK1 = r'''
.bank 1
main:
  ldi a, 4
  st a, 0x3E
  ldi a, 9
  ldi b, full_elem
  ldi c, 0
  ldi d, 0
  jmp call_bank
'''.strip()

BANK9 = r'''
.bank 9
full_elem:
  st c, elem9
  clr a
  st a, step9

  ld a, elem9
  ldi b, 100
  add a, b
  mov c, a
  ld a, elem9
  ldi d, 132
  add a, d
  mov d, a
  ldi a, 12
  ldi b, gate_sig
  jmp call_bank
gate9_ret:
  ld a, step9
  test a
  jnz zret9
  st b, rval9
  ldi a, 1
  st a, step9

  ld a, elem9
  ldi b, 20
  add a, b
  mov c, a
  ld a, elem9
  ldi d, 116
  add a, d
  mov d, a
  ldi a, 12
  ldi b, gate_sig
  jmp call_bank
zret9:
  st b, zval9

  ld a, elem9
  mov c, a
  ld d, rval9
  ldi a, 16
  ldi b, gate_n
  jmp call_bank
n9_ret:
  st b, nval9

  ld a, nval9
  ldi b, 4
  add a, b
  shl a
  shl a
  shl a
  ld b, zval9
  or a, b
  mov c, a
  ld d, elem9
  ldi a, 19
  ldi b, h_update_elem
  jmp call_bank
hupd9_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt

elem9 db 0
step9 db 0
rval9 db 0
zval9 db 0
nval9 db 0
'''.strip()


def decode_sm(row):
    row = np.asarray(row, dtype=np.int64)
    return np.where(row & 8, -(row & 7), row & 7)


def encode_sm(values):
    values = np.asarray(values, dtype=np.int64)
    return (np.abs(values) | np.where(values < 0, 8, 0)).astype(np.uint8)


def main():
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    params = load_q4_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    ref = Q4FixedPointGRU(params)
    x_sm = z["xq_sm"][TOKEN]
    h0 = ref.step_q(np.zeros((1, 16), dtype=np.int64), ref.xq[np.array([TOKEN])])[0]
    h_sm = encode_sm(h0)
    hnew = ref.step_q(h0[None], ref.xq[np.array([TOKEN])])[0][ELEM]
    hnew_sm = int(encode_sm([hnew])[0])

    bank2 = build_table() + x_sm.tolist() + h_sm.tolist() + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    rows = {
        20: z["ih_q_sm"][16 + ELEM],
        36: z["ih_q_sm"][32 + ELEM],
        84: z["hh_q_sm"][32 + ELEM],
        100: z["ih_q_sm"][0 + ELEM],
        116: z["hh_q_sm"][16 + ELEM],
        132: z["hh_q_sm"][0 + ELEM],
    }
    lines = [
        "; full GRU step for one element",
        COMMON,
        BANK1,
        BANK9,
        BANK12,
        BANK14,
        build_bank13(),
        BANK16.replace("lookup_tanh", "h18_lookup_tanh"),
        BANK17,
        build_bank18_unique(),
        BANK19,
        ".bank 2",
        db_lines(bank2, prefix="full_elem_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="full_elem_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="full_elem_bank5"),
    ]
    for bank, row in rows.items():
        lines.append(f".bank {bank}")
        data = [0] * 96 + list(row) + [0] * 16
        lines.append(db_lines(data, prefix=f"full_elem_bank{bank}"))
    lines.append("")
    with open(os.path.join(HERE, "full_elem_test.asm"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    expected = {"hnew": int(hnew), "hnew_sm": hnew_sm}
    with open(os.path.join(HERE, "full_elem_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
