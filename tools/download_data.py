#!/usr/bin/env python3
"""Скачать train/validation parquet датасета tokipona-monolingual."""

import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
BASE = "https://huggingface.co/datasets/NetherQuartz/tokipona-monolingual/resolve/main/data/"

FILES = {
    "train.parquet": BASE + "train-00000-of-00001.parquet?download=true",
    "validation.parquet": BASE + "validation-00000-of-00001.parquet?download=true",
}


def main():
    os.makedirs(DATA, exist_ok=True)
    for name, url in FILES.items():
        path = os.path.join(DATA, name)
        if os.path.exists(path) and os.path.getsize(path) > 0:
            print(f"уже есть: {path}")
            continue
        print(f"скачиваю {url}")
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=120) as src, open(path, "wb") as dst:
            while True:
                chunk = src.read(1 << 16)
                if not chunk:
                    break
                dst.write(chunk)
        print(f"готово: {path} ({os.path.getsize(path)} байт)")


if __name__ == "__main__":
    main()
