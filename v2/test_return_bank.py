#!/usr/bin/env python3
"""Запустить тест return_bank."""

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
    subprocess.run([project_py, os.path.join(HERE, "gen_return_bank_test.py")], check=True,
                   stdout=subprocess.DEVNULL)
    expected = json.load(open(os.path.join(HERE, "return_bank_expected.json"), encoding="utf-8"))["value"]
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "return_bank_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции return_bank_test.asm")
    emu.pause = False
    emu.speed = 1
    steps = 0
    while not emu.stop and steps < 20000:
        emu.update([], 1)
        steps += 1
    result = emu.indicator_b1 + emu.indicator_b2 * 256
    assert result == expected, (result, expected, steps)
    print(f"v2 return_bank test: OK (value=0x{result:04X}, steps={steps})")


if __name__ == "__main__":
    main()
