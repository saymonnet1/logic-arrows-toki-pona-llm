#!/usr/bin/env python3
"""Тест v2: z/n вентили и обновление h для одного элемента (h=0)."""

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
from fixedpoint_q4 import load_q4_params, round_shift_np  # noqa: E402

TOKEN = 1       # <bos>
ELEM = 12
ROW_Z = 16 + ELEM
ROW_N = 32 + ELEM

MAIN = r'''
.bank 1
main:
  ldi a, 4
  st a, 0x3E
  ldi a, 4
  st a, srcbank
  ldi a, zval
  st a, dst
  ldi a, lookup_sig
  st a, target

gate_loop:
  clr a
  st a, idx
copy_loop:
  ld a, idx
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, srcbank
  ldi d, copy_ret
  jmp copy_byte
copy_ret:
  ld a, idx
  inc a
  st a, idx
  ldi b, 16
  cmp a, b
  jnz copy_loop

  ldi a, 0xD0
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

  mov d, c
  mov c, b
  ldi a, 6
  ld b, target
  jmp call_bank
bank1_ret:
  ld a, dst
  st b, a
  inc a
  st a, dst

  ld a, target
  ldi b, 0x10
  add a, b
  st a, target

  ld a, srcbank
  inc a
  st a, srcbank
  ldi b, 6
  cmp a, b
  jnz gate_loop

  ld b, zval
  ldi c, 4
  sub c, b
  ld a, nval
  clr b
  test c
  jz mul_done
mul_loop:
  add b, a
  dec c
  jnz mul_loop
mul_done:
  ldi a, 2
  add b, a
  sar b
  sar b
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt

idx db 0
srcbank db 0
dst db 0
zval db 0
nval db 0
target db 0
'''.strip()


def decode_sm(row):
    row = np.asarray(row, dtype=np.int64)
    return np.where(row & 8, -(row & 7), row & 7)


def main():
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    params = load_q4_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    manifest = json.load(open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), encoding="utf-8"))
    names = {i: tok for i, tok in enumerate(manifest["vocab"])}
    x_sm = z["xq_sm"][TOKEN]
    xq = decode_sm(x_sm)
    W = decode_sm(z["ih_q_sm"])
    pre = [int(round_shift_np(np.array([int(xq @ W[r])]), 1)[0]) for r in (ROW_Z, ROW_N)]
    sig_pos = params["sig_lut"][64:]
    tanh_pos = params["tanh_lut"][64:]
    zval = int(sig_pos[pre[0]]) if pre[0] >= 0 else int(4 - sig_pos[-pre[0]])
    nval = int(tanh_pos[pre[1]]) if pre[1] >= 0 else int(-tanh_pos[-pre[1]])
    hnew = int(np.clip(round_shift_np(np.array([(4 - zval) * nval]), 2)[0], -4, 4))
    expected = {
        "token_id": TOKEN, "token": names[TOKEN], "elem": ELEM,
        "row_z": ROW_Z, "row_n": ROW_N,
        "pre_z": pre[0], "pre_n": pre[1], "z": zval, "n": nval, "hnew": hnew,
    }

    bank2 = build_table() + x_sm.tolist() + [0] * 16 + [0] * 16
    bank4 = list(sig_pos) + [0] * (96 - len(sig_pos)) + list(z["ih_q_sm"][ROW_Z]) + [0] * 16
    bank5 = list(tanh_pos) + [0] * (96 - len(tanh_pos)) + list(z["ih_q_sm"][ROW_N]) + [0] * 16
    source = "\n".join([
        "; one-element z/n/h update test",
        COMMON,
        MAIN,
        ".bank 2",
        db_lines(bank2, prefix="gate_step_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="gate_step_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="gate_step_bank5"),
        HELPER,
        "",
    ])
    out = os.path.join(HERE, "gate_step_test.asm")
    with open(out, "w", encoding="utf-8") as f:
        f.write(source)
    with open(os.path.join(HERE, "gate_step_expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
