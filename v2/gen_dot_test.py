#!/usr/bin/env python3
"""Сгенерировать тестовый v2-микроядерный dot-product (две базы активаций)."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "dot_test.asm")
EXPECTED = os.path.join(HERE, "dot_test_expected.json")

COMMON = r'''
; Вход: A=база активаций + 0x10 (0xD0=x, 0xE0=h), C=адрес возврата,
; D=scratch-банк (2). Банк возврата — переменная ret_bank.
; Результат после возврата: B=acc_lo, C=acc_hi (signed 16 bit).
jmp main

enter_dot:
  st d, 0x3F
  st a, abase_s
  st c, retaddr_s
  jmp dot

dot:
  clr a
  st a, acc_lo_s
  st a, acc_hi_s
  ldi d, 0xF0
dot_loop:
  ldi c, 0xF0
  add c, d
  ld a, c
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a
  st b, sgn_s
  st c, wmag_s

  ld a, abase_s
  add a, d
  mov b, a
  ld a, b
  ldi b, 0x08
  and b, a
  ldi c, 0x07
  and c, a

  ld a, sgn_s
  xor b, a
  neg b
  sar b
  sar b
  sar b
  st b, sgn_s
  ld b, wmag_s
  mov a, c
  shl a
  shl a

  jmp dot_after_ports
port_pad db 0,0,0,0,0,0
dot_after_ports:
  shl a
  or a, b

  ldi b, 0x80
  add b, a
  ld a, b

  ld b, sgn_s
  test a
  jnz dot_nz
  clr b
dot_nz:
  xor a, b
  sub a, b
  ld c, acc_lo_s
  add c, a
  st c, acc_lo_s
  ld c, acc_hi_s
  adc c, b
  st c, acc_hi_s

  inc d
  jnz dot_loop

  ld a, ret_bank
  ld d, retaddr_s
  ld b, acc_lo_s
  ld c, acc_hi_s
  st a, 0x3F
  jmp d

; Копировать один байт: A=банк-источник, B=адрес источника,
; C=адрес в scratch-банке, D=адрес возврата. Банк возврата — ret_bank.
copy_byte:
  st a, 0x3F
  ld a, b
  ldi b, 2
  st b, 0x3F
  st a, c
  ld a, ret_bank
  st a, 0x3F
  jmp d

; Прочитать байт: A=банк, B=адрес, C=банк возврата, D=адрес возврата.
; Результат в A. C должен содержать банк возврата (обычно 1).
read_byte_bank:
  st a, 0x3F
  ld a, b
  st c, 0x3F
  jmp d

; Вызвать код в другом банке: A=банк, B=адрес; C,D остаются аргументами.
; Вызываемая процедура должна сама вернуться через read_byte_bank/return.
call_bank:
  st a, 0x3F
  jmp b

; Возврат в банк: A=банк, D=адрес; B/C сохраняются.
return_bank:
  st a, 0x3F
  jmp d

ret_bank db 1
'''.strip()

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

  ldi a, 0xE0
  ldi c, after_dot
  ldi d, 2
  jmp enter_dot

after_dot:
  st b, 0x3A
  st c, 0x3B
  ldi a, 0x2E
  st a, 0x3C
  hlt

idx db 0
'''.strip()


def build_table():
    return [(x * w) for x in range(8) for w in range(8)]


def build_pattern():
    wmag = [1, 7, 7, 3, 2, 6, 4, 3, 1, 1, 3, 1, 7, 5, 2, 6]
    wsign = [1, 1, 1, -1, 1, -1, -1, 1, 1, 1, 1, -1, 1, -1, 1, 1]
    xmag = [1, 2, 3, 4, 5, 6, 7, 1, 2, 3, 4, 5, 6, 7, 1, 2]
    xsign = [-1 if i % 3 == 0 else 1 for i in range(16)]
    hmag = [4, 7, 6, 3, 6, 7, 0, 4, 1, 7, 6, 6, 6, 0, 2, 7]
    hsign = [-1, 1, 1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1, -1, 1]
    act_x = [m if s > 0 else 0x08 | m for m, s in zip(xmag, xsign)]
    act_h = [m if s > 0 else 0x08 | m for m, s in zip(hmag, hsign)]
    weights = [m if s > 0 else 0x08 | m for m, s in zip(wmag, wsign)]
    expected_x = sum(x * w * xs * ws for x, w, xs, ws in zip(xmag, wmag, xsign, wsign))
    expected_h = sum(x * w * xs * ws for x, w, xs, ws in zip(hmag, wmag, hsign, wsign))
    return act_x, act_h, weights, expected_x, expected_h


def db_lines(value, count=32, prefix="b2"):
    lines = []
    for i in range(0, len(value), count):
        label = f"{prefix}_{i // count}"
        lines.append(f"  {label} db " + ",".join(str(v) for v in value[i:i + count]))
    return "\n".join(lines)


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "h"
    if base not in ("x", "h"):
        raise SystemExit("base must be x or h")
    table = build_table()
    act_x, act_h, weights, expected_x, expected_h = build_pattern()
    expected = expected_x if base == "x" else expected_h
    abase = "0xD0" if base == "x" else "0xE0"
    data = table + act_x + act_h + [0] * 16
    data += [0] * (112 - len(data))
    bank3 = [0] * 96 + weights + [0] * 16
    main_code = MAIN.replace("  ldi a, 0xE0", f"  ldi a, {abase}")
    source = "\n".join([
        "; dot-product microkernel test",
        COMMON,
        main_code,
        ".bank 2",
        db_lines(data, prefix="dot_test_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 3",
        db_lines(bank3, prefix="dot_test_bank3"),
        "",
    ])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(source)
    with open(EXPECTED, "w", encoding="utf-8") as f:
        json.dump({"base": base, "expected": expected}, f)
    print("written", OUT, "base", base, "expected", expected)


if __name__ == "__main__":
    main()
