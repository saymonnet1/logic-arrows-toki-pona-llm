# Данные

Для обучения используется датасет
[`NetherQuartz/tokipona-monolingual`](https://huggingface.co/datasets/NetherQuartz/tokipona-monolingual)
на HuggingFace: 15 868 обучающих и 783 валидационных текста на toki pona.
По описанию автора датасета, это тексты из toki pona Wikipedia, `lipu kule`
и `poki lapo`, по 2–3 предложения.

Сырые parquet-файлы не коммитятся; их можно скачать так:

```bash
python3 tools/download_data.py
```

Перед повторным использованием данных проверьте условия исходных источников
и лицензию датасета на HuggingFace.
