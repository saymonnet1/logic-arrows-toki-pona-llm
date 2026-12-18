#!/usr/bin/env python3
"""Запустить real-model dot-тесты на эмуляторе v2."""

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


def run_case(base, expected, path):
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = path
    emu.load()
    if emu.compilation_error:
        raise SystemExit(f"ошибка компиляции {path}")
    emu.pause = False
    emu.speed = 1
    steps = 0
    while not emu.stop and steps < 30000:
        emu.update([], 1)
        steps += 1
    result = emu.indicator_b1 + emu.indicator_b2 * 256
    if result >= 32768:
        result -= 65536
    assert result == expected, (base, result, expected, steps)
    assert "." in headless_test.console_text(emu)
    print(f"v2 real-model dot [{base}]: OK (result={result}, steps={steps})")


def main():
    project_py = os.path.join(os.path.dirname(HERE), ".venv", "bin", "python")
    subprocess.run([project_py, os.path.join(HERE, "gen_model_dot_test.py")], check=True)
    with open(os.path.join(HERE, "model_dot_expected.json"), encoding="utf-8") as f:
        cases = json.load(f)
    for base, info in cases.items():
        run_case(base, info["expected"], os.path.join(HERE, info["asm"]))


if __name__ == "__main__":
    main()
