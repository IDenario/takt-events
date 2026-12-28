"""Extractive suggestions only. All inference runs on the ephemeral CPU runner."""

import httpx, numpy as np, onnxruntime as ort, re
from tokenizers import Tokenizer


def enrich(batch):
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

    channels = [e for e, _ in batch if e.get("channel")]
    if channels:
        target = embed(
            ["Clubnacht DJ elektronische Musik Techno Konzert Live Band Festival Party"]
        )[0]
        for j in range(0, len(channels), 24):
            group = channels[j : j + 24]
            ranks = (
                embed([e["venue"] + " " + e["tags"] + " " + e["title"] for e in group])
                @ target
            )
            for event, score in zip(group, ranks):
                event["ai"] = {"rank": round(float(score), 3)}
    batch = [pair for pair in batch if not pair[0].get("channel")]
    labels = [
        "Jazz",
        "Punk",
        "Rock",
        "Hip-Hop",
        "Indie",
        "Elektronik",
        "Pop",
        "Soul",
        "Literatur",
        "Weitere",
    ]
    vectors = embed(
        [x + " Musik Konzert" for x in labels]
        + [
            "auftretende Künstler Band Musiker DJ",
            "Beschreibung der Veranstaltung Programm",
        ]
    )
    for e, raw in batch:
        parts = [
            x.strip()
            for x in re.split(r" · |\*live\*|[;!]", e["info"])
            if 3 < len(x.strip()) < 120
            and not re.search(r"€|doors|show|links|tickets|abendkasse", x, re.I)
        ]
        scores = (
            embed([e["tags"] + " " + e["title"] + " " + raw[:220]] + parts) @ vectors.T
        )
        ai = {}
        rank = scores[0, : len(labels)]
        if (
            e["genre"] == "Weitere"
            and rank.max() > 0.48
            and np.sort(rank)[-2] < rank.max() - 0.05
        ):
            ai["genre"] = labels[int(rank.argmax())]
        for col, key in [(-2, "lineup"), (-1, "description")]:
            if parts and scores[1:, col].max() > 0.42:
                ai[key] = parts[int(scores[1:, col].argmax())]
        e["ai"] = ai
    print("Embedded", len(batch))
