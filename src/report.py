#!/usr/bin/env python3
"""Собрать results/comparison.md из metrics.json и истории обучения."""

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODELS = ["transformer", "gru"]
NAMES = {"transformer": "Transformer", "gru": "GRU"}


def load(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def fmt_int(value):
    return f"{int(value):,}".replace(",", " ")


def fmt_float(value, digits=2):
    return f"{value:.{digits}f}"


def fmt_bytes(value):
    return f"{fmt_int(value)} Б"


def main():
    metrics = load(os.path.join(ROOT, "results", "metrics.json"))
    stats = load(os.path.join(ROOT, "data", "stats.json"))
    if metrics is None:
        raise SystemExit("сначала запустите src/evaluate.py")

    lines = []
    lines.append("# Сравнение tiny Transformer и GRU")
    lines.append("")
    lines.append("Оценка на валидационной выборке; perplexity = exp(средний cross-entropy).")
    lines.append("")
    lines.append("## Данные и токенизатор")
    lines.append("")
    lines.append(f"- предложений: train {fmt_int(stats['train_sentences'])}, "
                 f"val {fmt_int(stats['val_sentences'])};")
    lines.append(f"- токенов: train {fmt_int(stats['train_tokens'])}, "
                 f"val {fmt_int(stats['val_tokens'])};")
    lines.append(f"- словарь: {stats['vocab_size']} токенов;")
    lines.append(f"- `<unk>`: train {stats['train_unknown_rate']:.2%}, "
                 f"val {stats['val_unknown_rate']:.2%}.")
    lines.append("")

    lines.append("## Конфигурации и обучение")
    lines.append("")
    lines.append("| | Transformer | GRU |")
    lines.append("|---|---:|---:|")
    t_meta = load(os.path.join(ROOT, "results", "transformer_train.json"), {})
    g_meta = load(os.path.join(ROOT, "results", "gru_train.json"), {})
    metas = {"transformer": t_meta, "gru": g_meta}
    lines.append(f"| Параметры | {fmt_int(metrics['models']['transformer']['params'])} | "
                 f"{fmt_int(metrics['models']['gru']['params'])} |")
    lines.append(f"| Лучшая эпоха | {t_meta.get('best_epoch', '?')} | "
                 f"{g_meta.get('best_epoch', '?')} |")
    lines.append(f"| Время обучения, с | {fmt_float(t_meta.get('total_seconds', 0), 1)} | "
                 f"{fmt_float(g_meta.get('total_seconds', 0), 1)} |")
    lines.append("")

    lines.append("## Вес при квантизации")
    lines.append("")
    lines.append("| Модель | 8 бит | 4 бита | 2 бита | 1 бит |")
    lines.append("|---|---:|---:|---:|---:|")
    for model in MODELS:
        wm = metrics["models"][model]["weight_memory"]
        lines.append(
            f"| {NAMES[model]} | {fmt_bytes(wm['8']['total_bytes'])} | "
            f"{fmt_bytes(wm['4']['total_bytes'])} | "
            f"{fmt_bytes(wm['2']['total_bytes'])} | "
            f"{fmt_bytes(wm['1']['total_bytes'])} |"
        )
    lines.append("")
    lines.append("Вес включает упакованные веса, fp16-масштабы по строкам и "
                 "оставшиеся 1D-параметры.")
    lines.append("")

    lines.append("## Perplexity при квантизации весов")
    lines.append("")
    lines.append("| Модель | float | 8 бит | 4 бита | 2 бита | 1 бит |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for model in MODELS:
        info = metrics["models"][model]
        q = info["quantized"]
        lines.append(
            f"| {NAMES[model]} | {fmt_float(info['float_ppl'])} | "
            f"{fmt_float(q['8']['ppl'])} | {fmt_float(q['4']['ppl'])} | "
            f"{fmt_float(q['2']['ppl'])} | {fmt_float(q['1']['ppl'])} |"
        )
    lines.append("")
    lines.append("Квантизация post-training, по строкам; для 1 бита используется "
                 "знак веса. Это не QAT.")
    lines.append("")

    lines.append("## Память активаций и вычисления")
    lines.append("")
    lines.append("| | Transformer | GRU |")
    lines.append("|---|---:|---:|")
    lines.append(f"| KV-кэш, int8 | {fmt_bytes(metrics['models']['transformer']['activation_memory']['kv_cache_bytes'])} | "
                 f"{fmt_bytes(metrics['models']['gru']['activation_memory']['kv_cache_bytes'])} |")
    lines.append(f"| Рабочие буферы, оценка | {fmt_bytes(metrics['models']['transformer']['activation_memory']['working_bytes'])} | "
                 f"{fmt_bytes(metrics['models']['gru']['activation_memory']['working_bytes'])} |")
    lines.append(f"| MAC на токен | {fmt_int(metrics['models']['transformer']['macs']['total'])} | "
                 f"{fmt_int(metrics['models']['gru']['macs']['total'])} |")
    lines.append("")
    lines.append("Оценка активаций очень грубая и не включает код инференса, "
                 "таблицы экспонент/корней и банковую логику.")
    lines.append("")

    lines.append("## Примеры генерации")
    lines.append("")
    for model in MODELS:
        lines.append(f"### {NAMES[model]}")
        lines.append("")
        for sample in metrics["models"][model]["samples"]:
            prefix = f"**{sample['prompt']}** → " if sample["prompt"] else ""
            lines.append(f"- {prefix}{sample['text']}")
        lines.append(f"- **4-битные веса:** {metrics['models'][model]['sample_4bit']}")
        lines.append("")

    path = os.path.join(ROOT, "results", "comparison.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"written {path}")


if __name__ == "__main__":
    main()
