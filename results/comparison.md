# Сравнение tiny Transformer и GRU

Оценка на валидационной выборке; perplexity = exp(средний cross-entropy).

## Данные и токенизатор

- предложений: train 60 017, val 2 904;
- токенов: train 899 740, val 43 554;
- словарь: 256 токенов;
- `<unk>`: train 3.62%, val 4.41%.

## Конфигурации и обучение

| | Transformer | GRU |
|---|---:|---:|
| Параметры | 25 408 | 26 112 |
| Лучшая эпоха | 15 | 15 |
| Время обучения, с | 1011.9 | 647.7 |

## Вес при квантизации

| Модель | 8 бит | 4 бита | 2 бита | 1 бит |
|---|---:|---:|---:|---:|
| Transformer | 27 168 Б | 14 624 Б | 8 352 Б | 5 216 Б |
| GRU | 27 200 Б | 14 144 Б | 7 616 Б | 4 352 Б |

Вес включает упакованные веса, fp16-масштабы по строкам и оставшиеся 1D-параметры.

## Perplexity при квантизации весов

| Модель | float | 8 бит | 4 бита | 2 бита | 1 бит |
|---|---:|---:|---:|---:|---:|
| Transformer | 12.61 | 12.61 | 12.94 | 163.23 | 53.05 |
| GRU | 12.79 | 12.80 | 13.35 | 94.03 | 51.50 |

Квантизация post-training, по строкам; для 1 бита используется знак веса. Это не QAT.

## Память активаций и вычисления

| | Transformer | GRU |
|---|---:|---:|
| KV-кэш, int8 | 2 048 Б | 0 Б |
| Рабочие буферы, оценка | 736 Б | 752 Б |
| MAC на токен | 26 624 | 26 112 |

Оценка активаций очень грубая и не включает код инференса, таблицы экспонент/корней и банковую логику.

## Примеры генерации

### Transformer

- jan <unk> <unk> li tawa ma ni!
- tenpo mute la, ma tomo <unk> li lon poka lawa pi ma tomo pi ma mewika pi ma epanja lon ma <unk>.
- ma tomo lili pi ma tomo ni li kama lon poka pi ma pasila.
- lipu pi jan <unk> li ken toki e ni: mi lukin e ona.
- lon lawa la ni li lon poka pi nasin sewi ala.
- **mi wile** → lukin ala pali e sona ni: mi wile e ni: jan musi nanpa tu li pilin ike anu seme?
- **toki pona li** → lon ala.
- **4-битные веса:** pilin sina li lon e ona.

### GRU

- jan <unk> <unk> li tawa ma ni!
- tenpo mute la, ma <unk> li ma tomo pi ma <unk>.
- ma ni li ma pi ma tomo <unk> lon ma tomo <unk> lon ma kanse.
- lipu sitelen li kama pali e toki ni tan toki mi.
- lon nasin ante ni li lon poka pi kiwen tawa pi nimi pi nimi pi ko leko ante pi kiwen lili pi kiwen ala.
- **mi wile** → sona e ijo pi sona pona.
- **toki pona li** → lon nimi pi sitelen sona pi kalama musi.
- **4-битные веса:** pilin ike li sitelen e ona.

