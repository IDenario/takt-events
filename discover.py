import json, httpx, re, math
from pathlib import Path
from urllib.parse import urlsplit


def discover():
    file = Path("venues.json")
    venues = json.loads(file.read_text())
    seen = {urlsplit(x["url"]).netloc.removeprefix("www.") for x in venues}
    q = '[out:json][timeout:50];nwr(around:100000,50.1112,8.6831)["amenity"~"^(nightclub|music_venue|arts_centre|events_venue|theatre|concert_hall)$"]["website"]["name"];out center;'
    result = (
        httpx.get(
            "https://overpass-api.de/api/interpreter",
            headers={
                "User-Agent": "TaktEvents/1.0 (+https://github.com/IDenario/takt-events)"
            },
            params={"data": q},
            timeout=65,
        )
        .raise_for_status()
        .json()
    )
    for m in result["elements"]:
        t = m["tags"]
        p = urlsplit(t["website"])
        pt = m.get("center", m)
        host = p.netloc.removeprefix("www.")
        if (
            not re.fullmatch("[a-z0-9.-]+[.][a-z]+", host)
            or host in seen
            or host in ["facebook.com", "instagram.com"]
        ):
            continue
        seen.add(host)
        venues.append(
            dict(
                name=t["name"],
                city=t.get("addr:city", "Rhein-Main"),
                center=[pt["lat"], pt["lon"]],
                url="https://" + p.netloc + (p.path or "/"),
                kind=t["amenity"],
            )
        )
    file.write_text(json.dumps(venues, ensure_ascii=False, indent=1))
    print(len(venues))


if __name__ == "__main__":
    discover()
