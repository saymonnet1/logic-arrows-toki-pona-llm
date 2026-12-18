#!/usr/bin/env python3
"""Чат-движок v2: нижняя строка ввода, верхние три строки — ответы модели."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON, build_table, db_lines  # noqa: E402
from gen_token_engine_test import (  # noqa: E402
    BANK3, BANK7, BANK9, BANK10, BANK11, BANK12, BANK14, BANK16,
    BANK17, BANK19, build_bank13, build_bank18_unique, word_bank_lines,
)
from tokenizer import Tokenizer, PAD, BOS, EOS  # noqa: E402
from eval_fixedpoint import decode_ids  # noqa: E402
from fixedpoint_q4 import Q4FixedPointGRU, load_q4_params  # noqa: E402

MAX_NEW = 24
CHAT_CASES = [
    {"prompt": "toki pona li", "raw": "toki pona li\n"},
    {"prompt": "mi wile", "raw": "mi wile\n"},
    {"prompt": "jan li", "raw": "jan li\n"},
    {"prompt": "ma tomo", "raw": "ma tomo\n"},
    {"prompt": "toki pona li pona", "raw": "toki pona li pona\n"},
    {"prompt": "mi wile", "raw": "MI WILEX\b\n"},
    {"prompt": "mi xyz", "raw": "mi xyz\n"},
]

BANK1 = r'''
.bank 1
main:
  ldi a, 1
  st a, 0x3E
  ldi a, 0x0C
  st a, 0x3C
  ldi a, 8
  ldi b, bank8_main
  ldi c, 0
  ldi d, 0
  jmp call_bank

clear_line1:
  st c, crbank1
  st d, craddr1
  clr a
  st a, line_len
  ldi a, 6
  ldi b, draw_input6
  ldi c, 1
  ldi d, clear_after1
  jmp call_bank
clear_after1:
  ld a, crbank1
  ld d, craddr1
  jmp return_bank

put_char1:
  ld b, line_len
  ldi a, 24
  cmp b, a
  jnc put1_done
  ldi a, line_buf
  add b, a
  st c, b
  ld a, line_len
  inc a
  st a, line_len
put1_done:
  ldi a, 255
  ldi d, put_ret255
  jmp return_bank

backspace1:
  ld a, line_len
  test a
  jz back1_done
  dec a
  st a, line_len
back1_done:
  ldi a, 255
  ldi d, back_ret255
  jmp return_bank

finish_line1:
  ld b, line_len
  ldi a, 254
  ldi d, read_ret254
  jmp return_bank

line_buf db 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
line_len db 0
crbank1 db 0
craddr1 db 0
'''.strip()

BANK6 = r'''
.bank 6
draw_input6:
  st c, rb6_bank
  st d, rb6_addr

  ldi a, 1
  ldi b, line_len
  ldi c, 6
  ldi d, di_len_ret6
  jmp read_byte_bank
di_len_ret6:
  st a, ll6
  ldi b, 11
  cmp a, b
  jc di_vs0
  sub a, b
  st a, vs6
  jmp di_vs_ready
di_vs0:
  clr a
  st a, vs6
di_vs_ready:
  ldi a, 0x0D
  st a, 0x3C
  clr a
  st a, i6
di_loop6:
  ld a, vs6
  ld b, i6
  add a, b
  ld b, ll6
  cmp a, b
  jc di_char6
  ldi a, 32
  jmp di_emit6
di_char6:
  ldi b, line_buf
  add a, b
  mov b, a
  ldi a, 1
  ldi c, 6
  ldi d, di_char_ret6
  jmp read_byte_bank
di_char_ret6:
di_emit6:
  st a, 0x3C
  ld a, i6
  inc a
  st a, i6
  ldi b, 11
  cmp a, b
  jnz di_loop6

  ld a, ll6
  ld b, vs6
  sub a, b
  ldi b, 11
  sub b, a
  test b
  jz di_done6
di_left6:
  ldi a, 0x11
  st a, 0x3C
  dec b
  jnz di_left6
di_done6:
  ld a, rb6_bank
  ld d, rb6_addr
  jmp return_bank

rb6_bank db 0
rb6_addr db 0
ll6 db 0
vs6 db 0
i6 db 0
'''.strip()

BANK15 = r'''
.bank 15
match_word15:
  st c, waddr15
  st d, wlen15
  clr a
  st a, vidx15
mw_try:
  ld a, vidx15
  ldi b, 128
  cmp a, b
  jnc mw_notfound

  mov b, a
  shr b
  shr b
  shr b
  shr b
  ldi c, 244
  add b, c
  st b, tbank15
  ldi b, 0x0F
  and a, b
  shl a
  shl a
  shl a
  ldi b, 0x80
  add a, b
  st a, taddr15

  clr a
  st a, i15
mw_cmp:
  ld a, i15
  ld b, wlen15
  cmp a, b
  jnc mw_endcheck

  ld b, i15
  ld a, waddr15
  add b, a
  ldi a, 1
  ldi c, 15
  ldi d, mw_word_ret
  jmp read_byte_bank
mw_word_ret:
  st a, wch15

  ld b, i15
  ld a, taddr15
  add b, a
  ld a, tbank15
  ldi c, 15
  ldi d, mw_tok_ret
  jmp read_byte_bank
mw_tok_ret:
  ld b, wch15
  cmp a, b
  jnz mw_next
  ld a, i15
  inc a
  st a, i15
  jmp mw_cmp

mw_endcheck:
  ld a, taddr15
  ld b, wlen15
  add a, b
  mov b, a
  ld a, tbank15
  ldi c, 15
  ldi d, mw_null_ret
  jmp read_byte_bank
mw_null_ret:
  test a
  jz mw_found
mw_next:
  ld a, vidx15
  inc a
  st a, vidx15
  jmp mw_try
mw_found:
  ld b, vidx15
  jmp mw_return
mw_notfound:
  ldi b, 3
mw_return:
  ldi a, 253
  ldi d, word_match_ret253
  jmp return_bank

waddr15 db 0
wlen15 db 0
vidx15 db 0
tbank15 db 0
taddr15 db 0
i15 db 0
wch15 db 0
'''.strip()

BANK253 = r'''
.bank 253
tokenize_line253:
  st c, line_len253
  clr a
  st a, pos253
tok_loop253:
  ld a, pos253
  ld b, line_len253
  cmp a, b
  jc tokenize_char253
  ldi a, 254
  ldi d, tok_done254
  jmp return_bank
tokenize_char253:
  ld a, pos253
  ldi b, line_buf
  add a, b
  mov b, a
  ldi a, 1
  ldi c, 253
  ldi d, char_ret253
  jmp read_byte_bank
char_ret253:
  ldi b, 32
  cmp a, b
  jz skip_space253

  ld a, pos253
  st a, wstart253
word_scan253:
  ld a, pos253
  inc a
  st a, pos253
  ld a, pos253
  ld b, line_len253
  cmp a, b
  jnc word_end253
  ld a, pos253
  ldi b, line_buf
  add a, b
  mov b, a
  ldi a, 1
  ldi c, 253
  ldi d, word_char_ret253
  jmp read_byte_bank
word_char_ret253:
  ldi b, 32
  cmp a, b
  jnz word_scan253
word_end253:
  ld a, pos253
  ld b, wstart253
  sub a, b
  st a, wlen253

  ld a, wstart253
  ldi c, line_buf
  add a, c
  mov c, a
  ld d, wlen253
  ldi a, 15
  ldi b, match_word15
  jmp call_bank
word_match_ret253:
  mov c, b
  ldi a, 254
  ldi b, append_token254
  jmp call_bank
append_ret253:
  jmp tok_loop253
skip_space253:
  ld a, pos253
  inc a
  st a, pos253
  jmp tok_loop253

line_len253 db 0
pos253 db 0
wstart253 db 0
wlen253 db 0
'''.strip()

BANK254 = r'''
.bank 254
next_prompt_token254:
  ld a, line_active254
  test a
  jz new_line254
  ld a, tidx254
  ld b, tcount254
  cmp a, b
  jc return_token254
  clr a
  st a, line_active254
  ldi b, 0xFF
  jmp ret254
return_token254:
  ld a, tidx254
  ldi b, tokenbuf254
  add a, b
  ld b, a
  ld a, tidx254
  inc a
  st a, tidx254
  jmp ret254
new_line254:
  ldi a, 255
  ldi b, read_line255
  ldi c, 0
  ldi d, read_ret254
  jmp call_bank
read_ret254:
  clr a
  st a, tcount254
  mov c, b
  ldi a, 253
  ldi b, tokenize_line253
  ldi d, 0
  jmp call_bank
tok_done254:
  ldi a, 1
  ldi b, clear_line1
  ldi c, 254
  ldi d, clear_ret254
  jmp call_bank
clear_ret254:
  ldi a, 1
  st a, line_active254
  clr a
  st a, tidx254
  ld a, tcount254
  test a
  jz no_tokens254
  ldi a, 1
  st a, tidx254
  ld b, tokenbuf254
  jmp ret254
no_tokens254:
  clr a
  st a, line_active254
  ldi b, 0xFF
ret254:
  ldi a, 8
  ldi d, next_ret8
  jmp return_bank

append_token254:
  ld a, tcount254
  ldi b, 8
  cmp a, b
  jnc append_done254
  ldi b, tokenbuf254
  add a, b
  st c, a
  ld a, tcount254
  inc a
  st a, tcount254
append_done254:
  ldi a, 253
  ldi d, append_ret253
  jmp return_bank

tcount254 db 0
tidx254 db 0
line_active254 db 0
tokenbuf254 db 0,0,0,0,0,0,0,0
'''.strip()

BANK255 = r'''
.bank 255
read_line255:
  ldi a, 1
  ldi b, clear_line1
  ldi c, 255
  ldi d, init_ret255
  jmp call_bank
init_ret255:
rl255_loop:
  ldi b, 0x3E
  ld a, b
  test a
  jz rl255_loop
  ldi b, 0x0A
  cmp a, b
  jz rl255_done
  ldi b, 0x08
  cmp a, b
  jz rl255_back
  ldi b, 0x20
  cmp a, b
  jc rl255_loop
  ldi b, 0x7F
  cmp a, b
  jz rl255_loop

  ldi b, "A"
  cmp a, b
  jc rl255_store
  ldi b, "Z" + 1
  cmp a, b
  jnc rl255_store
  ldi b, 0x20
  add a, b
rl255_store:
  mov c, a
  ldi a, 1
  ldi b, put_char1
  jmp call_bank
put_ret255:
  ldi a, 6
  ldi b, draw_input6
  ldi c, 255
  ldi d, draw_ret255
  jmp call_bank
draw_ret255:
  jmp rl255_loop
rl255_back:
  ldi a, 1
  ldi b, backspace1
  jmp call_bank
back_ret255:
  ldi a, 6
  ldi b, draw_input6
  ldi c, 255
  ldi d, draw_ret255
  jmp call_bank
rl255_done:
  ldi a, 1
  ldi b, finish_line1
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
  jnz fetch_prompt8
  ld a, rem8
  test a
  jz end_response8
  jmp gen_head8
fetch_prompt8:
  ldi a, 254
  ldi b, next_prompt_token254
  ldi c, 0
  ldi d, 0
  jmp call_bank
next_ret8:
  ldi c, 0xFF
  cmp b, c
  jz feed_done8
  st b, token8
  jmp tok_loop8
feed_done8:
  clr a
  st a, feed8
  jmp gen_head8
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
  jz end_response8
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
  jmp tok_loop8
end_response8:
  ldi a, 0x0A
  st a, 0x3C
  ldi a, 24
  st a, rem8
  ldi a, 1
  st a, first8
  st a, feed8
  jmp fetch_prompt8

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
    bank2 = build_table() + [0] * 16 + [0] * 16 + [0] * 16
    bank4 = list(params["sig_lut"][64:]) + [0] * (128 - len(params["sig_lut"][64:]))
    bank5 = list(params["tanh_lut"][64:]) + [0] * (128 - len(params["tanh_lut"][64:]))
    bank8 = BANK8.replace("rem8 db 24", f"rem8 db {max_new}").replace("ldi a, 24\n  st a, rem8", f"ldi a, {max_new}\n  st a, rem8")
    lines = [
        ".set_terminal_w 12",
        ".set_terminal_h 4",
        "; chat engine",
        COMMON,
        BANK1,
        BANK6,
        BANK8,
        BANK15,
        BANK253,
        BANK254,
        BANK255,
        BANK3,
        BANK7,
        BANK9,
        BANK10,
        BANK11,
        BANK12,
        BANK14,
        build_bank13(),
        BANK16.replace("lookup_tanh", "h18_lookup_tanh"),
        BANK17,
        build_bank18_unique(),
        BANK19,
        ".bank 2",
        db_lines(bank2, prefix="chat_bank2"),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        db_lines(bank4, prefix="chat_bank4"),
        ".bank 5",
        db_lines(bank5, prefix="chat_bank5"),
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
            lines.append(db_lines(data, prefix=f"chat_bank{bank}"))
    for v in range(128):
        data = [0] * 96 + list(z["emb_q_sm"][v]) + [0] * 16
        lines.append(f".bank {116 + v}")
        lines.append(db_lines(data, prefix=f"chat_emb{v}"))
    lines.extend(word_bank_lines(vocab))
    lines.append("")
    with open(os.path.join(HERE, "chat_engine_test.asm"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    # Эталонный многоходовый чат с сохраняющимся h и эталонным экраном 12×4.
    ref = Q4FixedPointGRU(params)
    tokenizer = Tokenizer.load(os.path.join(ROOT, "data", "v2_tokenizer128.json"))
    hq = np.zeros((1, 16), dtype=np.int64)
    hq = ref.step_q(hq, ref.xq[np.array([BOS])])
    width, height = 12, 4
    console = [[" "] * width for _ in range(height)]
    cursor = 0
    expected_cases = []
    for case in CHAT_CASES:
        prompt_ids = tokenizer.encode_tokens(case["prompt"].split())
        for token in prompt_ids:
            hq = ref.step_q(hq, ref.xq[np.array([token])])
        response_ids = []
        rem = max_new
        while rem > 0:
            scores = ref.token_scores(hq)[0].copy()
            scores[PAD] = -(1 << 60)
            scores[BOS] = -(1 << 60)
            nxt = int(np.argmax(scores))
            if nxt == EOS:
                break
            response_ids.append(nxt)
            hq = ref.step_q(hq, ref.xq[np.array([nxt])])
            rem -= 1
        response_text = decode_ids(response_ids, tokenizer)
        for ch in response_text:
            console[-1][cursor] = ch
            cursor += 1
            if cursor == width:
                console = console[1:] + [[" "] * width]
                cursor = 0
        cursor = 0
        console = console[1:] + [[" "] * width]
        rows = ["".join(row).rstrip() for row in console]
        screen_text = "\n".join(rows).rstrip("\n")
        expected_cases.append({
            "prompt": case["prompt"],
            "raw": [ord(c) for c in case["raw"]],
            "prompt_ids": prompt_ids,
            "response_ids": response_ids,
            "response_text": response_text,
            "console_text": screen_text,
        })
    with open(os.path.join(HERE, "chat_engine_expected.json"), "w", encoding="utf-8") as f:
        json.dump({"max_new": max_new, "width": width, "height": height, "cases": expected_cases},
                  f, ensure_ascii=False, indent=2)
    print(json.dumps({"max_new": max_new, "cases": len(expected_cases)}))


if __name__ == "__main__":
    main()
