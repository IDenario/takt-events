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


def mtw(src, soup, now, txt):
    from scan import external
    from urllib.parse import urlsplit
    from datetime import timedelta

    for row in soup.select(".event-grid .item"):
        link = row.select_one("h2 a[href]")
        stamp = re.search(
            r"(Mo|Di|Mi|Do|Fr|Sa|So)\.*\s*(\d{1,2})\.(\d{1,2})",
            txt(row.select_one(".date")),
        )
        if not link or not stamp:
            continue
        url = urljoin(src["url"], link["href"])
        if urlsplit(url).netloc not in ("www.mtwclub.de", "mtwclub.de"):
            continue
        for year in (now.year, now.year + 1):
            try:
                date = datetime(year, int(stamp[3]), int(stamp[2]), tzinfo=now.tzinfo)
            except ValueError:
                continue
            if "Mo Di Mi Do Fr Sa So".split()[date.weekday()] == stamp[
                1
            ] and now.date() <= date.date() <= now.date() + timedelta(days=365):
                break
        else:
            continue
        content = None
        try:
            content = external(url).select_one(".entry-content")
        except Exception as exc:
            print("MTW detail unavailable", exc)
        raw = txt(content) if content else ""
        hour = re.search(
            r"(?:Beginn|Start|Einlass)\s*:?\s*([01]?\d|2[0-3]):([0-5]\d)", raw, re.I
        )
        ticket = content and content.select_one('a[href^="https://shop.weeztix.com/"]')
        # End-of-day sorting sentinel when only the calendar date is known.
        start = (
            date.replace(hour=int(hour[1]), minute=int(hour[2]))
            if hour
            else date.replace(hour=23, minute=59)
        )
        yield dict(
            title=txt(link),
            start=start.isoformat(),
            dateOnly=not hour,
            doors=bool(hour and hour[0].lower().startswith("einlass")),
            url=url,
            origin=src["url"],
            ref=url + date.date().isoformat(),
            ticket=ticket["href"] if ticket else None,
            center=[50.116, 8.74],
            genre="Club",
            tags="Club",
            info="",
            cancelled="abgesagt" in txt(link).lower(),
            _raw=raw[:1500],
        )
