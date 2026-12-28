"""Public search metadata only. Never fetch Eventbrite pages."""

import json, re, hashlib
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from scout import schema_events

MONTHS = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()


def parse_hit(hit, city, tz, genre):
    url = hit["url"].split("?")[0].split("#")[0].rstrip("/")
    m = re.fullmatch(
        r"https://(?:www\.)?eventbrite\.(?:de|com)/e/[\w%-]+-(\d{7,})", url
    )
    if not m:
        return
    title = " ".join(hit["title"].split())
    meta = title + " " + hit.get("content", "")
    if city["name"].casefold() not in meta.casefold():
        return
    match = re.search(
        r"(\d{1,2})\.\s+("
        + "|".join(MONTHS)
        + r") (20\d\d)\s*[•·,|–-]?\s*(?:Beginnt um |ab )?(\d{1,2}):(\d\d)",
        title,
        re.I,
    )
    if not match:
        return
    day, month, year, h, minute = match.groups()
    start = datetime(
        int(year),
        MONTHS.index(month.capitalize()) + 1,
        int(day),
        int(h),
        int(minute),
        tzinfo=tz,
    )
    name = re.split(r"\s+Tickets?[, |]|\s+\| Eventbrite", title, flags=re.I)[0].strip()
    if name == title or not name:
        return
    venue = next(
        (
            v
            for v in [
                "ZOOM Frankfurt",
                "Fortuna Irgendwo",
                "Gibson Club",
                "Tanzhaus West",
                "Batschkapp",
                "Nachtleben Frankfurt",
            ]
            if v.casefold() in meta.casefold()
        ),
        None,
    )
    if venue == "ZOOM Frankfurt":
        name = re.split(r"\s+•\s+Zoom", name, flags=re.I)[0]
    return dict(
        id="eb" + m[1],
        source="eventbrite",
        title=name,
        start=start.isoformat(),
        venue=venue or "Ort bei Eventbrite prüfen",
        address=city["name"],
        center=city["center"],
        genre=genre(name),
        info="Aus dem Suchindex · Termin beim Veranstalter prüfen",
        url=url,
        ticket=url,
        tags="Eventbrite",
    )


def search(query):
    response = httpx.post(
        "https://api.tavily.com/search",
        headers={"X-Tavily-Access-Mode": "keyless"},
        json={"query": query, "max_results": 10, "search_depth": "basic"},
        timeout=20,
    )
    response.raise_for_status()
    return response.json()["results"]


def collect(sources, now, tz, genre):
    main = dict(name="Frankfurt am Main", center=[50.1167, 8.68333])
    other = [
        s for s in sources if s["kind"].startswith("city") and s["kind"] != "city16601"
    ]
    cities = [main] + ([other[now.toordinal() % len(other)]] if other else [])
    for hit in json.loads(Path("search_seed.json").read_text()):
        event = parse_hit(hit, main, tz, genre)
        if event and datetime.fromisoformat(event["start"]) >= now:
            yield event
    for city in cities:
        label = city["name"]
        query = (
            'site:eventbrite.de/e/ "'
            + label
            + '" Tickets Party Konzert '
            + MONTHS[now.month % 12]
            + " "
            + str(now.year + int(now.month == 12))
        )
        for q in [
            query,
            label
            + " Veranstaltungen Clubs Konzertkalender DJ Programm "
            + str(now.year),
        ]:
            try:
                results = search(q)
            except Exception as exc:
                print("Web search unavailable", str(exc)[:130])
                return
            print("Web search", label, len(results))
            scanned = set()
            for hit in results:
                try:
                    event = parse_hit(hit, city, tz, genre)
                    if event:
                        yield event
                        continue
                    u = urlsplit(hit["url"])
                    if (
                        not u.hostname
                        or "eventbrite" in u.hostname
                        or u.hostname in scanned
                        or len(scanned) >= 4
                    ):
                        continue
                    if (
                        label.casefold()
                        not in (hit["title"] + hit.get("content", "")).casefold()
                    ):
                        continue
                    scanned.add(u.hostname)
                    src = dict(
                        homepage=hit["url"],
                        center=city["center"],
                        channel="web",
                        searchCity=label,
                    )
                    for e in schema_events(src, tz, genre):
                        e.pop("channel", None)
                        e.update(
                            id="web"
                            + hashlib.sha256(e.pop("ref").encode()).hexdigest()[:20],
                            source="web",
                            address=label,
                        )
                        yield e
                except Exception as err:
                    print("Skipping search result", str(err)[:80])
