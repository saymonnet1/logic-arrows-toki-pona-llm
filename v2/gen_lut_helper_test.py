#!/usr/bin/env python3
"""Тест банковского helper: clamp/sign + LUT sigmoid/tanh."""

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from gen_dot_test import COMMON  # noqa: E402

HELPER = r'''
.bank 6
lookup_sig:
  ldi a, 1
  st a, sigflag
  ldi a, 4
  st a, lutbank
  jmp lookup_common
  nop
  nop
  nop
  nop
  nop
  nop
lookup_tanh:
  clr a
  st a, sigflag
  ldi a, 5
  st a, lutbank
  jmp lookup_common
lookup_common:
  st d, pre_high_s
  test d
  js nh_neg
  test d
  jnz nh_pos_clamp
  ldi a, 65
  cmp c, a
  jc nh_lookup
nh_pos_clamp:
  ldi c, 64
  jmp nh_lookup
nh_neg:
  ldi a, 0xFF
  cmp d, a
  jnz nh_neg_clamp
  ldi a, 0xC0
  cmp c, a
  jc nh_neg_clamp
  neg c
  jmp nh_lookup
nh_neg_clamp:
  ldi c, 64
nh_lookup:
  mov b, c
  ldi a, 0x80
  add b, a
  ld a, lutbank
  ldi c, 6
  ldi d, nh_read_ret
  jmp read_byte_bank
nh_read_ret:
  ld b, pre_high_s
  test b
  jns nh_pos_result
  ld b, sigflag
  test b
  jz nh_tanh
  ldi b, 4
  sub b, a
  jmp nh_final
nh_tanh:
  neg a
  mov b, a
  jmp nh_final
nh_pos_result:
  mov b, a
nh_final:
  ldi a, 1
  ldi c, 1
  ldi d, bank1_ret
  jmp read_byte_bank

pre_high_s db 0
lutbank db 0
sigflag db 0
'''.strip()

MAIN = r'''
.bank 1
main:
  ldi a, 4
  st a, 0x3E
  ldi a, 6
  ldi b, {target}
  ldi c, {pre_low}
  ldi d, {pre_high}
  jmp call_bank
bank1_ret:
  st b, 0x3A
  ldi a, 0
  st a, 0x3B
  hlt
'''.strip()


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else "sig_10"
    z = np.load(os.path.join(ROOT, "models", "gru_v2_q4pow2.npz"))
    manifest = json.load(open(os.path.join(ROOT, "models", "gru_v2_q4pow2.json"), encoding="utf-8"))
    sig_pos = z["sig_lut"][64:]
    tanh_pos = z["tanh_lut"][64:]
    kind, pre_s = case.split("_", 1)
    pre = int(pre_s)
    target = "lookup_sig" if kind == "sig" else "lookup_tanh"
    low = pre & 0xFF
    high = (pre >> 8) & 0xFF
    full = z["sig_lut"] if kind == "sig" else z["tanh_lut"]
    expected = int(full[max(-64, min(64, pre)) + 64])

    bank2 = [0] * 96
    bank4 = list(sig_pos) + [0] * (128 - len(sig_pos))
    bank5 = list(tanh_pos) + [0] * (128 - len(tanh_pos))
    lines = [
        f"; LUT helper test {case}",
        COMMON,
        MAIN.format(target=target, pre_low=low, pre_high=high),
        ".bank 2",
        "  pad db " + ",".join(["0"] * 32),
        "  pad2 db " + ",".join(["0"] * 32),
        "  pad3 db " + ",".join(["0"] * 32),
        "  wmag_s db 0",
        "  sgn_s db 0",
        "  acc_lo_s db 0",
        "  acc_hi_s db 0",
        "  abase_s db 0",
        "  retaddr_s db 0",
        ".bank 4",
        "  sig db " + ",".join(str(v) for v in bank4),
        ".bank 5",
        "  tanh db " + ",".join(str(v) for v in bank5),
        HELPER,
        "",
    ]
    source = "\n".join(lines)
    path = os.path.join(HERE, "lut_helper_test.asm")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    expected_file = os.path.join(HERE, "lut_helper_expected.json")
    with open(expected_file, "w", encoding="utf-8") as f:
        json.dump({"case": case, "pre": pre, "expected": expected}, f, ensure_ascii=False, indent=2)
    print(json.dumps({"case": case, "pre": pre, "expected": expected}, ensure_ascii=False))


if __name__ == "__main__":
    main()
