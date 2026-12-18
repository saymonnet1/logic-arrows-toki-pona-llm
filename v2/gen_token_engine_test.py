#!/usr/bin/env python3
"""Многошаговый token engine с выводом слов в терминал."""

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
PUNCT = {".", "!", "?", ",", ";", ":"}
WORD_BANK = 244

BANK1 = r'''
.bank 1
main:
  ldi a, 5
  st a, 0x3E
  ldi a, 8
  ldi b, bank8_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
'''.strip()

BANK3 = r'''
.bank 3
load_x3:
  mov a, c
  ldi b, 116
  add a, b
  st a, emb3
  clr a
  st a, idx3
  ldi a, 3
  st a, ret_bank
copy3:
  ld a, idx3
  ldi b, 0xE0
  add b, a
  ldi c, 0xC0
  add c, a
  ld a, emb3
  ldi d, copy_ret3
  jmp copy_byte
copy_ret3:
  ld a, idx3
  inc a
  st a, idx3
  ldi b, 16
  cmp a, b
  jnz copy3
  ldi a, 8
  ldi d, xload_ret8
  jmp return_bank
emb3 db 0
idx3 db 0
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
  ldi a, 1
  st a, first8

tok_loop8:
  ld c, token8
  ldi d, 0
  ldi a, 3
  ldi b, load_x3
  jmp call_bank
xload_ret8:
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

  ld c, tok8
  ld d, first8
  ldi a, 11
  ldi b, print_word
  jmp call_bank
print_ret8:
  clr a
  st a, first8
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
first8 db 1
tok8 db 0
'''.strip()

BANK11 = r'''
.bank 11
print_word:
  st c, token11
  st d, first11

  mov a, c
  shr a
  shr a
  shr a
  shr a
  ldi b, 244
  add a, b
  st a, wbank11

  ld a, token11
  ldi b, 0x0F
  and a, b
  shl a
  shl a
  shl a
  ldi b, 0x80
  add a, b
  st a, waddr11

  ld a, wbank11
  ld b, waddr11
  ldi c, 11
  ldi d, first_ret11
  jmp read_byte_bank
first_ret11:
  test a
  jz done11
  js punct11

  ld b, first11
  test b
  jnz nospace11
  ldi b, 0x20
  st b, 0x3C
nospace11:
  st a, 0x3C
  jmp rest11

punct11:
  ldi b, 0x7F
  and a, b
  st a, 0x3C
  jmp rest11

rest11:
  ld a, waddr11
  inc a
  st a, waddr11
rest_loop11:
  ld a, wbank11
  ld b, waddr11
  ldi c, 11
  ldi d, rest_ret11
  jmp read_byte_bank
rest_ret11:
  test a
  jz done11
  st a, 0x3C
  jmp rest11

done11:
  ldi a, 8
  ldi d, print_ret8
  jmp return_bank

token11 db 0
first11 db 0
wbank11 db 0
waddr11 db 0
'''.strip()

BANK7 = BANK7_BASE.replace(
    "  cmp a, b\n  jnz copy_loop7\n  hlt\n",
    "  cmp a, b\n  jnz copy_loop7\n  ldi a, 8\n  ldi d, step8_ret\n  jmp return_bank\n",
)
assert BANK7 != BANK7_BASE


def format_tokens(tokens, vocab):
    text = ""
    for token in tokens:
        word = vocab[int(token)]
        if word in PUNCT:
            text += word
        else:
            if text and not text.endswith(" "):
                text += " "
            text += word
    return text.strip()


def word_bank_lines(vocab):
    lines = []
    for bank in range(WORD_BANK, WORD_BANK + 8):
        data = []
        for slot in range(16):
            v = (bank - WORD_BANK) * 16 + slot
            word = vocab[v]
            raw = [ord(ch) for ch in word]
            if word in PUNCT:
                raw[0] |= 0x80
            raw.append(0)
            assert len(raw) <= 8, (v, word, raw)
            raw += [0] * (8 - len(raw))
            data.extend(raw)
        assert len(data) == 128
        lines.append(f".bank {bank}")
        lines.append(db_lines(data, prefix=f"token_engine_words{bank}"))
    return lines


def main():
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    params = load_q4_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    ref = Q4FixedPointGRU(params)
    expected = [int(t) for t in ref.greedy_generate(None, max_new_tokens=MAX_NEW)]
    with open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), encoding="utf-8") as f:
        vocab = json.load(f)["vocab"]
    expected_text = format_tokens(expected, vocab)

    bank2 = build_table() + [0] * 16 + [0] * 16 + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    lines = [
        ".set_terminal_w 40",
        ".set_terminal_h 8",
        "; multi-step token engine with word output",
        COMMON,
        BANK1,
        BANK3,
        BANK8,
        BANK11,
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
    lines.extend(word_bank_lines(vocab))
    lines.append("")
    with open(os.path.join(HERE, "token_engine_test.asm"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(HERE, "token_engine_expected.json"), "w", encoding="utf-8") as f:
        json.dump({"expected": expected, "text": expected_text, "max_new": MAX_NEW},
                  f, ensure_ascii=False, indent=2)
    print(json.dumps({"expected": expected, "text": expected_text}, ensure_ascii=False))


if __name__ == "__main__":
    main()
