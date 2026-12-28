import re

# Specific dance styles before the broader music labels.
STYLES = [
    ("EDM", r"edm|electronic dance music|big[ -]?room(?: house)?"),
    (
        "Electronic",
        r"(?:hard|deep|dark|acid|minimal|industrial|dub|melodic|peak[ -]?time|hypnotic|detroit|psy)?[ -]?techno(?:party|nacht|rave)?|(?:hard|french|tribe|hardcore)?tekk(?:no)?|tekno|hardtek|frenchtek|schranz|(?:deep|tech|progressive|acid|afro|minimal|funky|disco|bass|melodic|soulful|future|slap|chicago)[ -]?house|house(?!\s+of\b)|(?:psy|goa|hard|progressive|uplifting)?trance|goa|psytrance|electro(?:nic(?:a)?|clash|pop)?(?!\s+dance music)|elektro|elektronik|elektronische[rmn]? (?:musik|sounds|beats)|drum\s*(?:and|['’]?n['’]?|&)\s*bass|d\s*(?:n|&)\s*b|dubstep|breakbeats?|breakcore|hardstyle|rawstyle|gabber|hardgroove|hard dance|hardcore techno|speedcore|rave|uk garage|idm|ebm|synthwave|ambient|downtempo|bass music",
    ),
    ("Hip-Hop", r"hip[ -]?hop|(?:deutsch|gangsta|battle)?rap|trap"),
    ("Metal", r"(?:black|heavy|death|thrash|power|nu)?metal(?:core)?|deathcore"),
    ("Punk", r"punk(?:rock)?"),
    ("Jazz", r"jazz"),
    ("Reggae", r"reggae|dancehall"),
    ("Indie", r"indie(?:rock|pop)?"),
    ("Rock", r"(?:hard|classic|alternative|prog)?rock"),
    ("Pop", r"pop|synthpop|k-pop"),
    ("R&B", r"r(?:n|&)b|rhythm and blues"),
    ("Schlager", r"schlager|schlagerparty"),
    ("Blues", r"blues"),
    ("Latin", r"reggaeton|bachata|salsa|latin"),
    ("Soul", r"soul|funk"),
    ("Klassik", r"klassik|sinfoniekonzert|kammermusik"),
    ("Literatur", r"lesung|literatur|autorenlesung"),
]
RULES = [
    (name, re.compile(r"(?<!\w)(?:" + pattern + r")(?!\w)", re.I))
    for name, pattern in STYLES
]


def genre(text):
    return next((name for name, rule in RULES if rule.search(text)), "Weitere")


def category(event):
    ai = event.get("ai") or {}
    base = event["genre"]
    if base in {
        "Sport",
        "Theater",
        "Comedy",
        "Literatur",
        "Kunst",
        "Vortrag",
        "Medien",
        "Live Podcast",
    }:
        return base
    if base == "Lesung":
        return "Literatur"
    evidence = " ".join(event.get(k) or "" for k in ("title", "tags", "info"))
    evidence += " " + (ai.get("description") or "")
    if base == "EDM" or ai.get("genre") == "EDM":
        return "EDM"
    style = genre(evidence)
    if style in {"EDM", "Electronic"}:
        return style
    if style != "Weitere" and base in {
        "Weitere",
        "Konzert",
        "Club",
        "Disco",
        "Party",
        "Sonstige",
        "Andere",
        "Elektronik",
    }:
        return style
    if re.search(r"\w+bass\b|house of\b|\w+house\b", evidence, re.I) and (
        base == "Elektronik" or ai.get("genre") == "House"
    ):
        return "Konzert"
    label = ai.get("genre") or base
    if label in {"Weitere", "Andere", "Sonstige"}:
        return "Sonstige"
    if label in {"Disco", "Party", "Club"}:
        return "Club & Party"
    normalized = genre(label)
    return normalized if normalized != "Weitere" else label
