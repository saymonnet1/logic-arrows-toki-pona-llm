#!/usr/bin/env python3
"""Запустить тест управления в банке 7 с вызовами copy_byte и dot."""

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
    subprocess.run([project_py, os.path.join(HERE, "gen_bank7_control_test.py")], check=True,
                   stdout=subprocess.DEVNULL)
    expected = json.load(open(os.path.join(HERE, "bank7_control_expected.json"), encoding="utf-8"))["expected"]
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "bank7_control_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции bank7_control_test.asm")
    emu.pause = False
    emu.speed = 1
    steps = 0
    while not emu.stop and steps < 40000:
        emu.update([], 1)
        steps += 1
    result = emu.indicator_b1 + emu.indicator_b2 * 256
    if result >= 32768:
        result -= 65536
    assert result == expected, (result, expected, steps)
    print(f"v2 bank7 control test: OK (result={result}, steps={steps})")


if __name__ == "__main__":
    main()
