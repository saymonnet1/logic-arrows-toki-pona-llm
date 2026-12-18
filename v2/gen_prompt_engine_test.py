#!/usr/bin/env python3
"""GRU-движок v2 с промптом, который вводится token id через порт 0x3E.

Протокол: после BOS движок читает байты; байт 0xFF завершает промпт.
"""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from tokenizer import Tokenizer  # noqa: E402
from eval_fixedpoint import decode_ids  # noqa: E402
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402
from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from gen_token_engine_test import (  # noqa: E402
    BANK3, BANK7, BANK9, BANK10, BANK11, BANK12, BANK14, BANK16,
    BANK17, BANK19, build_bank13, build_bank18_unique, word_bank_lines,
)

MAX_NEW = 24
PROMPTS = [
    "",
    "toki pona li",
    "mi wile",
    "jan li",
    "ma tomo",
    "tenpo ni la",
    "toki pona li pona",
    "mi moku e telo",
]

BANK1 = r'''
.bank 1
main:
  ldi a, 8
  ldi b, bank8_main
  ldi c, 0
  ldi d, 0
  jmp call_bank
'''.strip()

BANK8 = r'''
.bank 8
bank8_main:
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
  ld a, feed8
  test a
  jz gen_head8
feed_read8:
  ldi b, 0x3E
  ld a, b
  test a
  jz feed_read8
  ldi b, 0xFF
  cmp a, b
  jz feed_done8
  st a, token8
  jmp tok_loop8
feed_done8:
  ldi a, 5
  st a, 0x3E
  clr a
  st a, feed8
gen_head8:
  ldi a, 10
  ldi b, output_head
  ldi c, 0
  ldi d, 0
  jmp call_bank
out8_ret:
  st b, tok8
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
feed8 db 1
rem8 db 24
first8 db 1
tok8 db 0
'''.strip()


def main():
    max_new = int(sys.argv[1]) if len(sys.argv) > 1 else MAX_NEW
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    params = load_q4_params(os.path.join(ROOT, "models", "gru_v2_qat4.pt"))
    with open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), encoding="utf-8") as f:
        vocab = json.load(f)["vocab"]
    ref = Q4FixedPointGRU(params)
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    cases = []
    for prompt in PROMPTS:
        prompt_ids = tokenizer.encode_tokens(prompt.split())
        generated = ref.greedy_generate(tokenizer, prompt_ids=prompt_ids, max_new_tokens=max_new)
        cases.append({
            "prompt": prompt,
            "prompt_ids": prompt_ids,
            "expected_ids": [int(t) for t in generated],
            "expected_text": decode_ids(generated, tokenizer),
        })
    bank2 = build_table() + [0] * 16 + [0] * 16 + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    bank8 = BANK8.replace("rem8 db 24", f"rem8 db {max_new}")
    lines = [
        ".set_terminal_w 120",
        ".set_terminal_h 8",
        "; prompt engine",
        COMMON,
        BANK1,
        BANK3,
        bank8,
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
        db_lines(bank2, prefix="prompt_engine_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="prompt_engine_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="prompt_engine_bank5"),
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
            lines.append(db_lines(data, prefix=f"prompt_engine_bank{bank}"))
    for v in range(128):
        data = [0] * 96 + list(z["emb_q_sm"][v]) + [0] * 16
        lines.append(f".bank {116 + v}")
        lines.append(db_lines(data, prefix=f"prompt_engine_emb{v}"))
    lines.extend(word_bank_lines(vocab))
    lines.append("")
    with open(os.path.join(HERE, "prompt_engine_test.asm"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(HERE, "prompt_engine_expected.json"), "w", encoding="utf-8") as f:
        json.dump({"max_new": max_new, "cases": cases}, f, ensure_ascii=False, indent=2)
    print(json.dumps({"max_new": max_new, "prompts": PROMPTS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
