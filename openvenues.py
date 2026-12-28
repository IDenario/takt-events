"""Public venue discovery independent of paid search APIs."""

import hashlib, re
from urllib.parse import urlsplit
import httpx

HEAD = {"User-Agent": "TaktEvents/1.0 (+https://github.com/IDenario/takt-events)"}


def query(url, **params):
    return (
        httpx.get(url, params=params, headers=HEAD, timeout=22)
        .raise_for_status()
        .json()
    )


def osm(center):
    lat, lon = map(float, center)
    expr = f'[out:json][timeout:12];nwr(around:12000,{lat},{lon})["amenity"~"^(nightclub|music_venue|arts_centre|events_venue|theatre)$"]["website"];out tags 120;'
    for obj in query("https://overpass-api.de/api/interpreter", data=expr)["elements"]:
        t = obj["tags"]
        if t.get("name"):
            yield t["name"], t["website"], t["amenity"]


def wiki(center):
    lat, lon = map(float, center)
    sparql = """SELECT DISTINCT ?name ?url WHERE {
    SERVICE wikibase:around { ?item wdt:P625 ?coords . bd:serviceParam wikibase:center "Point(%s %s)"^^geo:wktLiteral ; wikibase:radius "12" . }
    ?item wdt:P856 ?url; rdfs:label ?name.
    FILTER(lang(?name)="de" && regex(str(?name),"club|konzert|theater|halle|musik|bühne|oper|festival|kultur|arena|jazz","i"))
    } LIMIT 80""" % (lon, lat)
    for row in query("https://query.wikidata.org/sparql", format="json", query=sparql)[
        "results"
    ]["bindings"]:
        yield row["name"]["value"], row["url"]["value"], "Kultur"


def safe_site(url):
    p = urlsplit(url)
    return (
        p.scheme in ("http", "https")
        and bool(re.fullmatch(r"[a-z0-9][a-z0-9.-]+\.[a-z]{2,}", p.netloc))
        and not re.search("eventbrite|instagram|facebook|tickets\\.de", p.netloc)
    )


def refresh(directory, cities, now):
    main = dict(name="Frankfurt am Main", center=[50.1167, 8.68333])
    other = [c for c in cities if c["kind"] != "city16601"]
    tick = now.toordinal() * 24 + now.hour
    for city in [main] + ([other[tick % len(other)]] if other else []):
        name = city["name"]
        group = directory.setdefault(name, dict(center=city["center"], feeds={}))
        for label, provider in [("OpenStreetMap", osm), ("Wikidata", wiki)]:
            previous = group["feeds"].get(label, {})
            if previous.get("day") == now.date().isoformat():
                continue
            try:
                entries = []
                for title, url, tag in provider(city["center"]):
                    if not safe_site(url):
                        continue
                    p = urlsplit(url)
                    entries.append(
                        dict(
                            name=title[:110],
                            url="https://" + p.netloc + (p.path or "/"),
                            tag=tag,
                        )
                    )
                if entries:
                    group["feeds"][label] = dict(
                        day=now.date().isoformat(), entries=entries
                    )
                    print(label, name, len(entries))
            except Exception as exc:
                print("Directory fallback", label, str(exc)[:70])
        mapping = {
            row["url"]: row
            for feed in group["feeds"].values()
            for row in feed["entries"]
        }
        rows = list(mapping.values())
        if not rows:
            continue
        try:
            from enrich import encoder

            embed = encoder()
            q = embed(
                [
                    "Musikclub DJs Techno Nachtclub Live Musik Konzert Bühne Kulturzentrum"
                ]
            )[0]
            for i in range(0, len(rows), 24):
                batch = rows[i : i + 24]
                for r, score in zip(
                    batch, embed([r["name"] + " " + r["tag"] for r in batch]) @ q
                ):
                    r["score"] = round(float(score), 3)
        except Exception as exc:
            print("Directory ranking fallback", str(exc)[:70])
        rows.sort(key=lambda r: -r.get("score", 0))
        start = tick * 7 % len(rows)
        chosen = (
            rows[:2]
            + (rows + rows)[start : start + 7]
            + [r for r in rows if r["url"].rstrip("/") == "https://kvfm.de"]
        )
        for url in dict.fromkeys(r["url"] for r in chosen):
            key = "open" + hashlib.sha256(url.encode()).hexdigest()[:14]
            yield dict(
                kind=key,
                channel=key,
                homepage=url,
                name=mapping[url]["name"],
                address=name + " · Region",
                center=city["center"],
            )
