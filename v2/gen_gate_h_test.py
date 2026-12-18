#!/usr/bin/env python3
"""Тест v2: вентиль sigmoid с вкладами x и h через банковские helper'ы."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from gen_lut_helper_test import HELPER  # noqa: E402
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params, round_shift_np  # noqa: E402

TOKEN = 18  # toki
ROW = 0     # r-вентиль, элемент 0

BANK1 = r'''
.bank 1
main:
  ldi a, 4
  st a, 0x3E
  ldi a, 9
  ldi b, bank9_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
'''.strip()

BANK9 = r'''
.bank 9
bank9_main:
  ldi a, 12
  ldi b, gate_sig
  ldi c, 20
  ldi d, 21
  jmp call_bank
gate9_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt
'''.strip()

BANK12 = r'''
.bank 12
gate_sig:
  st c, rowx12
  st d, rowh12
  clr a
  st a, step12

  ldi a, 14
  ldi b, dot_row
  ld c, rowx12
  ldi d, 0xD0
  jmp call_bank
dot12_ret:
  ld a, step12
  test a
  jnz second12
  st b, xlo12
  st c, xhi12
  ldi a, 1
  st a, step12

  ldi a, 14
  ldi b, dot_row
  ld c, rowh12
  ldi d, 0xE0
  jmp call_bank
second12:
  ld a, xlo12
  add b, a
  ld a, xhi12
  adc c, a
  mov d, c
  mov c, b

  ldi a, 13
  ldi b, lookup_sig
  jmp call_bank
lut12_ret:
  ldi a, 9
  ldi d, gate9_ret
  jmp return_bank

rowx12 db 0
rowh12 db 0
step12 db 0
xlo12 db 0
xhi12 db 0
'''.strip()

BANK14 = r'''
.bank 14
dot_row:
  st c, src14
  st d, abase14
  ldi a, 14
  st a, ret_bank
  clr a
  st a, idx14
copy14:
  ld a, idx14
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, src14
  ldi d, copy_ret14
  jmp copy_byte
copy_ret14:
  ld a, idx14
  inc a
  st a, idx14
  ldi b, 16
  cmp a, b
  jnz copy14

  ld a, abase14
  ldi c, after_dot14
  ldi d, 2
  jmp enter_dot
after_dot14:
  ldi a, 1
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b
  ldi a, 12
  ldi d, dot12_ret
  jmp return_bank

src14 db 0
abase14 db 0
idx14 db 0
'''.strip()


def build_bank13():
    h = HELPER.replace(".bank 6", ".bank 13", 1)
    h = h.replace("  ldi c, 6\n  ldi d, nh_read_ret", "  ldi c, 13\n  ldi d, nh_read_ret")
    h = h.replace("  ldi a, 1\n  ldi c, 1\n  ldi d, bank1_ret\n  jmp read_byte_bank",
                  "  ldi a, 12\n  ldi d, lut12_ret\n  jmp return_bank")
    return h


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
    hq = ref.step_q(np.zeros((1, 16), dtype=np.int64), ref.xq[np.array([TOKEN])])[0]
    h_sm = encode_sm(hq)

    xq = decode_sm(x_sm)
    hdec = decode_sm(h_sm)
    ih = decode_sm(z["ih_q_sm"][ROW])
    hh = decode_sm(z["hh_q_sm"][ROW])
    pa = int(round_shift_np(np.array([int(xq @ ih)]), 1)[0])
    pb = int(round_shift_np(np.array([int(hdec @ hh)]), 1)[0])
    pre = max(-64, min(64, pa + pb))
    expected = int(params["sig_lut"][pre + 64])

    bank2 = build_table() + x_sm.tolist() + h_sm.tolist() + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    bank20 = [0] * 96 + list(z["ih_q_sm"][ROW]) + [0] * 16
    bank21 = [0] * 96 + list(z["hh_q_sm"][ROW]) + [0] * 16
    source = "\n".join([
        "; gate with x and h contributions",
        COMMON,
        BANK1,
        BANK9,
        BANK12,
        build_bank13(),
        BANK14,
        ".bank 2",
        db_lines(bank2, prefix="gate_h_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="gate_h_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="gate_h_bank5"),
        ".bank 20",
        db_lines(bank20, prefix="gate_h_bank20"),
        ".bank 21",
        db_lines(bank21, prefix="gate_h_bank21"),
        "",
    ])
    with open(os.path.join(HERE, "gate_h_test.asm"), "w", encoding="utf-8") as f:
        f.write(source)
    expected_data = {"expected": expected, "pa": pa, "pb": pb, "pre": pre, "h_int": [int(v) for v in hq]}
    with open(os.path.join(HERE, "gate_h_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected_data, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected_data, ensure_ascii=False))


if __name__ == "__main__":
    main()
