"""Простой word-level токенизатор для toki pona."""

import json
import re
import unicodedata
from collections import Counter

PAD, BOS, EOS, UNK, NUM = 0, 1, 2, 3, 4
SPECIALS = ["<pad>", "<bos>", "<eos>", "<unk>", "<num>"]
SENTENCE_END = {".", "!", "?"}
PUNCTUATION = {".", "!", "?", ",", ";", ":"}
TOKEN_RE = re.compile(r"[a-z]+|\d+|[.!?,;:]")


def normalize_text(text):
    """Нижний регистр, ASCII-нормализация и разбиение на слова/пунктуацию."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii").lower()
    tokens = TOKEN_RE.findall(text)
    # Числа заменяем одним служебным токеном: так модель учится на позиции
    # числа, а не на конкретных годах и количествах.
    return ["<num>" if token.isdigit() else token for token in tokens]


def split_sentences(tokens):
    sentences = []
    current = []
    for token in tokens:
        current.append(token)
        if token in SENTENCE_END:
            if any(t not in PUNCTUATION for t in current):
                sentences.append(current)
            current = []
    if current and any(t not in PUNCTUATION for t in current):
        sentences.append(current)
    return sentences


class Tokenizer:
    def __init__(self, itos):
        self.itos = list(itos)
        self.stoi = {token: i for i, token in enumerate(self.itos)}

    def __len__(self):
        return len(self.itos)

    def encode_tokens(self, tokens):
        return [self.stoi.get(token, UNK) for token in tokens]

    def encode_sentence(self, tokens):
        return [BOS] + self.encode_tokens(tokens) + [EOS]

    def decode(self, ids, skip_special=True):
        out = []
        for idx in ids:
            token = self.itos[int(idx)]
            if skip_special and token in SPECIALS:
                if token == "<eos>":
                    break
                continue
            out.append(token)
        return out

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"itos": self.itos}, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path):
        with open(path, "r", encoding="utf-8") as f:
            return cls(json.load(f)["itos"])

    @classmethod
    def build(cls, sentences, vocab_size):
        counts = Counter()
        for sentence in sentences:
            counts.update(sentence)
        for token in SPECIALS:
            counts.pop(token, None)
        keep = vocab_size - len(SPECIALS)
        if keep <= 0:
            raise ValueError("vocab_size слишком мал")
        top = [token for token, _ in counts.most_common(keep)]
        itos = SPECIALS + top
        return cls(itos), counts
