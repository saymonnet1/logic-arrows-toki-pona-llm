#!/usr/bin/env python3
"""Полный первый GRU-шаг (h=0) на v2 для 16 элементов."""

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
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402

TOKEN = 18  # toki
ZBASE = 20
NBASE = 36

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
  ldi a, 9
  st a, dot_retbank
  clr a
  st a, elem7
elem_loop7:
  ldi a, 9
  st a, copy_retbank
  ld a, elem7
  mov c, a
  ldi a, 9
  ldi b, bank9_element
  jmp call_bank
elem_ret7:
  st b, htmp7
  ld a, elem7
  ldi c, 0xD0
  add c, a
  ldi a, 7
  st a, copy_retbank
  ldi b, htmp7
  ldi d, copy_h7_ret
  jmp copy_byte
copy_h7_ret:
  ld a, elem7
  inc a
  st a, elem7
  ldi b, 16
  cmp a, b
  jnz elem_loop7
  hlt

elem7 db 0
htmp7 db 0
'''.strip()

BANK9 = r'''
.bank 9
bank9_element:
  mov a, c
  ldi b, 20
  add a, b
  st a, src9

  ldi a, lookup_sig
  st a, target9
  ldi a, 2
  st a, gatecnt9
  ldi a, zval9
  st a, dst9

gate_loop9:
  clr a
  st a, idx9
copy_loop9:
  ld a, idx9
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, src9
  ldi d, copy_ret9
  jmp copy_byte
copy_ret9:
  ld a, idx9
  inc a
  st a, idx9
  ldi b, 16
  cmp a, b
  jnz copy_loop9

  ldi a, 0xD0
  ldi c, after_dot9
  ldi d, 2
  jmp enter_dot
after_dot9:
  ldi a, 1
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b

  mov d, c
  mov c, b
  ldi a, 10
  ld b, target9
  jmp call_bank
bank9_ret:
  ld a, dst9
  st b, a
  inc a
  st a, dst9

  ld a, target9
  ldi b, 0x10
  add a, b
  st a, target9

  ld a, src9
  ldi b, 0x10
  add a, b
  st a, src9

  ld a, gatecnt9
  dec a
  st a, gatecnt9
  jnz gate_loop9

  ldi a, 11
  ldi b, hnew0_helper
  ld c, zval9
  ld d, nval9
  jmp call_bank
bank9_hret:
  ldi a, 7
  ldi c, 7
  ldi d, elem_ret7
  jmp read_byte_bank

src9 db 0
target9 db 0
gatecnt9 db 0
dst9 db 0
zval9 db 0
nval9 db 0
idx9 db 0
'''.strip()

BANK10 = (
    HELPER.replace(".bank 6", ".bank 10", 1)
    .replace("bank1_ret", "bank9_ret")
    .replace("nh_final:\n  ldi a, 1\n  ldi c, 1\n  ldi d, bank9_ret", "nh_final:\n  ldi a, 9\n  ldi c, 9\n  ldi d, bank9_ret")
    .replace("  ldi c, 6\n  ldi d, nh_read_ret", "  ldi c, 10\n  ldi d, nh_read_ret")
)

BANK11 = r'''
.bank 11
hnew0_helper:
  mov a, c
  ldi b, 4
  sub b, a
  mov a, d
  clr c
  test b
  jz mul_done
mul_loop:
  add c, a
  dec b
  jnz mul_loop
mul_done:
  ldi a, 2
  add c, a
  sar c
  sar c
  mov b, c
  test b
  jns pos
  neg b
  ldi a, 8
  add b, a
pos:
  ldi a, 9
  ldi c, 9
  ldi d, bank9_hret
  jmp read_byte_bank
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
    hq = ref.step_q(np.zeros((1, 16), dtype=np.int64), ref.xq[np.array([TOKEN])])[0]
    expected_h_sm = encode_sm(hq).tolist()

    bank2 = build_table() + x_sm.tolist() + [0] * 16 + [0] * 16
    sig_pos = params["sig_lut"][64:]
    tanh_pos = params["tanh_lut"][64:]
    bank4 = list(sig_pos) + [0] * (128 - len(sig_pos))
    bank5 = list(tanh_pos) + [0] * (128 - len(tanh_pos))

    lines = [
        "; full first GRU step for all 16 elements",
        COMMON,
        BANK1,
        BANK7,
        BANK9,
        BANK10,
        BANK11,
        ".bank 2",
        db_lines(bank2, prefix="first_step_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="first_step_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="first_step_bank5"),
    ]
    for i in range(16):
        row = [0] * 96 + list(z["ih_q_sm"][16 + i]) + [0] * 16
        lines.append(f".bank {ZBASE + i}")
        lines.append(db_lines(row, prefix=f"first_step_z{i}"))
        row_n = [0] * 96 + list(z["ih_q_sm"][32 + i]) + [0] * 16
        lines.append(f".bank {NBASE + i}")
        lines.append(db_lines(row_n, prefix=f"first_step_n{i}"))
    lines.append("")
    source = "\n".join(lines)
    with open(os.path.join(HERE, "first_step_test.asm"), "w", encoding="utf-8") as f:
        f.write(source)
    expected = {"token": int(TOKEN), "h_sm": expected_h_sm, "h_int": [int(v) for v in hq]}
    with open(os.path.join(HERE, "first_step_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
