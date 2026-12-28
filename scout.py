"""Discover calendar pages, then extract factual event and listening metadata."""

import re, json, time, os
from datetime import datetime, timedelta
from urllib.parse import urljoin, urlsplit, parse_qs, unquote
from bs4 import BeautifulSoup
import httpx
from discovery import BASE
from functools import lru_cache


def clean(t):
    return " ".join(t.split())


def text(a):
    return clean(a.get_text(" ", strip=True)) if a else ""


def page(url):
    r = httpx.get(
        url,
        timeout=10,
        follow_redirects=False,
        headers={
            "User-Agent": "TaktEvents/1.0 (+https://github.com/IDenario/takt-events)"
        },
    )
    return BeautifulSoup(r.raise_for_status().text, "html.parser")


def discover(sources, now):
    # Rotate through cities, with Frankfurt as primary region.
    cities = [s for s in sources if s["kind"].startswith("city")]
    other = [s for s in cities if s["kind"] != "city16601"]
    selected = [s for s in cities if s["kind"] == "city16601"] + (
        [other[now.toordinal() % len(other)]] if other else []
    )
    for s in selected:
        try:
            soup = page(s["url"].replace("index.php?", "locations.php?"))
            pool = {}
            sites = {}
            for a in soup.select("a.location.target[href]"):
                key = parse_qs(urlsplit(a["href"]).query).get("id", [""])[0]
                desc = text(a.parent.parent.select_one("small"))
                if (
                    not key.isdigit()
                    or not text(a)
                    or text(a).lower()
                    in {"zoom", "gibson", "gibson club", "nachtleben", "batschkapp"}
                ):
                    continue
                if re.search(
                    "club|konzert|disco|festival|musik|kultur|halle|theater|tanz|bühne|arena",
                    desc + " " + text(a),
                    re.I,
                ):
                    pool[key] = (text(a), desc)
                    home = a.parent.select_one('a[tip*="Homepage"]')
                    if home and home.get("href", "").startswith(
                        ("https://", "http://")
                    ):
                        sites[key] = (
                            "https://" + urlsplit(home["href"]).netloc.lower() + "/"
                        )
            if not pool:
                continue
            keys = list(pool)
            if os.getenv("LOCAL_AI"):
                try:
                    from enrich import encoder

                    encode = encoder()
                    target = encode(
                        [
                            "Musikclub Konzertsaal Live Konzerte DJs Partys Tanzfläche Techno Festival Veranstaltungshalle"
                        ]
                    )[0]
                    score = {}
                    for i in range(0, len(keys), 24):
                        sub = keys[i : i + 24]
                        score.update(
                            zip(sub, encode([" ".join(pool[k]) for k in sub]) @ target)
                        )
                    keys.sort(key=lambda k: -score[k])
                except Exception as exc:
                    print("Source ranking fallback", str(exc)[:100])
            offset = (now.hour + now.toordinal() * 24) * 5 % len(keys)
            print("Source search", s["name"], len(keys), "candidates")
            probes = 0
            for k in dict.fromkeys(keys[:2] + (keys + keys)[offset : offset + 5]):
                yield dict(
                    s,
                    kind="venue" + k,
                    channel=k,
                    name=pool[k][0],
                    url=BASE + "location.php?id=" + k,
                )
                if k in sites and probes < 3:
                    probes += 1
                    yield dict(
                        s,
                        kind="site" + k,
                        channel=k,
                        name=pool[k][0],
                        homepage=sites[k],
                    )
        except Exception as exc:
            print("Discovery unavailable", s["name"], str(exc)[:100])


