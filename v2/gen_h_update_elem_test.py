#!/usr/bin/env python3
"""Тест helper обновления h, читающего h из scratch.

Вход helper: C=z | ((n+4)<<3), D=element index.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402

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
  ldi a, 19
  ldi b, h_update_elem
  ldi c, {packed}
  ldi d, {elem}
  jmp call_bank
hupd9_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt
'''.strip()

BANK19 = r'''
.bank 19
h_update_elem:
  st c, zn19
  mov b, d
  ldi a, 0xD0
  add b, a
  ldi a, 2
  ldi c, 19
  ldi d, hread19
  jmp read_byte_bank
hread19:
  st a, hsm19

  ld a, zn19
  ldi b, 0x07
  and a, b
  st a, z19

  ld a, zn19
  shr a
  shr a
  shr a
  ldi b, 4
  sub a, b
  st a, n19

  ld b, hsm19
  ldi a, h_table
  add b, a
  ld a, b
  st a, h19

  ld a, z19
  ldi b, 4
  sub b, a
  ld a, n19
  clr c
  test b
  jz done1
loop1:
  add c, a
  dec b
  jnz loop1
done1:
  st c, p19

  ld b, z19
  ld a, h19
  clr c
  test b
  jz done2
loop2:
  add c, a
  dec b
  jnz loop2
done2:
  ld a, p19
  add c, a
  ldi a, 2
  add c, a
  sar c
  sar c
  mov b, c
  test b
  jns pos19
  neg b
  ldi a, 8
  add b, a
pos19:
  ldi a, 9
  ldi d, hupd9_ret
  jmp return_bank

zn19 db 0
hsm19 db 0
z19 db 0
n19 db 0
h19 db 0
p19 db 0
h_table db 0,1,2,3,4,5,6,7,0,255,254,253,252,251,250,249
'''.strip()


def signmag(v):
    v = int(v)
    return abs(v) | (8 if v < 0 else 0)


def main():
    z = int(sys.argv[1])
    n = int(sys.argv[2])
    h = int(sys.argv[3])
    elem = 0
    packed = z | ((n + 4) << 3)
    hbuf = [0] * 16
    hbuf[elem] = signmag(h)
    bank2 = build_table() + [0] * 16 + hbuf + [0] * 16
    num = (4 - z) * n + z * h
    hnew = (num + 2) >> 2
    hnew = max(-4, min(4, hnew))
    sm = signmag(hnew)
    source = "\n".join([
        "; h update reading h from scratch",
        COMMON,
        BANK1,
        BANK9.format(packed=packed, elem=elem),
        BANK19,
        ".bank 2",
        db_lines(bank2, prefix="hupd_elem_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        "",
    ])
    with open(os.path.join(HERE, "h_update_elem_test.asm"), "w", encoding="utf-8") as f:
        f.write(source)
    expected = {"z": z, "n": n, "h": h, "hnew": hnew, "signmag": sm}
    with open(os.path.join(HERE, "h_update_elem_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
