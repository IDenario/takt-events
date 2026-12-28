import re
from datetime import datetime
from urllib.parse import urljoin


def frankfurt(src, soup, tz, genre, txt):
    gib = src["kind"] == "gibson"
    months = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
    for row in soup.select(".event-content-area" if gib else "a[href^='/events/'][id]"):
        get = lambda css: txt(row.select_one(css))
        if gib:
            link = row.select_one('a[rel="bookmark"]')
            date = re.search(r"(\d+)\. (\w+) (\d{4})", get(".candy-event-day"))
            hour = re.search(r"\d{1,2}:\d{2}", get(".candy-event-start-time"))
            if not (link and date and hour and date[2] in months):
                continue
            d = f"{date[1]}.{months.index(date[2])+1}.{date[3][-2:]}"
            venue = src["name"]
            address = src["address"]
            title = txt(link)
            info = " · ".join(
                txt(r) for r in row.select("tr") if "line up" in txt(r).lower()
            )
            tag = "Club"
        else:
            link = row
            venue = get(".eventitem-venue")
            address = get(".eventitem-address")
            if "Frankfurt" not in address or not venue:
                continue
            d = get(".datum").split(",")[-1].replace(" ", "")
            hour = re.search(r"\d{1,2}:\d{2}", get(".beginn"))
            title = get(".eventlistitemheading")
            info = get(".eventlistitemsubheading")
            tag = get(".rubrik")
        if not title or not hour:
            continue
        try:
            start = datetime.strptime(d + " " + hour[0], "%d.%m.%y %H:%M").replace(
                tzinfo=tz
            )
        except ValueError:
            continue
        url = urljoin(src["url"], link["href"])
        g = genre(title + " " + info)
        yield dict(
            title=title,
            start=start.isoformat(),
            venue=venue,
            address=address,
            url=url,
            ref=(url + start.date().isoformat()) if gib else link.get("id") or url,
            info=info[:350],
            tags=tag,
            genre=tag if g == "Weitere" and tag else g,
            center=[50.1167, 8.68333],
            cancelled=bool(re.search("abgesagt|cancelled|fällt aus", txt(row), re.I)),
            _raw=title + " " + info,
        )
