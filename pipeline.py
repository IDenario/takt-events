from curated import curated, merge
from genres import genre, category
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


from urllib.parse import parse_qs, urlsplit
from concurrent.futures import ThreadPoolExecutor

sources = json.loads(Path("sources.json").read_text())
BASE = "https://www.wasgehtapp.de/"


def regional(soup, src):
    seen = set()
    for x in soup.select(".termin[loc]"):
        a = x.select_one("a.target[href]")
        if not a:
            continue
        date = parse_qs(urlsplit(a["href"]).query).get("date", [""])[0]
        t = re.search(r"(\d\d?:\d\d)", txt(x.select_one(".zeit")))
        venue = txt(x.select_one("a.location")).removeprefix("pin ").strip()
        if not t or not date or not venue or not x["loc"].isdigit():
            continue
        try:
            start = datetime.strptime(date + " " + t[1], "%Y-%m-%d %H:%M").replace(
                tzinfo=TZ
            )
        except ValueError:
            continue
        title = txt(a)
        cat = x.get("data-kat", "")
        if not title or cat == "kino":
            continue
        g = genre(title)
        if g == "Weitere":
            g = cat.capitalize() or g
        ref = x["id"] + date
        if ref in seen:
            continue
        seen.add(ref)
        yield dict(
            title=title,
            start=start.isoformat(),
            venue=venue,
            url=BASE + "termin_details.php?id=" + x["id"] + "&date=" + date,
            ref=ref,
            genre=g,
            tags=cat,
            info=txt(x.select_one(".subtitel"))[:120],
            address=src["city"],
            center=src["center"],
            cancelled=bool(re.search("abgesagt|cancelled", title, re.I)),
        )


def many(v):
    return v if isinstance(v, list) else [v] if v else []


def structured(v):
    for x in many(v):
        if not isinstance(x, dict):
            continue
        if x.get("startDate") and x.get("name"):
            yield x
        for key in ("itemListElement", "item", "@graph", "mainEntity"):
            yield from structured(x.get(key))


def eb_times(html):
    for m in re.finditer(r'"results":\s*(?=\[\{"id":)', html):
        try:
            rows = json.JSONDecoder().raw_decode(html, m.end())[0]
        except ValueError:
            continue
        for r in rows:
            if r.get("start_time") and not r.get("hide_start_time"):
                yield str(r["id"]), r


def event(x, src, times):
    url = urljoin(src["url"], x.get("url") or "")
    if not x.get("url") or urlsplit(url).netloc != urlsplit(src["url"]).netloc:
        return
    meta = times.get(url.split("?")[0].split("-")[-1], {})
    raw = meta["start_date"] + "T" + meta["start_time"] if meta else x["startDate"]
    date = datetime.fromisoformat(raw)
    if not date.tzinfo:
        date = date.replace(tzinfo=TZ)
    if "T" not in raw:
        date = date.replace(hour=23, minute=59)
    loc = x.get("location") or {}
    addr = loc.get("address") or {}
    if not isinstance(addr, dict):
        addr = {"streetAddress": str(addr)}
    geo = loc.get("geo") or {}
    point = (
        [float(geo["latitude"]), float(geo["longitude"])]
        if geo.get("latitude") and geo.get("longitude")
        else None
    )
    artists = []
    links = {}
    styles = list(many(x.get("genre"))) + [
        t["display_name"] for t in meta.get("tags", []) if t.get("display_name")
    ]
    for p in many(x.get("performer") or x.get("headliner") or x.get("mainAct")):
        if isinstance(p, str):
            p = {"name": p}
        name = clean(p.get("name", ""))
        if not name or name in artists:
            continue
        artists.append(name)
        styles += many(p.get("genre"))
        for u in many(p.get("sameAs")) + [p.get("url")]:
            if isinstance(u, str) and re.fullmatch(
                r"https://(?:open\.spotify\.com/artist/[A-Za-z0-9]{22}|(?:www\.)?soundcloud\.com/[\w-]+(?:/[\w-]+)?)/?",
                u,
            ):
                links[name] = u
                break
    title = clean(x["name"].split(" @ ")[0])
    info = txt(BeautifulSoup(x.get("description") or "", "html.parser"))[:350]
    if not artists:
        hit = re.search(
            r"(?:line[ -]?up|main ?act|headliner)\s*:\s*([^.;|!?]{2,100})", info, re.I
        )
        if hit:
            artists = [
                n.strip() for n in re.split(r"[,·/]", hit[1]) if 1 < len(n.strip()) < 48
            ]
    tags = ", ".join(dict.fromkeys(str(t) for t in styles))
    g = genre(" ".join([tags, title, info]))
    offer = next(iter(many(x.get("offers"))), {}) or {}
    price = offer.get("price") if offer.get("priceCurrency") == "EUR" else None
    return dict(
        title=title,
        url=url,
        ref=url.split("?")[0] + raw[:10],
        start=date.astimezone(TZ).isoformat(),
        dateOnly="T" not in raw,
        venue=loc.get("name") or src["city"],
        address=", ".join(
            filter(
                None,
                [addr.get("streetAddress"), addr.get("addressLocality") or src["city"]],
            )
        ),
        geo=point,
        center=point or src["center"],
        genre=g if g != "Weitere" else src["fallback"],
        info=info,
        tags=tags,
        artists=artists,
        listen=links,
        price=float(price) if re.fullmatch(r"\d+(?:\.\d+)?", str(price)) else None,
        cancelled=meta.get("is_cancelled", False)
        or "Cancelled" in str(x.get("eventStatus")),
    )


