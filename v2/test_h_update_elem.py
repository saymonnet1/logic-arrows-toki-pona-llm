#!/usr/bin/env python3
"""Запустить набор тестов helper обновления h с чтением из scratch."""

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

CASES = [(1, 2, -3), (0, -3, 2), (4, 3, -4), (2, 1, 4), (3, -2, -1)]


def main():
    project_py = os.path.join(os.path.dirname(HERE), ".venv", "bin", "python")
    for z, n, h in CASES:
        subprocess.run([project_py, os.path.join(HERE, "gen_h_update_elem_test.py"), str(z), str(n), str(h)], check=True,
                       stdout=subprocess.DEVNULL)
        expected = json.load(open(os.path.join(HERE, "h_update_elem_expected.json"), encoding="utf-8"))
        emu = headless_test.HarnessEmulator(version=1)
        emu.filename = os.path.join(HERE, "h_update_elem_test.asm")
        emu.load()
        if emu.compilation_error:
            raise SystemExit("ошибка компиляции h_update_elem_test.asm")
        emu.pause = False
        emu.speed = 1
        steps = 0
        while not emu.stop and steps < 20000:
            emu.update([], 1)
            steps += 1
        low = emu.indicator_b1
        assert low == expected["signmag"], ((z, n, h), low, expected, steps)
        print(f"v2 h-update-elem [{z},{n},{h}]: OK (hnew={expected['hnew']}, sm={low}, steps={steps})")


if __name__ == "__main__":
    main()
