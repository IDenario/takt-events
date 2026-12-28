import hashlib, json, re, time, os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import httpx

TZ = ZoneInfo("Europe/Berlin")
now = datetime.now(TZ)
file = Path("public/events.json")


def clean(s):
    return " ".join(s.split())


def txt(x):
    return clean(x.get_text(" ", strip=True)) if x else ""


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()[:20]


def genre(s):
    for k, p in [
        ("Punk", "punk"),
        ("Jazz", "jazz"),
        ("Hip-Hop", "hip.?hop|rap\\b"),
        ("Elektronik", "techno|electro|elektroni|house|bass|dancehall"),
        ("Rock", "rock|metal"),
        ("Indie", "indie"),
        ("Pop", "pop"),
        ("Soul", "soul|funk"),
        ("Literatur", "lesung|literatur"),
    ]:
        if re.search(p, s, re.I):
            return k
    return "Weitere"


def parse(src, r):
    k = src["kind"]
    if k == "mtw":
        from venues import mtw
        yield from mtw(src, BeautifulSoup(r.text, "html.parser"), now, txt)
        return
    if k in ("batsch", "gibson"):
        from venues import frankfurt

        yield from frankfurt(src, BeautifulSoup(r.text, "html.parser"), TZ, genre, txt)
        return
    if k.startswith("venue") or k == "zoom" or k.startswith("city"):
        from discovery import parse_calendar

        yield from parse_calendar(
            src, BeautifulSoup(r.text, "html.parser"), TZ, genre, txt
        )
        return
    if k == "liga":
        for m in r.json():
            if m["team1"]["teamId"] == src["team"] and not m["matchIsFinished"]:
                yield dict(
                    title=m["team1"]["teamName"] + " – " + m["team2"]["teamName"],
                    start=datetime.fromisoformat(m["matchDateTimeUTC"])
                    .astimezone(TZ)
                    .isoformat(),
                    genre="Sport",
                    url="https://www.openligadb.de/match/" + str(m["matchID"]),
                    info=m["leagueName"]
                    + " · "
                    + m["group"]["groupName"]
                    + " · Termin vorläufig, Spielort prüfen",
                    ref=str(m["matchID"]),
                )
        return
    soup = BeautifulSoup(r.text, "html.parser")
    for x in soup.select(".gig" if k == "gretchen" else "[data-event-date]"):
        ticket = None
        if k == "gretchen":
            t = x.select_one(".title h2 a[href]")
            if not t:
                continue
            title = txt(t)
            tags = txt(t.find_parent(class_="title")).removesuffix(title).strip()
            url = urljoin(src["url"], t["href"])
            ref = url
            line = txt(x.select_one(".date"))
            d = re.search(r"\d\d\.\d\d\.\d{4}", line)
            if not d:
                continue
            date = datetime.strptime(d[0], "%d.%m.%Y").date().isoformat()
            line = line[d.end() :]
            info = (
                " · ".join(txt(i) for i in x.select(".lineup"))
                .split("*Vorverkauf")[0]
                .split("*Abendkasse")[0][:290]
            )
            raw = txt(x)
        else:
            a = x.find_previous("a", href="#" + x["id"])
            if not a or not a.h2:
                continue
            title = txt(a.h2)
            tags = txt(a).split(" ")[0]
            date = x["data-event-date"]
            url = src["url"] + "#" + x["id"]
            ref = url
            b = x.select_one(".ticket-btn[href]")
            if b:
                ticket = urljoin(url, b["href"])
            line = txt(x.select_one(".event-facts p")) + " " + txt(a)
            info = (
                txt(x.select_one(".event-facts p"))
                .split("Links")[0]
                .removeprefix("Time")
                .strip()[:100]
            )
            raw = txt(a) + " " + txt(x)[:300]
        show = re.search(
            r"(?:show|starts?|beginn|concert)\s*:?\s*(\d{1,2})(?:[.:h](\d\d))?",
            line,
            re.I,
        )
        h = show or re.search(r"(\d{1,2})(?:[.:](\d\d)|h\b)", line)
        if not h or int(h[1]) > 23:
            continue
        start = datetime.fromisoformat(f'{date}T{int(h[1]):02}:{h[2] or "00"}').replace(
            tzinfo=TZ
        )
        price = re.search(
            r"(?:vorverkauf|abendkasse|vvk)\s*(?:ab\s*)?(\d+(?:[.,]\d+)?)\s*€",
            raw,
            re.I,
        )
        yield dict(
            title=title,
            start=start.isoformat(),
            doors=not show and "door" in line.lower(),
            genre=genre(tags + " " + title),
            tags=tags,
            url=url,
            ref=ref,
            ticket=ticket,
            info=info,
            price=(
                float(price[1].replace(",", "."))
                if price
                else 0 if re.search("eintritt frei", raw, re.I) else None
            ),
            cancelled=bool(
                re.search(r"abgesagt|cancelled|canceled|fällt aus", raw, re.I)
            ),
            _raw=raw[:600],
        )


