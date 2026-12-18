#!/usr/bin/env python3
"""Тест v2: управление в банке 7 вызывает copy_byte и dot с возвратом в банк 7."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402

SOURCE = r'''
.bank 1
main:
  ldi a, 7
  ldi b, bank7_main
  ldi c, 0
  ldi d, 0
  jmp call_bank

.bank 7
bank7_main:
  ldi a, 4
  st a, 0x3E
  ldi a, 7
  st a, copy_retbank
  st a, dot_retbank

  ldi a, 0
  st a, idx7
copy7:
  ld a, idx7
  ldi b, 0xE0
  add b, a
  mov c, b
  ldi a, 3
  ldi d, copy7_ret
  jmp copy_byte
copy7_ret:
  ld a, idx7
  inc a
  st a, idx7
  ldi b, 16
  cmp a, b
  jnz copy7

  ldi a, 0xD0
  ldi c, after_dot7
  ldi d, 2
  jmp enter_dot
after_dot7:
  st b, 0x3A
  st c, 0x3B
  hlt

idx7 db 0
'''.strip()


def decode_sm(row):
    row = np.asarray(row, dtype=np.int64)
    return np.where(row & 8, -(row & 7), row & 7)


def main():
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    manifest = json.load(open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), encoding="utf-8"))
    token_id = manifest["vocab"].index("toki")
    x_sm = z["xq_sm"][token_id]
    weights_sm = z["ih_q_sm"][0]
    expected = int(np.dot(decode_sm(x_sm), decode_sm(weights_sm)))
    bank2 = build_table() + x_sm.tolist() + [0] * 16 + [0] * 16
    bank3 = [0] * 96 + list(weights_sm) + [0] * 16
    source = "\n".join([
        "; bank7 control: copy + dot",
        COMMON,
        SOURCE,
        ".bank 2",
        db_lines(bank2, prefix="bank7_test_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 3",
        db_lines(bank3, prefix="bank7_test_bank3"),
        "",
    ])
    with open(os.path.join(HERE, "bank7_control_test.asm"), "w", encoding="utf-8") as f:
        f.write(source)
    with open(os.path.join(HERE, "bank7_control_expected.json"), "w", encoding="utf-8") as f:
        json.dump({"expected": expected}, f, ensure_ascii=False, indent=2)
    print(json.dumps({"expected": expected}))


if __name__ == "__main__":
    main()
