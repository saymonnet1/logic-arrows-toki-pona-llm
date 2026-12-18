#!/usr/bin/env python3
"""Прогнать несколько промптов через v2-движок на эмуляторе."""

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


def run_case(asm, prompt_ids):
    emu = headless_test.HarnessEmulator(version=1)
    emu.filename = asm
    emu.load()
    if emu.compilation_error:
        raise SystemExit("ошибка компиляции prompt_engine_test.asm")
    emu.key_queue.extend(list(prompt_ids) + [0xFF])
    emu.pause = False
    emu.speed = 50000
    chunks = 0
    while chunks < 2000:
        emu.update([], 1)
        chunks += 1
        if emu.indicator_b1 == 0xAA and emu.indicator_b2 == 0x55:
            break
    else:
        raise SystemExit("prompt engine не дошёл до маркера")
    return headless_test.console_text(emu).strip(), chunks


def main():
    project_py = os.path.join(os.path.dirname(HERE), ".venv", "bin", "python")
    subprocess.run([project_py, os.path.join(HERE, "gen_prompt_engine_test.py"), "24"], check=True,
                   stdout=subprocess.DEVNULL)
    data = json.load(open(os.path.join(HERE, "prompt_engine_expected.json"), encoding="utf-8"))
    asm = os.path.join(HERE, "prompt_engine_test.asm")
    results = []
    for case in data["cases"]:
        text, chunks = run_case(asm, case["prompt_ids"])
        assert text == case["expected_text"], (case["prompt"], text, case["expected_text"], chunks)
        results.append({"prompt": case["prompt"], "text": text, "chunks": chunks})
        print(f"prompt={case['prompt']!r} -> {text!r} ({chunks} чанков)")
    # Повторный прогон одного промпта: проверяем детерминированность greedy-режима.
    repeat = next(c for c in data["cases"] if c["prompt"] == "toki pona li")
    text2, chunks2 = run_case(asm, repeat["prompt_ids"])
    assert text2 == repeat["expected_text"], ("repeat", text2, repeat["expected_text"], chunks2)
    print(f"repeat 'toki pona li' -> {text2!r} (совпало)")
    with open(os.path.join(HERE, "prompt_engine_results.json"), "w", encoding="utf-8") as f:
        json.dump({"cases": results, "repeat_ok": True}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
