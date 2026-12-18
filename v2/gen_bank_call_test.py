#!/usr/bin/env python3
"""Тест v2: вызов процедуры в банке 6 и возврат в банк 1."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from gen_dot_test import COMMON  # noqa: E402

SOURCE = r'''
.bank 1
main:
  ldi a, 4
  st a, 0x3E
  ldi a, 6
  ldi b, bank6_add
  ldi c, 7
  ldi d, 5
  jmp call_bank

bank_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt

.bank 2
  pad db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  pad2 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  pad3 db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
  wmag_s db 0
  sgn_s db 0
  acc_lo_s db 0
  acc_hi_s db 0
  abase_s db 0
  retaddr_s db 0

.bank 6
bank6_add:
  mov b, c
  add b, d
  ldi a, 1
  ldi c, 1
  ldi d, bank_ret
  jmp read_byte_bank
'''.strip()

# COMMON contains its own jmp main and read/call helpers.
source = COMMON + "\n" + SOURCE + "\n"


def main():
    path = os.path.join(HERE, "bank_call_test.asm")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    expected = {"c": 7, "d": 5, "sum": 12}
    with open(os.path.join(HERE, "bank_call_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected))


if __name__ == "__main__":
    main()
