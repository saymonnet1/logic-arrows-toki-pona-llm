#!/usr/bin/env python3
"""Сгенерировать тестовый v2-микроядерный dot-product."""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dot_test.asm")
EXPECTED = os.path.join(HERE, "dot_test_expected.json")

COMMON = r'''
jmp main

enter_dot:
  ld a, next_bank
  st a, 0x3F
  jmp dot

dot:
  ldi a, 0
  st a, acc_lo
  st a, acc_hi
  ldi d, 0
dot_loop:
  ldi b, 0xC0
  add b, d
  ld a, b
  st a, xb
  ldi c, 0xD0
  add c, d
  ld a, c
  st a, wb

  ld a, wb
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a
  st b, sgn
  st c, wmag

  ld a, xb
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a

  ld a, sgn
  xor b, a
  st b, sgn

  ld b, wmag
  mov a, c
  jmp dot_after_ports
port_pad db 0,0,0,0,0,0
dot_after_ports:
  shl a
  shl a
  shl a
  or a, b

  ldi b, 0x80
  add b, a
  ld a, b

  ld b, sgn
  test b
  jz dot_pos

  ld b, acc_lo
  sub b, a
  st b, acc_lo
  ld b, acc_hi
  ldi c, 0
  sbb b, c
  st b, acc_hi
  jmp dot_next

dot_pos:
  ld b, acc_lo
  add b, a
  st b, acc_lo
  ld b, acc_hi
  ldi c, 0
  adc b, c
  st b, acc_hi

dot_next:
  inc d
  ldi a, 16
  cmp d, a
  jnz dot_loop

  ld a, ret_bank
  st a, 0x3F
  ld a, ret_addr
  jmp a

next_bank db 0
ret_bank db 0
ret_addr db 0
xb db 0
wb db 0
wmag db 0
sgn db 0
acc_lo db 0
acc_hi db 0
'''.strip()

MAIN = r'''
.bank 1
main:
  ldi a, 5
  st a, 0x3E
  ldi a, 1
  st a, ret_bank
  ldi a, after_dot
  st a, ret_addr
  ldi a, 2
  st a, next_bank
  jmp enter_dot

after_dot:
  ld a, acc_lo
  st a, 0x3A
  ld a, acc_hi
  st a, 0x3B
  ldi a, 0x2E
  st a, 0x3C
  hlt
'''.strip()


def build_table():
    return [(x * w) for x in range(8) for w in range(8)]


def build_pattern():
    xmag = [4, 7, 6, 3, 6, 7, 0, 4, 1, 7, 6, 6, 6, 0, 2, 7]
    wmag = [1, 7, 7, 3, 2, 6, 4, 3, 1, 1, 3, 1, 7, 5, 2, 6]
    xsign = [-1, 1, 1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1, -1, 1]
    wsign = [1, 1, 1, -1, 1, -1, -1, 1, 1, 1, 1, -1, 1, -1, 1, 1]
    act = [m if s > 0 else 0x08 | m for m, s in zip(xmag, xsign)]
    weights = [m if s > 0 else 0x08 | m for m, s in zip(wmag, wsign)]
    expected = sum(x * w * xs * ws for x, w, xs, ws in zip(xmag, wmag, xsign, wsign))
    return act, weights, expected


def db_lines(value, count=32, prefix="b2"):
    lines = []
    for i in range(0, len(value), count):
        label = f"{prefix}_{i // count}"
        lines.append(f"  {label} db " + ",".join(str(v) for v in value[i:i + count]))
    return "\n".join(lines)


def main():
    table = build_table()
    act, weights, expected = build_pattern()
    data = table + act + weights
    data += [0] * (128 - len(data))
    source = "\n".join([
        "; dot-product microkernel test",
        COMMON,
        MAIN,
        ".bank 2",
        db_lines(data, prefix="dot_test_bank2"),
        "",
    ])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(source)
    with open(EXPECTED, "w", encoding="utf-8") as f:
        json.dump({"expected": expected}, f)
    print("written", OUT, "expected", expected)


if __name__ == "__main__":
    main()
