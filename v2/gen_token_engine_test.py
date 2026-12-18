#!/usr/bin/env python3
"""Многошаговый token engine: BOS -> GRU -> output head -> следующий токен."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from gen_full_step_test import BANK7 as BANK7_BASE, BANK9  # noqa: E402
from gen_full_elem_test import (  # noqa: E402
    BANK12, BANK14, BANK16, BANK17, BANK19,
    build_bank13, build_bank18_unique,
)
from gen_output_head_test import BANK10  # noqa: E402
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402

MAX_NEW = 8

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
  ldi a, 1
  st a, token8
  clr a
  st a, pos8
  ldi a, 8
  st a, rem8

tok_loop8:
  ld a, token8
  ldi b, 116
  add a, b
  st a, emb8
  clr a
  st a, idx8
  ldi a, 8
  st a, ret_bank
copyx8:
  ld a, idx8
  ldi b, 0xE0
  add b, a
  ldi c, 0xC0
  add c, a
  ld a, emb8
  ldi d, copyx_ret8
  jmp copy_byte
copyx_ret8:
  ld a, idx8
  inc a
  st a, idx8
  ldi b, 16
  cmp a, b
  jnz copyx8

  ldi a, 7
  ldi b, bank7_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
step8_ret:
  ldi a, 10
  ldi b, output_head
  ldi c, 0
  ldi d, 0
  jmp call_bank
out8_ret:
  st b, tok8

  ld a, pos8
  ldi c, 0xF6
  add c, a
  ldi a, 8
  st a, ret_bank
  ldi b, tok8
  ldi d, copytok_ret8
  jmp copy_byte
copytok_ret8:
  ld a, tok8
  ldi b, 2
  cmp a, b
  jz done8

  ld a, tok8
  st a, token8
  ld a, pos8
  inc a
  st a, pos8
  ld a, rem8
  dec a
  st a, rem8
  jnz tok_loop8
  jmp done8

done8:
  ldi a, 0xAA
  st a, 0x3A
  ldi a, 0x55
  st a, 0x3B
spin8:
  jmp spin8

token8 db 1
pos8 db 0
rem8 db 8
emb8 db 0
idx8 db 0
tok8 db 0
'''.strip()

BANK7 = BANK7_BASE.replace(
    "  cmp a, b\n  jnz copy_loop7\n  hlt\n",
    "  cmp a, b\n  jnz copy_loop7\n  ldi a, 8\n  ldi d, step8_ret\n  jmp return_bank\n",
)
assert BANK7 != BANK7_BASE


def main():
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    params = load_q4_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    ref = Q4FixedPointGRU(params)
    expected = [int(t) for t in ref.greedy_generate(None, max_new_tokens=MAX_NEW)]

    bank2 = build_table() + [0] * 16 + [0] * 16 + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    lines = [
        "; multi-step token engine",
        COMMON,
        BANK1,
        BANK8,
        BANK7,
        BANK9,
        BANK12,
        BANK14,
        build_bank13(),
        BANK16.replace("lookup_tanh", "h18_lookup_tanh"),
        BANK17,
        build_bank18_unique(),
        BANK19,
        BANK10,
        ".bank 2",
        db_lines(bank2, prefix="token_engine_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        "  tokbuf8 db 0,0,0,0,0,0,0,0",
        ".bank 4",
        db_lines(bank4, prefix="token_engine_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="token_engine_bank5"),
    ]
    for i in range(16):
        mapping = {
            20 + i: z["ih_q_sm"][i],
            36 + i: z["ih_q_sm"][16 + i],
            52 + i: z["ih_q_sm"][32 + i],
            68 + i: z["hh_q_sm"][i],
            84 + i: z["hh_q_sm"][16 + i],
            100 + i: z["hh_q_sm"][32 + i],
        }
        for bank, row in mapping.items():
            data = [0] * 96 + list(row) + [0] * 16
            lines.append(f".bank {bank}")
            lines.append(db_lines(data, prefix=f"token_engine_bank{bank}"))
    for v in range(128):
        data = [0] * 96 + list(z["emb_q_sm"][v]) + [0] * 16
        lines.append(f".bank {116 + v}")
        lines.append(db_lines(data, prefix=f"token_engine_emb{v}"))
    lines.append("")
    with open(os.path.join(HERE, "token_engine_test.asm"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(HERE, "token_engine_expected.json"), "w", encoding="utf-8") as f:
        json.dump({"expected": expected, "max_new": MAX_NEW}, f, ensure_ascii=False, indent=2)
    print(json.dumps({"expected": expected}))


if __name__ == "__main__":
    main()