def audio_links(soup):
    found = {}
    for tag in soup.select("a[href],iframe[src], [data-src]"):
        u = tag.get("href") or tag.get("src") or tag.get("data-src") or ""
        p = urlsplit(u)
        if p.hostname == "w.soundcloud.com":
            u = parse_qs(p.query).get("url", [""])[0]
            p = urlsplit(u)
        if p.scheme != "https" or p.username:
            continue
        if p.hostname == "open.spotify.com":
            m = re.search(r"/(artist|track|album|playlist)/([a-zA-Z0-9]{22})", p.path)
            if m:
                found["Spotify"] = "https://open.spotify.com/" + m[1] + "/" + m[2]
        if p.hostname in (
            "www.youtube.com",
            "youtube.com",
            "youtu.be",
            "www.youtube-nocookie.com",
            "m.youtube.com",
        ):
            v = parse_qs(p.query).get("v", [p.path.split("/")[-1]])[0]
            if re.fullmatch("[a-zA-Z0-9_-]{11}", v):
                found["YouTube"] = "https://www.youtube.com/watch?v=" + v
        if p.hostname in ("soundcloud.com", "www.soundcloud.com") and re.fullmatch(
            "/[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*/?", p.path
        ):
            found["SoundCloud"] = "https://soundcloud.com" + p.path
    return found


def extra(s, tz, genre, now):
    soup = page(s["url"])
    if s["kind"] == "tip":
        for node in soup.select('script[type="application/ld+json"]'):
            for entry in json.loads(node.text).get("itemListElement", []):
                x = entry["item"]
                start = x.get("startDate", "")
                if "T" not in start or not x.get("url", "").startswith(
                    "https://www.frankfurt-tipp.de/"
                ):
                    continue
                loc = x.get("location") or {}
                blurb = text(BeautifulSoup(x.get("description") or "", "html.parser"))
                yield dict(
                    title=x["name"],
                    venue=loc.get("name") or s["name"],
                    start=datetime.fromisoformat(start).astimezone(tz).isoformat(),
                    url=x["url"],
                    ref=x["url"] + start,
                    genre=genre(x["name"] + " " + blurb),
                    tags="Frankfurt-Tipp",
                    info="",
                    _raw=blurb[:900],
                )
        return
    for card in soup.select(".cm_thw_events_list.event")[:12]:
        try:
            month = (
                "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split().index(
                    text(card.find_previous("h1"))
                )
                + 1
            )
            d = int(text(card.h2).split("/")[-1])
            date = datetime(now.year + int(month < now.month), month, d, tzinfo=tz)
            if date > now + timedelta(days=185):
                continue
            href = card.a["href"]
            if not re.fullmatch("/veranstaltungen/[a-zA-Z0-9_-]+/", href):
                continue
            url = urljoin(s["url"], href)
            time.sleep(0.65)
            detail = page(url)
            line = text(detail)
            h = re.search(r"\b[Aa]b (\d{1,2})(?:[:.](\d\d))? Uhr", line)
            if not h:
                continue
            date = date.replace(hour=int(h[1]), minute=int(h[2] or 0))
            title = text(card.select("h2")[-1])
            artists = list(
                dict.fromkeys(
                    clean(x)
                    for x in re.findall(
                        r"►\s*([^►\n]{1,75})(?=\n|►)", detail.get_text("\n")
                    )
                    if clean(x)
                )
            )
            raw = " ".join(
                dict.fromkeys(
                    text(p)
                    for p in detail.select("p")
                    if len(text(p)) > 50 and "Einlass" not in text(p)
                )
            )[:900]
            yield dict(
                title=title,
                url=url,
                ref=url,
                start=date.isoformat(),
                genre=genre(raw + " " + title),
                info=text(card.select_one("p")),
                tags="Club",
                artists=artists[:24],
                listen=audio_links(detail),
                _raw=raw,
            )
        except Exception as exc:
            print("Club page skipped", str(exc)[:80])


