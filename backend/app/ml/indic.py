"""Optional offline IndicBERTv2 classification. No model downloads at request time."""

import logging
import re
from functools import lru_cache
from pathlib import Path

LABELS = ("road_damage", "garbage", "waterlogging", "open_drain", "other")
PARAMS = Path(__file__).with_name("indic.npz")


def normalize(text):
    text = re.sub(r"https?://\S+|\S+@\S+|\d+", " ", text.lower())
    return " ".join(text.split())


def encoder(directory):
    import torch
    from tokenizers import Tokenizer
    from transformers import BertConfig, BertModel

    tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=32)
    tokenizer.enable_padding(pad_id=3)
    model = BertModel(
        BertConfig.from_json_file(str(directory / "config.json")), add_pooling_layer=False
    )
    state = torch.load(directory / "pytorch_model.bin", map_location="cpu", weights_only=True)
    model.load_state_dict(
        {
            k[5:]: v
            for k, v in state.items()
            if k.startswith("bert.")
            and not k.endswith("position_ids")
            and not k.startswith("bert.pooler.")
        }
    )
    model.eval().requires_grad_(False)
    # Cache normalized features before the final learned scale and bias during tuning.
    norm = model.encoder.layer[-1].output.LayerNorm
    initial = norm.weight.clone(), norm.bias.clone()
    norm.weight.fill_(1)
    norm.bias.zero_()

    @torch.no_grad()
    def embed(texts):
        batch = tokenizer.encode_batch(texts)
        ids = torch.tensor([e.ids for e in batch])
        mask = torch.tensor([e.attention_mask for e in batch])
        features = model(ids, attention_mask=mask).last_hidden_state
        return (features * mask.unsqueeze(-1)).sum(1) / mask.sum(1, keepdim=True)

    return embed, initial


@lru_cache(maxsize=1)
def load(directory):
    import numpy as np

    try:
        embed, _ = encoder(Path(directory))
        with np.load(PARAMS, allow_pickle=False) as p:
            return embed, p["scale"], p["shift"], p["weight"], p["bias"], p["threshold"]
    except Exception:
        logging.getLogger(__name__).warning("IndicBERT unavailable. Using basic suggestions.")
        return None


def predict(text, directory):
    import numpy as np

    if not directory:
        return set()
    parts = [
        clause
        for s in re.split(r"[.!?;।\n]|\b(?:and|also|plus|और)\b", text, flags=re.I)
        if len(clause := normalize(s)) >= 12 and len(clause.split()) >= 2
    ][:8]
    if not parts or not (bundle := load(directory)):
        return set()
    embed, scale, shift, weight, bias, thresholds = bundle
    try:
        logits = (embed(parts).numpy() * scale + shift) @ weight.T + bias
    except (RuntimeError, ValueError, TypeError):
        logging.getLogger(__name__).warning("IndicBERT inference failed. Using basic suggestions.")
        return set()
    p = np.exp(logits - logits.max(axis=1, keepdims=True))
    p /= p.sum(axis=1, keepdims=True)
    return {LABELS[i] for row in p if (i := row.argmax()) < 4 and row[i] >= thresholds[i]}