def valid(e):
    return bool(
        e["title"].strip()
        and e["venue"]
        and e["genre"]
        and datetime.fromisoformat(e["start"]).tzinfo
        and all(
            urlparse(u).scheme == "https" and urlparse(u).hostname
            for u in [e["url"], e.get("ticket")]
            if u
        )
        and e["url"]
        and (e.get("price") is None or 0 <= e["price"] <= 100000)
    )


def fetch(s):
    if s["kind"] in ("tip", "west") or s.get("homepage"):
        from scout import extra, schema_events

        out = []
        for e in (
            schema_events(s, TZ, genre)
            if s.get("homepage")
            else extra(s, TZ, genre, now)
        ):
            e.update(
                source=s["kind"],
                id=digest(s["kind"] + e.pop("ref")),
                center=s.get("center", [50.1167, 8.68333]),
                address=s["address"],
            )
            if s["kind"].startswith("open"):
                e.pop("channel", None)
                e["origin"] = s["homepage"]
            e.setdefault("venue", s["name"])
            if valid(e):
                out.append(e)
        if not out:
            raise ValueError("Empty feed")
        return out

    for i in range(1 if s.get("channel") else 3):
        try:
            u = s["url"].format(season=now.year - int(now.month < 7))
            r = httpx.get(
                u,
                follow_redirects=True,
                timeout=18,
                headers={
                    "User-Agent": "TaktEvents/1.0 (+https://github.com/IDenario/takt-events)"
                },
            )
            r.raise_for_status()
            rows = []
            for e in parse(s, r):
                e.update(
                    id=digest(s["kind"] + e.pop("ref")),
                    source=s["kind"],
                    venue=e.get("venue", s["name"]),
                    address=e.get("address", s["address"]),
                    geo=s.get("geo"),
                )
                if valid(e):
                    rows.append(e)
            if not rows:
                raise ValueError("empty source")
            return rows
        except Exception:
            if i == 2 or s.get("channel"):
                raise
            time.sleep(2**i)


def merge(rows):
    out = {}
    for e in rows:
        key = (
            re.sub(r"\W", "", e["title"].casefold()),
            e["start"],
            e["venue"].casefold(),
        )
        if key in out:
            a = out[key]
            a["ticket"] = a.get("ticket") or e.get("ticket")
            a["cancelled"] = bool(a.get("cancelled") or e.get("cancelled"))
        else:
            out[key] = e
    return sorted(out.values(), key=lambda x: x["start"])


