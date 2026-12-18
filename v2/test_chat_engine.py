#!/usr/bin/env python3
"""Проверить чат-движок v2 на последовательности реплик."""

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
    subprocess.run([project_py, os.path.join(HERE, "gen_chat_engine_test.py"), "24"], check=True,
                   stdout=subprocess.DEVNULL)
    data = json.load(open(os.path.join(HERE, "chat_engine_expected.json"), encoding="utf-8"))
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = os.path.join(HERE, "chat_engine_test.asm")
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции chat_engine_test.asm")
    emu.pause = False
    emu.speed = 50000
    for i, case in enumerate(data["cases"], 1):
        emu.key_queue.extend(case["raw"])
        emu.waiting_for_key = False
        chunks = 0
        while chunks < 2000:
            emu.update([], 1)
            chunks += 1
            if emu.waiting_for_key:
                break
        else:
            raise SystemExit(f"turn {i}: движок не вернулся к ожиданию ввода")
        text = headless_test.console_text(emu)
        assert text == case["console_text"], (i, case["prompt"], text, case["console_text"], chunks)
        print(f"turn {i} {case['prompt']!r}: OK ({chunks} чанков)")
    print("v2 chat-engine test: OK")


if __name__ == "__main__":
    main()
