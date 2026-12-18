#!/usr/bin/env python3
"""Проверить банковский clamp/sign/LUT helper на наборе случаев."""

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

CASES = ["sig_10", "sig_-10", "sig_100", "sig_-100", "sig_0",
         "tanh_4", "tanh_-4", "tanh_12", "tanh_-12", "tanh_0", "tanh_100", "tanh_-100"]


def main():
    project_py = os.path.join(os.path.dirname(HERE), ".venv", "bin", "python")
    for case in CASES:
        subprocess.run([project_py, os.path.join(HERE, "gen_lut_helper_test.py"), case], check=True,
                       stdout=subprocess.DEVNULL)
        expected = json.load(open(os.path.join(HERE, "lut_helper_expected.json"), encoding="utf-8"))["expected"]
        emu = headless_test.HarnessEmulator(version=1)
        emu.filename = os.path.join(HERE, "lut_helper_test.asm")
        emu.load()
        if emu.compilation_error:
            raise SystemExit("ошибка компиляции lut_helper_test.asm")
        emu.pause = False
        emu.speed = 1
        steps = 0
        while not emu.stop and steps < 40000:
            emu.update([], 1)
            steps += 1
        low = emu.indicator_b1
        result = low if low < 128 else low - 256
        assert result == expected, (case, result, expected, steps)
        print(f"v2 LUT helper [{case}]: OK (result={result}, steps={steps})")


if __name__ == "__main__":
    main()
