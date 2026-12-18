#!/usr/bin/env python3
"""Проверить многошаговый token engine на v2."""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("CHUBRIK_EMU_BASE") or "/workspace/emulator"
sys.path.insert(0, BASE)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import headless_test  # noqa: E402


def main():
    project_py = os.path.join(os.path.dirname(HERE), ".venv", "bin", "python")
    subprocess.run([project_py, os.path.join(HERE, "gen_token_engine_test.py")], check=True,
                   stdout=subprocess.DEVNULL)
    data = json.load(open(os.path.join(HERE, "token_engine_expected.json"), encoding="utf-8"))
    expected = data["expected"]
    max_new = data["max_new"]
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "token_engine_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции token_engine_test.asm")
    emu.pause = False
    emu.speed = 50000
    chunks = 0
    while chunks < 300:
        emu.update([], 1)
        chunks += 1
        if emu.indicator_b1 == 0xAA and emu.indicator_b2 == 0x55:
            break
    else:
        raise SystemExit(f"token engine не дошёл до маркера за {chunks} чанков")
    start = 2 * 128 + (0xF6 - 0x80)
    actual = [emu.memory[start + i] for i in range(max_new)]
    n = len(expected)
    assert actual[:n] == expected, (actual[:n], expected, chunks)
    if n < max_new:
        assert actual[n] == 2, (actual, expected, chunks)
    text = headless_test.console_text(emu).strip()
    assert text == data["text"], (text, data["text"], chunks)
    assert emu.console_w == 40 and emu.console_h == 8, (emu.console_w, emu.console_h)
    print(f"v2 token-engine test: OK (tokens={actual[:n]}, text={text!r}, chunks={chunks})")


if __name__ == "__main__":
    main()
