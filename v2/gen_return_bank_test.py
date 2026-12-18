#!/usr/bin/env python3
"""Тест common-рутины return_bank: 16-битный результат в B:C."""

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
  ldi b, bank6_get
  ldi c, 0
  ldi d, 0
  jmp call_bank
bank1_ret:
  st b, 0x3A
  st c, 0x3B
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
bank6_get:
  ldi b, 0x34
  ldi c, 0x12
  ldi a, 1
  ldi d, bank1_ret
  jmp return_bank
'''.strip()


def main():
    source = COMMON + "\n" + SOURCE + "\n"
    with open(os.path.join(HERE, "return_bank_test.asm"), "w", encoding="utf-8") as f:
        f.write(source)
    expected = {"value": 0x1234}
    with open(os.path.join(HERE, "return_bank_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected))


if __name__ == "__main__":
    main()