def parse(k, src, html):
    soup = BeautifulSoup(html, "html.parser")
    if k == "WasGehtApp":
        yield from regional(soup, src)
        return
    times = dict(eb_times(html)) if k == "Eventbrite" else {}
    for node in soup.select('script[type="application/ld+json"]'):
        try:
            doc = json.loads(node.text)
        except ValueError:
            continue
        for x in structured(doc):
            try:
                e = event(
                    x,
                    dict(
                        src,
                        fallback={
                            "Songkick": "Konzert",
                            "Xceed": "Club",
                            "Eventbrite": "Musik",
                        }.get(k, "Sonstige"),
                    ),
                    times,
                )
                if e:
                    yield e
            except (TypeError, KeyError, ValueError, AttributeError):
                continue


def fetch(pair):
    k, src = pair
    try:
        if os.getenv("FIXTURES"):
            html = Path("__pycache__/" + k + src["city"] + ".html").read_text()
        else:
            r = httpx.get(src["url"], timeout=20, follow_redirects=True)
            r.raise_for_status()
            if urlsplit(str(r.url)).netloc != urlsplit(src["url"]).netloc:
                raise ValueError("unexpected host")
            html = r.text
        rows = []
        for e in parse(k, src, html):
            e.update(source=k, id=digest(k + e.pop("ref")), region=src["city"])
            if valid(e):
                rows.append(e)
        return rows
    except Exception as exc:
        print(k, src["city"], str(exc)[:100])
        return []


def track(name):
    r = httpx.get(
        "https://itunes.apple.com/search",
        params=dict(term=name, entity="song", country="DE", limit=6),
        timeout=7,
    )
    for t in r.raise_for_status().json()["results"]:
        url = t.get("trackViewUrl", "")
        if t.get("artistName", "").casefold() == name.casefold() and url.startswith(
            "https://music.apple.com/"
        ):
            return url, t.get("primaryGenreName", "")


def listening(rows, old):
    known = {
        a: (u, e.get("artistGenres", {}).get(a, ""))
        for e in old
        for a, u in e.get("listen", {}).items()
        if u.startswith("https://music.apple.com/")
    }
    names = list(
        dict.fromkeys(
            a
            for e in rows
            for a in e.get("artists", [])
            if a not in e.get("listen", {}) and a not in known
        )
    )
    if names:
        offset = int(now.timestamp() / 3600) * 16 % len(names)
        for a in (names[offset:] + names[:offset])[: int(os.getenv("LOOKUPS", "16"))]:
            try:
                known[a] = track(a)
            except httpx.HTTPError:
                break
            except ValueError:
                continue
            time.sleep(3.2)
    for e in rows:
        for a in e.get("artists", []):
            if known.get(a):
                url, style = known[a]
                e.setdefault("listen", {}).setdefault(a, url)
                if style:
                    e.setdefault("artistGenres", {})[a] = style
                    if a == e["artists"][0] and e["genre"] in (
                        "Konzert",
                        "Club",
                        "Musik",
                    ):
                        g = genre(style)
                        if g != "Weitere":
                            e["genre"] = g


def run():
    old = (
        [
            e
            for e in json.loads(file.read_text())["events"]
            if e["source"] in sources or e["source"] == "Spielstätten"
        ]
        if file.exists()
        else []
    )
    jobs = [(k, s) for k, v in sources.items() for s in v]
    data = {}
    failed = []
    with ThreadPoolExecutor(4) as pool:
        for (k, s), batch in zip(jobs, pool.map(fetch, jobs)):
            if not batch:
                failed.append(k + " · " + s["city"])
                batch = [
                    e for e in old if e["source"] == k and e.get("region") == s["city"]
                ]
            for e in batch:
                if datetime.fromisoformat(e["start"]) + timedelta(hours=6) > now:
                    data[e["id"]] = e
    rows = merge(data.values(), curated(now, old))
    if not rows:
        raise ValueError("Empty feed")
    listening(rows, old)
    if os.getenv("LOCAL_AI"):
        try:
            from enrich import curate

            curate(rows)
        except Exception as exc:
            print("Genre fallback", str(exc)[:120])
    for e in rows:
        e["category"] = category(e)
    payload = dict(
        events=rows,
        failed=failed,
        platforms=["Spielstätten", *sources],
        updated=now.isoformat(),
    )
    tmp = file.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1))
    tmp.replace(file)


if __name__ == "__main__":
    run()
