"""Validate GPT selections and preserve event identities."""

import re, json
from pathlib import Path
from datetime import datetime, timedelta
from urllib.parse import urlsplit
from hashlib import sha256


def curated(now, old):
    previous = {e["id"]: e for e in old}
    seen = set()
    manual = json.loads(Path("curated.json").read_text())
    for x in manual:
        uid = "v" + sha256(x["key"].encode()).hexdigest()[:16]
        if uid in seen:
            raise ValueError("Repeated key")
        seen.add(uid)
        start = datetime.fromisoformat(x["start"])
        if not start.tzinfo:
            raise ValueError("Missing timezone")
        if start + timedelta(hours=6) < now:
            continue
        e = {
            k: x[k]
            for k in ("title", "venue", "address", "start", "url", "genre", "center")
        }
        if not all(
            isinstance(e[k], str) and e[k].strip()
            for k in ("title", "venue", "address", "genre")
        ):
            raise ValueError("Missing event data")
        if not re.fullmatch(r"https://[a-zA-Z0-9.-]+/\S*", e["url"]):
            raise ValueError("Invalid source")
        acts = x.get("artists") or ([x["mainAct"]] if x.get("mainAct") else [])
        links = x.get("listen", {})
        for artist in acts:
            if artist in x.get("verifiedLinks", {}):
                links[artist] = x["verifiedLinks"][artist]
        for a, u in links.items():
            if a not in acts or not re.fullmatch(
                r"https://(?:open\.spotify\.com/(?:artist|track)/|(?:www\.)?soundcloud\.com/|music\.apple\.com/|www\.youtube\.com/watch\?v=|youtu\.be/)[^\s]+",
                u,
            ):
                raise ValueError("Invalid listening link")
        e.update(
            id=uid,
            source="GPT",
            exception=bool(x.get("exception")),
            ticket=(
                x.get("ticket") if str(x.get("ticket")).startswith("https://") else None
            ),
            artists=acts,
            listen=links,
            info=x.get("info", ""),
            tags=x.get("tags", ""),
            dateOnly=bool(x.get("dateOnly")),
            cancelled=bool(x.get("cancelled")),
            price=x.get("price"),
        )
        before = previous.get(uid)
        if before:
            if any(
                e.get(k) != before.get(k)
                for k in (
                    "title",
                    "start",
                    "venue",
                    "price",
                    "cancelled",
                    "artists",
                    "genre",
                    "address",
                    "dateOnly",
                )
            ):
                e["changed"] = now.isoformat()
            elif before.get("changed"):
                e["changed"] = before["changed"]
        yield e


def merge(rows, extra):
    def key(e):
        return (
            re.sub(r"\W", "", e["title"].casefold()),
            re.sub(r"\W", "", e["venue"].casefold()),
            e["start"],
        )

    merged = {key(e): e for e in rows}
    for e in extra:
        other = merged.get(key(e))
        if other and not e["artists"]:
            e["artists"] = other.get("artists", [])
            e["listen"] = other.get("listen", {})
        merged[key(e)] = e
    return sorted(merged.values(), key=lambda e: e["start"])
