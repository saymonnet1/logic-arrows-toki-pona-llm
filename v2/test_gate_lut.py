#!/usr/bin/env python3
"""Запустить тест сдвига и LUT на эмуляторе v2."""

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
    subprocess.run([project_py, os.path.join(HERE, "gen_gate_lut_test.py")], check=True)
    expected = json.load(open(os.path.join(HERE, "gate_lut_expected.json"), encoding="utf-8"))
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "gate_lut_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции gate_lut_test.asm")
    emu.pause = False
    emu.speed = 1
    steps = 0
    while not emu.stop and steps < 30000:
        emu.update([], 1)
        steps += 1
    pre = emu.indicator_b1 + emu.indicator_b2 * 256
    if pre >= 32768:
        pre -= 65536
    console = headless_test.console_text(emu)
    assert pre == expected["pre"], (pre, expected["pre"], steps)
    assert expected["char"] in console, (console, expected["char"], steps)
    print(f"v2 gate+LUT test: OK (pre={pre}, char={expected['char']!r}, steps={steps})")


if __name__ == "__main__":
    main()