def run():
    old = json.loads(file.read_text())["events"] if file.exists() else []
    data = {x["id"]: x for x in old}
    failed = []
    fresh = {}
    pending = []
    directory = (
        json.loads(file.read_text()).get("directory", {}) if file.exists() else {}
    )
    cities = []
    sources = json.loads(Path("sources.json").read_text())
    if any(s.get("discover") for s in sources):
        try:
            from discovery import regions

            cities = list(regions())
            sources.extend(
                s
                for i, s in enumerate(cities)
                if s["kind"] == "city16601"
                or i % 12 == now.hour % 12
                or os.getenv("INITIAL")
            )
        except Exception as ex:
            print("Directory unavailable", ex)
    from scout import discover, details

    if os.getenv("LOCAL_AI"):
        from openvenues import refresh

        sources.extend(list(refresh(directory, cities, now)))
        sources.extend(list(discover(sources, now)))
    remaining = 24
    for s in sources:
        if s["kind"].startswith(("city", "venue")):
            time.sleep(0.7)
        try:
            rows = fetch(s)
            print(s["name"], len(rows))
            for e in rows:
                raw = e.pop("_raw", "")
                finger = digest(json.dumps(e, sort_keys=True) + raw)
                prev = data.get(e["id"], {})
                e["hash"] = finger
                if prev.get("hash") == finger:
                    for field in ("ai", "changed", "listen", "checked"):
                        if field in prev:
                            e[field] = prev[field]
                elif prev:
                    e["changed"] = now.isoformat()
                if (
                    e["source"] in ("batsch", "gibson", "zoom")
                    and not e.get("checked")
                    and remaining
                    and os.getenv("LOCAL_AI")
                ):
                    remaining -= 1
                    try:
                        description = details(e)
                        raw = description or raw
                        e["checked"] = True
                        e.pop("ai", None)
                    except Exception as exc:
                        print("Detail unavailable", str(exc)[:80])
                if e["source"] == "gibson" and e.get("info"):
                    e["artists"] = [
                        v.strip()
                        for v in re.split(",| · ", e["info"].split(":", 1)[-1])
                        if v.strip()
                    ]
                if e.get("channel") and "ai" not in e and not raw:
                    pending.append((e, ""))
                elif raw and "ai" not in e:
                    pending.append((e, raw))
                fresh[e["id"]] = e
        except Exception as ex:
            print("Source unavailable", s["name"], ex)
            if not s.get("channel"):
                failed.append(s["kind"])
    if os.getenv("LOCAL_AI"):
        from websearch import collect

        try:
            for e in collect(sources, now, TZ, genre):
                raw = e.pop("_raw", e["title"])
                if not valid(e) or datetime.fromisoformat(e["start"]) < now - timedelta(
                    hours=6
                ):
                    continue
                previous = data.get(e["id"], {})
                e["hash"] = digest(json.dumps(e, sort_keys=True) + raw)
                if e["hash"] == previous.get("hash") and "ai" in previous:
                    e["ai"] = previous["ai"]
                else:
                    pending.append((e, raw))
                fresh[e["id"]] = e
        except Exception as exc:
            print("Web fallback", str(exc)[:120])
    if not fresh:
        raise RuntimeError("No valid feeds")
    pending.extend(
        (e, "")
        for key, e in data.items()
        if key not in fresh and e.get("channel") and "ai" not in e
    )
    if pending and os.getenv("LOCAL_AI"):
        try:
            from enrich import enrich

            enrich(
                sorted(
                    [x for x in pending if x[1]],
                    key=lambda x: not (
                        x[0].get("checked") or x[0]["source"] in ("west", "tip")
                    ),
                )[:90]
                + [x for x in pending if not x[1]]
            )
        except Exception as ex:
            print("::warning::AI fallback", ex)
    for id, e in data.items():
        if (
            id not in fresh
            and e["source"] not in failed
            and e["source"] in {s["kind"] for s in sources}
        ):
            e["unconfirmed"] = True
    data.update(fresh)
    archive = Path("archive.json")
    past = json.loads(archive.read_text()) if archive.exists() else {}
    events = []
    for e in merge(data.values()):
        if datetime.fromisoformat(e["start"]) + timedelta(hours=6) < now:
            past[e["id"]] = e
        else:
            events.append(e)
    if not events or not all(map(valid, events)):
        raise ValueError("Invalid output")
    payload = dict(
        events=events,
        directory=directory,
        failed=failed,
        credit="Quellenverzeichnis: © OpenStreetMap contributors (ODbL), Wikidata (CC0). Sport: OpenLigaDB (www.openligadb.de), ODbL 1.0",
    )
    previous = json.loads(file.read_text()) if file.exists() else {}
    previous.pop("updated", None)
    if previous != payload:
        payload["updated"] = now.isoformat()
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1))
        tmp.replace(file)
    archive.write_text(
        json.dumps(dict(list(past.items())[-3000:]), ensure_ascii=False, indent=1)
    )


if __name__ == "__main__":
    run()
