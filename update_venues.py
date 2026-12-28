from scan import direct, collect
from pathlib import Path
from datetime import datetime
import json, os, re
from zoneinfo import ZoneInfo

now = datetime.now(ZoneInfo("Europe/Berlin"))
file = Path("automatic.json")
records = (
    {
        e["key"]: e
        for e in json.loads(file.read_text())
        if e["start"][:10] >= now.date().isoformat()
    }
    if file.exists()
    else {}
)
for e in direct():
    records[e["key"]] = e
if os.getenv("FULL_SCAN"):
    venues = json.loads(Path("venues.json").read_text())
    for v, rows, _ in collect(venues):
        for e in rows:
            if e["start"][:10] < now.date().isoformat():
                continue
            if not all(
                isinstance(e.get(k), str) and e[k].strip()
                for k in ("title", "venue", "address", "genre")
            ) or not re.fullmatch(r"https://[a-zA-Z0-9.-]+/\S*", e["url"]):
                continue
            e["key"] = e.pop("id")
            records[e["key"]] = e
file.write_text(json.dumps(list(records.values()), ensure_ascii=False, indent=1))
print(len(records))
