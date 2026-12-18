#!/usr/bin/env python3
"""Проверить полный первый GRU-шаг (h=0) на v2."""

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
    subprocess.run([project_py, os.path.join(HERE, "gen_first_step_test.py")], check=True,
                   stdout=subprocess.DEVNULL)
    expected = json.load(open(os.path.join(HERE, "first_step_expected.json"), encoding="utf-8"))["h_sm"]
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "first_step_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции first_step_test.asm")
    emu.pause = False
    emu.speed = 1
    steps = 0
    while not emu.stop and steps < 200000:
        emu.update([], 1)
        steps += 1
    start = 128 + 0xD0
    actual = [emu.memory[start + i] for i in range(16)]
    assert actual == expected, (actual, expected, steps)
    print(f"v2 first-step test: OK (h_sm={actual}, steps={steps})")


if __name__ == "__main__":
    main()
