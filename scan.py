"""Public venue calendars, with bounded same-site navigation."""

import json, re, hashlib
from pathlib import Path
from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor


def external(url, redirects=3):
    """Fetch one public HTTPS page, pinning the checked IPv4 address. Only same-site redirects."""
    import ipaddress, socket, subprocess

    p = urlsplit(url)
    if (
        p.scheme != "https"
        or not re.fullmatch(r"[a-z0-9][a-z0-9.-]+\.[a-z]{2,}", p.netloc)
        or not re.fullmatch(r"/[A-Za-z0-9._~%/-]*", p.path or "/")
    ):
        raise ValueError("Invalid calendar")
    ip = ipaddress.ip_address(socket.gethostbyname(p.netloc))
    if not ip.is_global or ip.is_multicast:
        raise ValueError("Invalid address")
    data = subprocess.run(
        [
            "curl",
            "-q",
            "--noproxy",
            "*",
            "-fs",
            "--compressed",
            "-w",
            "\n%{redirect_url}",
            "--proto",
            "=https",
            "--max-filesize",
            "2500000",
            "--max-time",
            "6",
            "-A",
            "TaktEvents/1.0 (+https://github.com/IDenario/takt-events)",
            "--resolve",
            f"{p.netloc}:443:{ip}",
            "--",
            url,
        ],
        stdout=subprocess.PIPE,
        timeout=8,
        check=True,
    )
    body, _, target = data.stdout.rpartition(b"\n")
    if target:
        dest = target.decode()
        if redirects <= 0 or urlsplit(dest).netloc.removeprefix(
            "www."
        ) != p.netloc.removeprefix("www."):
            raise ValueError("Unexpected calendar redirect")
        return external(dest, redirects - 1)
    return BeautifulSoup(body, "html.parser")


def host(url):
    return urlsplit(url).netloc.removeprefix("www.")


def pages(v):
    url = v["url"]
    home = external(url)
    yield url, home
    seen = {url.rstrip("/")}
    for a in home.select("a[href]"):
        href = urljoin(url, a["href"]).split("#")[0]
        if host(href) != host(url) or href.rstrip("/") in seen:
            continue
        if not re.fullmatch(
            "events?|veranstaltungen|kalender|programm|termine|konzerte|agenda|partys|spielplan|upcoming events|eventkalender",
            a.get_text(" ", strip=True),
            re.I,
        ):
            continue
        seen.add(href.rstrip("/"))
        try:
            yield href, external(href)
        except Exception:
            pass
        if len(seen) >= 3:
            break


def scan(v):
    from pipeline import structured, event, valid, digest, now

    rows = {}
    notes = []
    try:
        for url, soup in pages(v):
            for script in soup.select('script[type="application/ld+json"]'):
                try:
                    doc = json.loads(script.text)
                except ValueError:
                    continue
                for x in structured(doc):
                    try:
                        absolute = urljoin(url, x.get("url") or url)
                        if host(absolute) != host(url):
                            continue
                        x["url"] = absolute
                        e = event(x, dict(v, url=absolute, fallback="Weitere"), {})
                        if not e or not valid(e):
                            continue
                        e.update(
                            source="Spielstätten",
                            id=digest(e.pop("ref") + v["name"]),
                            origin=v["url"],
                            region=v["city"],
                        )
                        if e["venue"] == v["city"]:
                            e["venue"] = v["name"]
                        rows[e["id"]] = e
                    except (ValueError, TypeError, KeyError, AttributeError):
                        continue
            for node in soup.select("nav,footer,style,script,header,noscript"):
                node.decompose()
            text = " ".join(soup.stripped_strings)
            notes.append(dict(url=url, text=text[:8000]))
        return list(rows.values()), notes
    except Exception:
        return [], []


def collect(venues):
    with ThreadPoolExecutor(8) as pool:
        for v, (rows, notes) in zip(venues, pool.map(scan, venues)):
            yield v, rows, notes


def snapshot():
    from pipeline import now

    venues = json.loads(Path("venues.json").read_text())
    cache = Path("__pycache__/calendars")
    cache.mkdir(exist_ok=True, parents=True)
    changes = []
    for v, rows, notes in collect(venues):
        if not notes:
            continue
        key = hashlib.sha256(v["url"].encode()).hexdigest()[:16]
        out = cache / (key + ".json")
        content = json.dumps(
            dict(venue=v, events=rows, pages=notes), ensure_ascii=False
        )
        if not out.exists() or out.read_text() != content:
            out.write_text(content)
            changes.append((v["name"], str(out)))
    print(json.dumps(changes, ensure_ascii=False))


if __name__ == "__main__":
    snapshot()


def direct():
    import httpx
    from adapters import mtw, frankfurt
    from pipeline import now, txt, genre, TZ

    for v in json.loads(Path("venues.json").read_text()):
        try:
            h = host(v["url"])
            if h == "gotec-club.com":
                for row in (
                    httpx.get("https://gotec-club.com/api/events", timeout=12)
                    .raise_for_status()
                    .json()["events"]
                ):
                    if not row["url"].startswith("https://gotogotec.ticket.io/"):
                        continue
                    title = row["name"]
                    act = re.match(
                        r"^(.+?) (?:ALL NIGHT LONG|INNER CIRCLE SESSION|AND MORE)",
                        title,
                        re.I,
                    )
                    yield dict(
                        title=title,
                        key=row["url"],
                        url=row["url"],
                        start=row["start"],
                        venue="GOTEC",
                        address="Karlsruhe",
                        center=v["center"],
                        genre=(
                            "Electronic" if genre(title) == "Weitere" else genre(title)
                        ),
                        price=row.get("price"),
                        cancelled=row.get("cancelled"),
                        mainAct=act[1].title() if act else None,
                        exception=True,
                    )
            if h not in ("mtwclub.de", "gibson-club.de", "batschkapp.net"):
                continue
            src = dict(
                v,
                kind="gibson" if h == "gibson-club.de" else "batsch",
                address=v["city"],
            )
            if h == "gibson-club.de":
                src["url"] = "https://gibson-club.de/events/"
            soup = external(src["url"])
            batch = (
                mtw(src, soup, now, txt)
                if h == "mtwclub.de"
                else frankfurt(src, soup, TZ, genre, txt)
            )
            for e in batch:
                if (
                    not e["url"].startswith("https://")
                    or e["start"][:10] < now.date().isoformat()
                ):
                    continue
                e["key"] = e.pop("ref")
                e.setdefault("venue", v["name"])
                e.setdefault("address", v["city"])
                e.pop("_raw", None)
                if h == "gibson-club.de" and e.get("info"):
                    e["artists"] = [
                        s.strip()
                        for s in re.split(",| · ", e["info"].split(":", 1)[-1])
                        if s.strip()
                    ]
                yield e
        except Exception as exc:
            print(v["name"], str(exc)[:70])
