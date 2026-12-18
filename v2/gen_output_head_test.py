#!/usr/bin/env python3
"""Тест v2: output head — argmax по 128 embedding-строкам."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402

TOKEN = 18
EMB_BASE = 116

BANK1 = r'''
.bank 1
main:
  ldi a, 4
  st a, 0x3E
  ldi a, 8
  ldi b, bank8_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
'''.strip()

BANK8 = r'''
.bank 8
bank8_main:
  ldi a, 10
  ldi b, output_head
  ldi c, 0
  ldi d, 0
  jmp call_bank
out8_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt
'''.strip()

BANK10 = r'''
.bank 10
output_head:
  ldi a, 10
  st a, ret_bank
  clr a
  st a, vidx10
  ldi a, 0x3F
  st a, bestlo10
  ldi a, 0xFE
  st a, besthi10
  clr a
  st a, besttok10

vloop10:
  ld a, vidx10
  ldi b, 116
  add a, b
  st a, embbank10
  clr a
  st a, idx10
copy10:
  ld a, idx10
  ldi b, 0xE0
  add b, a
  mov c, b
  ld a, embbank10
  ldi d, copy_ret10
  jmp copy_byte
copy_ret10:
  ld a, idx10
  inc a
  st a, idx10
  ldi b, 16
  cmp a, b
  jnz copy10

  ldi a, 0xE0
  ldi c, after_dot10
  ldi d, 2
  jmp enter_dot
after_dot10:
  ld a, vidx10
  test a
  jz notbest10
  ldi d, 1
  cmp a, d
  jz notbest10

  ld a, besthi10
  cmp c, a
  jz lowcmp10
  js notbest10
  jmp newbest10
lowcmp10:
  ld a, bestlo10
  cmp b, a
  jc notbest10
  jz notbest10
newbest10:
  st b, bestlo10
  st c, besthi10
  ld a, vidx10
  st a, besttok10
notbest10:
  ld a, vidx10
  inc a
  st a, vidx10
  ldi b, 128
  cmp a, b
  jnz vloop10

  ld b, besttok10
  ldi a, 8
  ldi d, out8_ret
  jmp return_bank

vidx10 db 0
embbank10 db 0
idx10 db 0
bestlo10 db 0
besthi10 db 0
besttok10 db 0
'''.strip()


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
    h0 = ref.step_q(np.zeros((1, 16), dtype=np.int64), ref.xq[np.array([TOKEN])])[0]
    h0_sm = encode_sm(h0)
    emb = decode_sm(z["emb_q_sm"])
    scores = h0 @ emb.T
    expected = int(np.argmax(scores))

    bank2 = build_table() + [0] * 16 + h0_sm.tolist() + [0] * 16
    lines = [
        "; output head argmax over 128 tokens",
        COMMON,
        BANK1,
        BANK8,
        BANK10,
        ".bank 2",
        db_lines(bank2, prefix="output_head_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
    ]
    for v in range(128):
        data = [0] * 96 + list(z["emb_q_sm"][v]) + [0] * 16
        lines.append(f".bank {EMB_BASE + v}")
        lines.append(db_lines(data, prefix=f"output_head_emb{v}"))
    lines.append("")
    with open(os.path.join(HERE, "output_head_test.asm"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(HERE, "output_head_expected.json"), "w", encoding="utf-8") as f:
        json.dump({"expected": expected, "score": int(scores[expected])}, f, ensure_ascii=False, indent=2)
    print(json.dumps({"expected": expected, "score": int(scores[expected])}))


if __name__ == "__main__":
    main()
