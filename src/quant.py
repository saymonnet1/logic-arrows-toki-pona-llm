"""Простая симуляция квантования весов для оценки качества и размера."""

import math

import torch


def fake_quantize_model_(model, bits):
    """Квантовать 2D-веса по строкам; 1D-параметры оставить как есть."""
    if bits not in (1, 2, 4, 8):
        raise ValueError("bits должны быть 1, 2, 4 или 8")
    with torch.no_grad():
        for parameter in model.parameters():
            if parameter.dim() != 2:
                continue
            weight = parameter.data
            if bits == 1:
                scale = weight.abs().mean(dim=1, keepdim=True).clamp(min=1e-8)
                quantized = torch.sign(weight)
            else:
                qmax = 2 ** (bits - 1) - 1
                scale = weight.abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / qmax
                quantized = torch.clamp(torch.round(weight / scale), -qmax, qmax)
            weight.copy_(quantized * scale)
    return model


def weight_memory(model, bits):
    """Оценка байт: упакованные 2D-веса + fp16-масштабы на строку + 1D fp16."""
    quantized_params = 0
    rows = 0
    other_params = 0
    for parameter in model.parameters():
        if parameter.dim() == 2:
            quantized_params += parameter.numel()
            rows += parameter.shape[0]
        else:
            other_params += parameter.numel()
    packed = (quantized_params * bits + 7) // 8
    scales = rows * 2
    other = other_params * 2
    return {
        "quantized_params": quantized_params,
        "other_params": other_params,
        "weight_bytes": packed,
        "scale_bytes": scales,
        "other_bytes": other,
        "total_bytes": packed + scales + other,
    }


def activation_memory(model, bits=8):
    """Очень грубая оценка рабочих буферов инференса (int8 активации)."""
    cfg = {k: v for k, v in model.__dict__.items()}
    # Размеры берём из известных архитектур.
    if model.__class__.__name__ == "TinyTransformerLM":
        d = model.d_model
        layers = len(model.blocks)
        context = model.max_seq_len
        n_heads = model.blocks[0].attn.n_heads if layers else 0
        d_ff = model.blocks[0].mlp[0].out_features if layers else 0
        vocab = model.vocab_size
        kv = 2 * layers * context * d
        working = 3 * d + d_ff + vocab * 2 + n_heads * context
        return {
            "kv_cache_bytes": kv,
            "working_bytes": working,
            "total_bytes": kv + working,
        }
    if model.__class__.__name__ == "TinyGRULM":
        h = model.hidden_size
        vocab = model.vocab_size
        gates = 3 * h
        working = h + gates + h + vocab * 2
        return {
            "kv_cache_bytes": 0,
            "working_bytes": working,
            "total_bytes": working,
        }
    raise TypeError(f"неизвестная модель: {model.__class__.__name__}")


def macs_per_token(model):
    """Порядок числа умножений-сложений на один сгенерированный токен."""
    if model.__class__.__name__ == "TinyTransformerLM":
        d = model.d_model
        layers = len(model.blocks)
        context = model.max_seq_len
        d_ff = model.blocks[0].mlp[0].out_features
        vocab = model.vocab_size
        per_layer = 3 * d * d + 2 * context * d + d * d + 2 * d * d_ff
        head = vocab * d
        return {
            "per_layer": per_layer,
            "layers": layers,
            "head": head,
            "total": per_layer * layers + head,
        }
    if model.__class__.__name__ == "TinyGRULM":
        h = model.hidden_size
        emb = model.emb_dim
        vocab = model.vocab_size
        gru = 3 * (emb * h + h * h)
        head = vocab * h
        return {"gru": gru, "head": head, "total": gru + head}
    raise TypeError(f"неизвестная модель: {model.__class__.__name__}")
