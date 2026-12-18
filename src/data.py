"""Загрузка подготовленных потоков токенов и окон для language modeling."""

import os

import torch
from torch.utils.data import Dataset

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PROCESSED = os.path.join(ROOT, "data", "processed")


def load_stream(name):
    return torch.load(os.path.join(PROCESSED, f"{name}_ids.pt"), weights_only=True)


class WindowDataset(Dataset):
    """Окна длины context+1: input = tokens[:-1], target = tokens[1:]."""

    def __init__(self, stream, context, stride=None):
        if stride is None:
            stride = context
        self.stream = stream
        self.context = context
        last_start = len(stream) - context - 1
        if last_start < 0:
            raise ValueError("поток короче контекста")
        self.starts = list(range(0, last_start + 1, stride))

    def __len__(self):
        return len(self.starts)

    def __getitem__(self, index):
        start = self.starts[index]
        chunk = self.stream[start:start + self.context + 1]
        return chunk[:-1], chunk[1:]
