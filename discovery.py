import re, json, time, httpx
from bs4 import BeautifulSoup
from urllib.parse import parse_qs, urlsplit, urljoin
from datetime import datetime

BASE = "https://www.wasgehtapp.de/"


def regions():
    html = httpx.get(BASE, follow_redirects=True, timeout=15).raise_for_status().text
    for a in BeautifulSoup(html, "html.parser").select(
        'a[einwohner][href^="index.php?"]'
    ):
        q = parse_qs(urlsplit(a["href"]).query)
        yield dict(
            kind="city" + q["geo_id"][0],
            name=a.text.strip(),
            url=BASE + a["href"],
            address=a.text.strip() + " · Region",
            center=[float(q["y"][0]), float(q["x"][0])],
        )


def parse_calendar(src, soup, tz, genre, txt):
    if src["kind"] == "zoom":
        for block in soup.select('script[type="application/ld+json"]'):
            x = json.loads(block.text)
            if x.get("@type") != "Event" or not x.get("doorTime"):
                continue
            start = datetime.fromisoformat(
                x["startDate"][:10] + "T" + x["doorTime"]
            ).replace(tzinfo=tz)
            yield dict(
                title=x["name"],
                start=start.isoformat(),
                doors=True,
                url=x["url"],
                ref=x["url"],
                genre=genre(x["name"]),
                info=str(x.get("performer") or ""),
                cancelled="Cancelled" in x.get("eventStatus", ""),
                tags="ZOOM",
                _raw=x["name"],
            )
        return
    if src.get("channel"):
        for card in soup.select(".termin.inline"):
            card["loc"] = src["channel"]
    seen = set()
    for x in soup.select(".termin[loc]"):
        a = x.select_one("a.target[href]")
        if not a:
            continue
        date = parse_qs(urlsplit(a["href"]).query).get("date", [""])[0]
        t = re.search(r"(\d\d?:\d\d)", txt(x.select_one(".zeit")))
        venue = (
            src["name"]
            if src.get("channel")
            else txt(x.select_one("a.location")).removeprefix("pin ").strip()
        )
        if not t or not date or not venue or not x["loc"].isdigit():
            continue
        if src["kind"] == "city16601" and venue.lower() == "zoom":
            continue
        try:
            start = datetime.strptime(date + " " + t[1], "%Y-%m-%d %H:%M").replace(
                tzinfo=tz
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
            channel=x["loc"],
            center=src["center"],
            cancelled=bool(re.search("abgesagt|cancelled", title, re.I)),
        )
        if len(seen) >= 24 and src["kind"] != "city16601":
            break
