#!/usr/bin/env python3
"""Тест v2: helper обновления h при h≠0.

Вход helper: C=z, D=(n+4)<<4 | (h+4). Возврат: B=sign-magnitude h_new.
"""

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
  ldi a, 9
  ldi b, bank9_main
  ldi c, 0
  ldi d, 0
  jmp call_bank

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

.bank 9
bank9_main:
  ldi a, 15
  ldi b, h_update
  ldi c, {z}
  ldi d, {packed}
  jmp call_bank
hupd_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt

.bank 15
h_update:
  st c, z15

  mov a, d
  ldi b, 0x0F
  and a, b
  ldi b, 4
  sub a, b
  st a, h15

  mov a, d
  shr a
  shr a
  shr a
  shr a
  ldi b, 4
  sub a, b
  st a, n15

  ld a, z15
  ldi b, 4
  sub b, a
  ld a, n15
  clr c
  test b
  jz done1
loop1:
  add c, a
  dec b
  jnz loop1
done1:
  st c, p15

  ld b, z15
  ld a, h15
  clr c
  test b
  jz done2
loop2:
  add c, a
  dec b
  jnz loop2
done2:
  ld a, p15
  add c, a
  ldi a, 2
  add c, a
  sar c
  sar c
  mov b, c
  test b
  jns pos15
  neg b
  ldi a, 8
  add b, a
pos15:
  ldi a, 9
  ldi d, hupd_ret
  jmp return_bank

z15 db 0
h15 db 0
n15 db 0
p15 db 0
'''.strip()


def main():
    z = int(sys.argv[1])
    n = int(sys.argv[2])
    h = int(sys.argv[3])
    packed = ((n + 4) << 4) | (h + 4)
    num = (4 - z) * n + z * h
    hnew = (num + 2) >> 2
    hnew = max(-4, min(4, hnew))
    signmag = abs(hnew) | (8 if hnew < 0 else 0)
    source = COMMON + "\n" + SOURCE.format(z=z, packed=packed) + "\n"
    with open(os.path.join(HERE, "h_update_test.asm"), "w", encoding="utf-8") as f:
        f.write(source)
    expected = {"z": z, "n": n, "h": h, "hnew": hnew, "signmag": signmag}
    with open(os.path.join(HERE, "h_update_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
