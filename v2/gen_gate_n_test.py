#!/usr/bin/env python3
"""Тест v2: n-вентиль с вкладом x, h и r * b_n."""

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
ELEM = 0
IH_BANK = 52
HH_BANK = 100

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
  ldi a, 16
  ldi b, gate_n
  ldi c, {elem}
  ldi d, {rval}
  jmp call_bank
n9_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt
'''.strip()

BANK16 = r'''
.bank 16
gate_n:
  st c, elem16
  st d, r16

  mov a, c
  ldi b, 52
  add a, b
  st a, ih16
  mov a, c
  ldi b, 100
  add a, b
  st a, hh16

  clr a
  st a, step16

  ldi a, 17
  ldi b, dot_row2
  ld c, ih16
  ldi d, 0xD0
  jmp call_bank
dot16_ret:
  ld a, step16
  test a
  jnz second16
  st b, anlo16
  st c, anhi16
  ldi a, 1
  st a, step16

  ldi a, 17
  ldi b, dot_row2
  ld c, hh16
  ldi d, 0xE0
  jmp call_bank
second16:
  st b, bnlo16
  st c, bnhi16

  clr b
  clr c
  ld d, r16
  test d
  jz mul_done16
mul_loop16:
  ld a, bnlo16
  add b, a
  ld a, bnhi16
  adc c, a
  dec d
  jnz mul_loop16
mul_done16:
  ldi a, 2
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b
  sar c
  rcr b

  ld a, anlo16
  add b, a
  ld a, anhi16
  adc c, a

  mov d, c
  mov c, b
  ldi a, 18
  ldi b, lookup_tanh
  jmp call_bank
lut16_ret:
  ldi a, 9
  ldi d, n9_ret
  jmp return_bank

elem16 db 0
r16 db 0
ih16 db 0
hh16 db 0
step16 db 0
anlo16 db 0
anhi16 db 0
bnlo16 db 0
bnhi16 db 0
'''.strip()

BANK17 = r'''
.bank 17
dot_row2:
  st c, src17
  st d, abase17
  ldi a, 17
  st a, ret_bank
  clr a
  st a, idx17
copy17:
  ld a, idx17
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, src17
  ldi d, copy_ret17
  jmp copy_byte
copy_ret17:
  ld a, idx17
  inc a
  st a, idx17
  ldi b, 16
  cmp a, b
  jnz copy17

  ld a, abase17
  ldi c, after_dot17
  ldi d, 2
  jmp enter_dot
after_dot17:
  ldi a, 1
  add b, a
  ldi a, 0
  adc c, a
  sar c
  rcr b
  ldi a, 16
  ldi d, dot16_ret
  jmp return_bank

src17 db 0
abase17 db 0
idx17 db 0
'''.strip()


def build_bank18():
    h = HELPER.replace(".bank 6", ".bank 18", 1)
    h = h.replace("  ldi c, 6\n  ldi d, nh_read_ret", "  ldi c, 18\n  ldi d, nh_read_ret")
    h = h.replace("  ldi a, 1\n  ldi c, 1\n  ldi d, bank1_ret\n  jmp read_byte_bank",
                  "  ldi a, 16\n  ldi d, lut16_ret\n  jmp return_bank")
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
    ih = decode_sm(z["ih_q_sm"])
    hh = decode_sm(z["hh_q_sm"])

    r_pre = int(round_shift_np(np.array([int(xq @ ih[ELEM])]), 1)[0]) + \
            int(round_shift_np(np.array([int(hdec @ hh[ELEM])]), 1)[0])
    r_pre = max(-64, min(64, r_pre))
    rval = int(params["sig_lut"][r_pre + 64])

    a = int(round_shift_np(np.array([int(xq @ ih[32 + ELEM])]), 1)[0])
    b = int(round_shift_np(np.array([int(hdec @ hh[32 + ELEM])]), 1)[0])
    pre = a + int(round_shift_np(np.array([rval * b]), 2)[0])
    pre = max(-64, min(64, pre))
    nval = int(params["tanh_lut"][pre + 64])

    bank2 = build_table() + x_sm.tolist() + h_sm.tolist() + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    bank36 = [0] * 96 + list(z["ih_q_sm"][32 + ELEM]) + [0] * 16
    bank84 = [0] * 96 + list(z["hh_q_sm"][32 + ELEM]) + [0] * 16
    source = "\n".join([
        "; n gate with r * b_n",
        COMMON,
        BANK1,
        BANK9.format(elem=ELEM, rval=rval),
        BANK16,
        BANK17,
        build_bank18(),
        ".bank 2",
        db_lines(bank2, prefix="gate_n_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="gate_n_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="gate_n_bank5"),
        f".bank {IH_BANK}",
        db_lines(bank36, prefix="gate_n_bank36"),
        f".bank {HH_BANK}",
        db_lines(bank84, prefix="gate_n_bank84"),
        "",
    ])
    with open(os.path.join(HERE, "gate_n_test.asm"), "w", encoding="utf-8") as f:
        f.write(source)
    expected = {"r": rval, "a": a, "b": b, "pre": pre, "n": nval}
    with open(os.path.join(HERE, "gate_n_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
