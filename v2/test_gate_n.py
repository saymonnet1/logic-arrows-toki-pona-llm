#!/usr/bin/env python3
"""Проверить n-вентиль с r * b_n на v2."""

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
    subprocess.run([project_py, os.path.join(HERE, "gen_gate_n_test.py")], check=True,
                   stdout=subprocess.DEVNULL)
    expected = json.load(open(os.path.join(HERE, "gate_n_expected.json"), encoding="utf-8"))
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "gate_n_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции gate_n_test.asm")
    emu.pause = False
    emu.speed = 1
    steps = 0
    while not emu.stop and steps < 100000:
        emu.update([], 1)
        steps += 1
    low = emu.indicator_b1
    result = low if low < 128 else low - 256
    assert result == expected["n"], (result, expected, steps)
    print(f"v2 n-gate test: OK (n={result}, r={expected['r']}, a={expected['a']}, b={expected['b']}, steps={steps})")


if __name__ == "__main__":
    main()
