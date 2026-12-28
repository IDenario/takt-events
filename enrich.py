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


def enrich(batch):
    embed = encoder()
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
    labels = [
        "Techno",
        "EDM",
        "House",
        "Trance",
        "Drum and Bass",
        "Jazz",
        "Punk",
        "Rock",
        "Hip-Hop",
        "Indie",
        "Elektronik",
        "Pop",
        "Soul",
        "Metal",
        "Reggae",
        "Klassik",
    ]
    vectors = embed(
        [x + " Musik Konzert DJ" for x in labels]
        + ["Stil, Musik, Künstler, Programm und Besonderheiten des Events"]
    )
    for e, raw in batch:
        body = raw or e["info"]
        sentences = [
            a.strip()
            for a in re.split(r"(?<=[.!?])\s+|\n", body)
            if 38 < len(a.strip()) < 220
            and not re.search(
                r"tickets?|https|einlass|kasse|cookie|newsletter|haftung|€", a, re.I
            )
        ][:6]
        topic = " ".join([e.get("tags", ""), e["title"], body[:260]])
        embeddings = embed([topic] + sentences)
        scores = embeddings @ vectors.T
        ai = e.setdefault("ai", {})
        if sentences and body != e["info"]:
            rank = scores[1:, -1] + embeddings[1:] @ embeddings[0]
            ai["description"] = sentences[int(rank.argmax())]
        explicit = [
            g
            for g in labels
            if re.search(r"(?<!\w)" + re.escape(g) + r"(?!\w)", topic, re.I)
        ]
        if explicit:
            ai["genre"] = max(explicit, key=lambda g: scores[0, labels.index(g)])
        elif (
            e["genre"] in ("Weitere", "Konzert", "Club", "Party")
            and max(scores[0, :-1]) > 0.53
            and np.sort(scores[0, :-1])[-2] < max(scores[0, :-1]) - 0.06
        ):
            ai["genre"] = labels[int(scores[0, :-1].argmax())]
        if e.get("artists"):
            ai["lineup"] = " · ".join(e["artists"])
        elif e["source"] == "gretchen" and e["info"]:
            ai["lineup"] = e["info"]
    print("Embedded", len(batch))
