#!/usr/bin/env python3
"""Проверить v2 dot-product микроядро для x- и h-активаций."""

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


def run_base(base):
    subprocess.run([sys.executable, os.path.join(HERE, "gen_dot_test.py"), base], check=True)
    with open(os.path.join(HERE, "dot_test_expected.json"), encoding="utf-8") as f:
        expected = json.load(f)["expected"]
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "dot_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции dot_test.asm")
    emu.pause = False
    emu.speed = 1
    steps = 0
    while not emu.stop and steps < 20000:
        emu.update([], 1)
        steps += 1
    result = emu.indicator_b1 + emu.indicator_b2 * 256
    if result >= 32768:
        result -= 65536
    assert result == expected, (base, result, expected, steps)
    assert "." in headless_test.console_text(emu)
    print(f"v2 dot test [{base}]: OK (result={result}, steps={steps})")


def main():
    for base in ("x", "h"):
        run_base(base)


if __name__ == "__main__":
    main()
