#!/usr/bin/env python3
"""Полный GRU-шаг для всех 16 элементов на v2."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from gen_full_elem_test import (  # noqa: E402
    BANK9, BANK12, BANK14, BANK16, BANK17, BANK19,
    build_bank13, build_bank18_unique,
)
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402

TOKEN = 18

BANK1 = r'''
.bank 1
main:
  ldi a, 7
  ldi b, bank7_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
'''.strip()

BANK7 = r'''
.bank 7
bank7_main:
  clr a
  st a, elem7
elem_loop7:
  ld a, elem7
  mov c, a
  ldi a, 9
  ldi b, full_elem
  jmp call_bank
full7_ret:
  ld a, elem7
  ldi c, hbuf7
  add a, c
  st b, a

  ld a, elem7
  inc a
  st a, elem7
  ldi b, 16
  cmp a, b
  jnz elem_loop7

  ldi a, 7
  st a, ret_bank
  clr a
  st a, idx7
copy_loop7:
  ld a, idx7
  ldi b, hbuf7
  add b, a
  ldi c, 0xD0
  add c, a
  ldi a, 7
  ldi d, copyh7_ret
  jmp copy_byte
copyh7_ret:
  ld a, idx7
  inc a
  st a, idx7
  ldi b, 16
  cmp a, b
  jnz copy_loop7
  hlt

elem7 db 0
idx7 db 0
hbuf7 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
'''.strip()

BANK9 = BANK9.replace(
    "hupd9_ret:\n  st b, 0x3A\n  ldi a, 0\n  st a, 0x3B\n  hlt",
    "hupd9_ret:\n  ldi a, 7\n  ldi d, full7_ret\n  jmp return_bank",
)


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
    h0_sm = encode_sm(h0)
    hnew = ref.step_q(h0[None], ref.xq[np.array([TOKEN])])[0]
    hnew_sm = encode_sm(hnew).tolist()

    bank2 = build_table() + x_sm.tolist() + h0_sm.tolist() + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    lines = [
        "; full GRU step for all 16 elements",
        COMMON,
        BANK1,
        BANK7,
        BANK9,
        BANK12,
        BANK14,
        build_bank13(),
        BANK16.replace("lookup_tanh", "h18_lookup_tanh"),
        BANK17,
        build_bank18_unique(),
        BANK19,
        ".bank 2",
        db_lines(bank2, prefix="full_step_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="full_step_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="full_step_bank5"),
    ]
    for i in range(16):
        mapping = {
            100 + i: z["ih_q_sm"][i],          # W_ih r
            116 + i: z["hh_q_sm"][16 + i],     # W_hh z
            132 + i: z["hh_q_sm"][i],          # W_hh r
            20 + i: z["ih_q_sm"][16 + i],      # W_ih z
            36 + i: z["ih_q_sm"][32 + i],      # W_ih n
            84 + i: z["hh_q_sm"][32 + i],      # W_hh n
        }
        for bank, row in mapping.items():
            data = [0] * 96 + list(row) + [0] * 16
            lines.append(f".bank {bank}")
            lines.append(db_lines(data, prefix=f"full_step_bank{bank}"))
    lines.append("")
    with open(os.path.join(HERE, "full_step_test.asm"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    expected = {"hnew": [int(v) for v in hnew], "hnew_sm": hnew_sm}
    with open(os.path.join(HERE, "full_step_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