def details(e):
    allowed = {
        "batsch": "www.batschkapp.de",
        "gibson": "gibson-club.de",
        "zoom": "zoomfrankfurt.com",
    }
    if urlsplit(e["url"]).hostname != allowed.get(e["source"]):
        return ""
    time.sleep(0.65)
    s = page(
        e["url"].replace("https://www.batschkapp.de/", "https://www.batschkapp.net/")
    )
    e["listen"] = audio_links(s)
    parts = [
        text(p)
        for p in s.select(
            "main figcaption,main p,article p,.entry-content p"
            if e["source"] != "batsch"
            else "p"
        )
        if 45 < len(text(p)) < 1800
        and not re.search(
            r"parkmöglich|garderobe|datenschutz|cookie|newsletter|haftung|https?://|einlass ab",
            text(p),
            re.I,
        )
    ]
    return " ".join(dict.fromkeys(parts))[:1000]


def external(url, redirects=3):
    """Fetch one public HTTPS page, pinning the checked IPv4 address. No redirects."""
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
            "-w", "\n%{redirect_url}",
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
        if redirects <= 0 or urlsplit(dest).netloc.removeprefix("www.") != p.netloc.removeprefix("www."):
            raise ValueError("Unexpected calendar redirect")
        return external(dest, redirects - 1)
    return BeautifulSoup(body, "html.parser")


def schema_events(src, tz, genre):
    root = src["homepage"]
    soup = external(root)

    def walk(v):
        if isinstance(v, list):
            for part in v:
                yield from walk(part)
        if isinstance(v, dict):
            if str(v.get("@type", "")).endswith("Event"):
                yield v
            for key in (
                "@graph",
                "itemListElement",
                "item",
                "mainEntity",
                "subEvent",
                "event",
            ):
                if key in v:
                    yield from walk(v[key])

    for step in range(2):
        for node in soup.select('script[type="application/ld+json"]'):
            try:
                doc = json.loads(node.text)
            except ValueError:
                continue
            for x in walk(doc):
                if not x.get("name") or "T" not in str(x.get("startDate")):
                    continue
                try:
                    start = datetime.fromisoformat(x["startDate"])
                except ValueError:
                    continue
                if not start.tzinfo:
                    start = start.replace(tzinfo=tz)
                link = urljoin(root, str(x.get("url") or root))
                if urlsplit(link).netloc.removeprefix("www.") != urlsplit(
                    root
                ).netloc.removeprefix("www.") or not link.startswith("https://"):
                    continue
                artists = x.get("performer", [])
                if not isinstance(artists, list):
                    artists = [artists]
                artists = [
                    a["name"]
                    for a in artists
                    if isinstance(a, dict) and isinstance(a.get("name"), str)
                ]
                raw = text(BeautifulSoup(str(x.get("description", "")), "html.parser"))[
                    :900
                ]
                location = x.get("location") or {}
                attrs = {}
                if src.get("searchCity"):
                    town = location.get("address", {}).get("addressLocality", "")
                    if town.casefold() != src[
                        "searchCity"
                    ].casefold() or not location.get("name"):
                        continue
                    attrs["venue"] = str(location["name"])[:120]
                yield dict(
                    **attrs,
                    title=str(x["name"])[:180],
                    start=start.astimezone(tz).isoformat(),
                    url=link,
                    ref=link + start.isoformat() + str(x["name"]),
                    genre=genre(str(x["name"]) + " " + raw),
                    tags="Programm",
                    info=" · ".join(artists),
                    artists=artists,
                    center=src["center"],
                    channel=src["channel"],
                    cancelled="Cancelled" in str(x.get("eventStatus")),
                    _raw=raw,
                )
        if step:
            break
        links = [
            urljoin(root, a["href"])
            for a in soup.select("a[href]")
            if re.fullmatch(
                "programm|events?|konzerte|kalender|veranstaltungen|eventkalender|spielplan|termine|partys|upcoming events", text(a), re.I
            )
        ]
        links = [
            l
            for l in links
            if urlsplit(l).netloc.removeprefix("www.") == urlsplit(root).netloc.removeprefix("www.") and l != root
        ]
        if not links:
            break
        try:
            soup = external(links[0])
        except Exception:
            break
