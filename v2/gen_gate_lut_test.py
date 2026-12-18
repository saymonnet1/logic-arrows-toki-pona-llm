#!/usr/bin/env python3
"""Тест v2: dot -> сдвиг/округление -> LUT sigmoid на настоящих весах."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from fixedpoint_q4 import load_q4_params, round_shift_np  # noqa: E402

MAIN = r'''
.bank 1
main:
  ldi a, 5
  st a, 0x3E
  ldi a, 0
  st a, idx

copy_loop:
  ld a, idx
  ldi b, 0xE0
  add b, a
  mov c, b
  ldi a, 3
  ldi d, copy_ret
  jmp copy_byte
copy_ret:
  ld a, idx
  inc a
  st a, idx
  ldi b, 16
  cmp a, b
  jnz copy_loop

  ldi a, 0xC0
  ldi b, 1
  ldi c, after_dot
  ldi d, 2
  jmp enter_dot

after_dot:
  ldi a, 1
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b

  st b, 0x3A
  st c, 0x3B

  ldi a, 0x80
  add b, a
  ldi a, 4
  ldi c, 1
  ldi d, lut_ret
  jmp read_byte_bank
lut_ret:
  ldi b, 0x30
  add a, b
  st a, 0x3C
  hlt

idx db 0
'''.strip()


def decode_sm(row):
    row = np.asarray(row, dtype=np.int64)
    return np.where(row & 8, -(row & 7), row & 7)


def main():
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    manifest = json.load(open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), encoding="utf-8"))
    params = load_q4_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    token_id = manifest["vocab"].index("pona")
    row = 3
    x_sm = z["xq_sm"][token_id]
    weights_sm = z["ih_q_sm"][row]
    raw = int(np.dot(decode_sm(x_sm), decode_sm(weights_sm)))
    pre = int(round_shift_np(np.array([raw]), 1)[0])
    pre = max(-64, min(64, pre))
    sig_pos = params["sig_lut"][64:]
    expected_lut = int(sig_pos[pre]) if pre >= 0 else int(4 - sig_pos[-pre])

    table = build_table()
    data = table + x_sm.tolist() + [0] * 16 + [0] * 16
    bank3 = [0] * 96 + list(weights_sm) + [0] * 16
    bank4 = list(sig_pos) + [0] * (128 - len(sig_pos))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    source = "\n".join([
        "; gate preactivation + sigmoid LUT test",
        COMMON,
        MAIN,
        ".bank 2",
        db_lines(data, prefix="gate_test_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retbank_s db 0",
        "  retaddr_s db 0",
        ".bank 3",
        db_lines(bank3, prefix="gate_test_bank3"),
        ".bank 4",
        db_lines(bank4, prefix="gate_test_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="gate_test_bank5"),
        "",
    ])
    out = os.path.join(HERE, "gate_lut_test.asm")
    with open(out, "w", encoding="utf-8") as f:
        f.write(source)
    expected = {"token": "pona", "row": row, "raw": raw, "pre": pre,
                "lut": expected_lut, "char": chr(0x30 + expected_lut)}
    with open(os.path.join(HERE, "gate_lut_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
