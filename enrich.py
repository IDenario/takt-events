"""Extractive suggestions only. All inference runs on the ephemeral CPU runner."""

import httpx, numpy as np, onnxruntime as ort, re
from tokenizers import Tokenizer


from functools import lru_cache


@lru_cache(maxsize=1)
def encoder():
    base = "https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/2c4055b12046f11709e9df2c122e59ffbdc2f900/"

    def get(name):
        r = httpx.get(base + name, follow_redirects=True, timeout=60)
        r.raise_for_status()
        return r.content

    tok = Tokenizer.from_str(get("tokenizer.json").decode())
    tok.enable_truncation(max_length=96)
    tok.enable_padding()
    model = ort.InferenceSession(
        get("onnx/model_quantized.onnx"), providers=["CPUExecutionProvider"]
    )

    def embed(lines):
        enc = tok.encode_batch(lines)
        ids = np.array([x.ids for x in enc], dtype=np.int64)
        mask = np.array([x.attention_mask for x in enc], dtype=np.int64)
        args = dict(
            input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids)
        )
        v = model.run(None, {i.name: args[i.name] for i in model.get_inputs()})[0]
        v = (v * mask[:, :, None]).sum(axis=1)
        return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-8)

    return embed


def curate(rows):
    from genres import category

    pending = [
        e
        for e in rows
        if category(e) in ("Musik", "Konzert", "Club & Party") and e.get("info")
    ]
    if not pending:
        return
    labels = [
        "Electronic",
        "EDM",
        "Jazz",
        "Punk",
        "Rock",
        "Hip-Hop",
        "Indie",
        "Pop",
        "Soul",
        "Metal",
        "Reggae",
        "Klassik",
    ]
    embed = encoder()
    vectors = embed(
        [
            ("House Techno Trance Electronic" if g == "Electronic" else g) + " Musik"
            for g in labels
        ]
    )
    for i in range(0, len(pending), 16):
        batch = pending[i : i + 16]
        scores = (
            embed(
                [
                    e["title"] + " " + e.get("tags", "") + " " + e["info"][:240]
                    for e in batch
                ]
            )
            @ vectors.T
        )
        for e, row in zip(batch, scores):
            if row.max() > 0.53 and row.max() - np.sort(row)[-2] > 0.06:
                e["ai"] = {"genre": labels[int(row.argmax())]}
