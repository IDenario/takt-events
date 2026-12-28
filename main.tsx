import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Settings,
  Sparkles,
  Moon,
  Sun,
  Heart,
  CalendarDays,
  Map,
  Radio,
  Search,
  SlidersHorizontal,
  X,
  Share2,
  ArrowUpRight,
  MapPin,
  AudioLines,
} from "lucide-react";
import districts from "./districts.json";
import "./style.css";
type Point = [number, number];
type Item = {
  origin?: string;
  artists?: string[];
  listen?: Record<string, string>;
  channel?: string;
  source: string;
  center?: Point;
  id: string;
  title: string;
  start: string;
  genre: string;
  category?: string;
  venue: string;
  address: string;
  geo?: Point;
  info: string;
  tags?: string;
  price?: number;
  ticket?: string;
  url: string;
  cancelled?: boolean;
  doors?: boolean;
  dateOnly?: boolean;
  changed?: string;
  unconfirmed?: boolean;
  ai?: { rank?: number; genre?: string; description?: string; lineup?: string };
};
type VenueLink = { name: string; url: string; score?: number };
type Feed = {
  directory?: Record<
    string,
    {
      center: Point;
      feeds: Record<string, { day: string; entries: VenueLink[] }>;
    }
  >;
  events: Item[];
  updated: string;
  failed: string[];
};
const day = (e: Item) => e.start.slice(0, 10),
  type = (e: Item) => e.category || e.ai?.genre || e.genre;
const fmt = (s: string, opts: Intl.DateTimeFormatOptions) =>
  new Date(s + "T12:00").toLocaleDateString("de-DE", opts);
const money = (e: Item) =>
  e.price == null
    ? "Preis offen"
    : e.price === 0
      ? "Gratis"
      : "ab " + e.price.toLocaleString("de-DE") + " €";
const status = (e: Item) =>
  e.cancelled
    ? "Abgesagt"
    : e.unconfirmed
      ? "Termin prüfen"
      : e.changed
        ? "Geändert"
        : "";
const time = (e: Item) => e.dateOnly ? "Uhrzeit offen" : (e.doors ? "Einlass " : "") + e.start.slice(11, 16);
const colors = [
  "#c0abff",
  "#ff9976",
  "#cbf85e",
  "#ffadda",
  "#81ddd5",
  "#ffcf69",
];
function Art({ e }: { e: Item }) {
  const n = parseInt(e.id.slice(0, 4), 16);
  return (
    <div className="art mb-4 p-4" style={{ background: colors[n % 6] }}>
      {Array.from({ length: 14 }, (_, i) => (
        <i
          key={i}
          style={{
            transform:
              "translateX(" +
              -i * 4 +
              "px) rotate(" +
              i * ((n % 9) + 2) +
              "deg) scale(" +
              (1 - i * 0.061) +
              ")",
            borderRadius: (n % 3) * 20 + "%",
          }}
        />
      ))}
      <b className="text-sm uppercase">
        {fmt(day(e), { weekday: "short", month: "short" })}
      </b>
      <div className="text-6xl font-black tracking-tighter">
        {day(e).slice(-2)}
      </div>
    </div>
  );
}
function Calendar({
  items,
  date,
  set,
}: {
  items: Item[];
  date: string;
  set: (s: string) => void;
}) {
  const [m, month] = state(
    new Date((date || day(items[0])).slice(0, 7) + "-01T12:00"),
  );
  const y = m.getFullYear(),
    i = m.getMonth();
  return (
    <section className="p-3 mb-4">
      <div className="flex items-center justify-between">
        <button onClick={() => month(new Date(y, i - 1, 1))}>←</button>
        <b>{m.toLocaleString("de-DE", { month: "long", year: "numeric" })}</b>
        <button onClick={() => month(new Date(y, i + 1, 1))}>→</button>
      </div>
      <div className="grid grid-cols-7 text-center gap-1 mt-2">
        {"Mo Di Mi Do Fr Sa So".split(" ").map((d) => (
          <small key={d}>{d}</small>
        ))}
        {Array.from({ length: new Date(y, i + 1, 0).getDate() }, (_, j) => {
          const s = [
              y,
              String(i + 1).padStart(2, "0"),
              String(j + 1).padStart(2, "0"),
            ].join("-"),
            count = items.filter((e) => day(e) === s).length;
          return (
            <button
              key={s}
              disabled={!count}
              style={{
                gridColumnStart: j ? undefined : ((m.getDay() + 6) % 7) + 1,
              }}
              className={
                "p-0 flex-col gap-0 " +
                (s === date ? "active" : !count ? "opacity-35" : "")
              }
              onClick={() => set(s === date ? "" : s)}
            >
              {j + 1}
              <span className="text-xs">
                {count ? "•".repeat(Math.min(3, count)) : ""}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
function Berlin({ items, pick }: { items: Item[]; pick: (v: string) => void }) {
  const places = items.filter(
    (e, i) => e.geo && items.findIndex((v) => v.venue === e.venue) === i,
  );
  const x = (a: number) => (a - 13.29) * 1550,
    y = (b: number) => (52.568 - b) * 2500;
  return (
    <section className="p-4 mb-4">
      <svg
        viewBox="0 0 320 260"
        className="max-h-96 w-full rounded-xl bg-[#252331]"
      >
        {districts.map((d, i) => (
          <polygon
            key={i}
            points={d.map(([a, b]) => x(a) + "," + y(b)).join(" ")}
            stroke="#9e8dde"
            fill="#40395a"
          />
        ))}
        {places.map((e) => (
          <g
            key={e.id}
            onClick={() => pick(e.venue)}
            className="cursor-pointer"
            transform={"translate(" + x(e.geo![1]) + " " + y(e.geo![0]) + ")"}
            fill="#ceff61"
          >
            <circle r="8" />
            <text x="13" y="5" fontSize="13" fontWeight="bold">
              {e.venue}
            </text>
          </g>
        ))}
      </svg>
      <div className="flex gap-2 my-3 flex-wrap">
        {places.map((e) => (
          <button key={e.id} onClick={() => pick(e.venue)}>
            {e.venue}
          </button>
        ))}
      </div>
      <small>
        Berlin · Bezirksgrenzen nach{" "}
        <a href="https://github.com/funkeinteraktiv/Berlin-Geodaten">
          Morgenpost / m-hoerz / Amt für Statistik Berlin-Brandenburg (CC BY)
        </a>
        . Nur Orte mit Koordinaten.
      </small>
    </section>
  );
}
const period = (a: Item) =>
  +a.start.slice(11, 13) >= 6 && +a.start.slice(11, 13) < 18
    ? "Daytime"
    : "Night";
const normalize = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFKD")
    .replace(/\p{M}/gu, "")
    .replace(/ß/g, "ss")
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .trim();
function matches(a: Item, name: string) {
  const needle = normalize(name).replace(/^dj /, "");
  return [a.artists?.join(" · "), a.ai?.lineup, a.info, a.title].some(
    (t) => t && normalize(t).includes(needle),
  );
}
// @ts-ignore Vite raw import
import placesText from "./places.txt?raw";
const places = (placesText as string)
  .split("\n")
  .filter((x) => !x.startsWith("Agentur für Arbeit "));
const portals = [
  [
    "Eventbrite Frankfurt",
    "https://www.eventbrite.de/d/germany--frankfurt-am-main/events/",
  ],

  ["Robert Johnson · Offenbach", "https://www.robert-johnson.de/#events"],
  ["Jahrhunderthalle", "https://www.jahrhunderthalle.de/programm"],
  ["Mousonturm", "https://www.mousonturm.de/"],
  ["Velvet Club", "https://www.velvet-ffm.de/"],
];

function App() {
  const [web, setWeb] = state("Clubs Konzerte Partys");
  const [ebOnly, setEbOnly] = state(false);
  const isEB = (a: Item) =>
    a.source === "eventbrite" || !!a.ticket?.includes("eventbrite.");

  const [place, selectPlace] = state(
      (localStorage.place?.replace(/^Agentur für Arbeit /, "") ||
        (localStorage.allPlaces ? "" : undefined)) ??
        "Frankfurt am Main · 60311|50.1112|8.6831",
    ),
    [editing, edit] = state(false),
    [term, enter] = state("");
  const point = (row: string): Point | undefined =>
    row ? [+row.split("|")[1], +row.split("|")[2]] : undefined;
  function choose(row: string) {
    reset();
    localStorage.allPlaces = row ? "" : "yes";
    selectPlace(row);
    localStorage.place = row;
    loc(point(row));
    radius(row ? "25" : "");
    edit(!!row);
    enter("");
    msg("");
  }

  const [dj, searchDJ] = state(""),
    [sort, order] = state("Datum"),
    [slot, when] = state("");

  const [feed, load] = state<Feed>(),
    [error, fail] = state(false),
    [mode, view] = state(0),
    [filters, toggle] = state(false),
    [q, query] = state(""),
    [date, setDate] = state(""),
    [genre, setGenre] = state(""),
    [venue, setVenue] = state(""),
    [price, max] = state(""),
    [rad, radius] = state(place ? localStorage.range || "25" : ""),
    [pos, loc] = state<Point | undefined>(point(place)),
    [note, msg] = state(""),
    [id, open] = state(location.hash.slice(1)),
    [light, theme] = state(localStorage.theme === "light"),
    [fav, save] = state<string[]>(JSON.parse(localStorage.fav || "[]"));
  useEffect(() => {
    if (place) localStorage.range = rad;
  }, [rad, place]);
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    document.documentElement.classList.toggle("light", light);
    localStorage.theme = light ? "light" : "dark";
  }, [light]);
  useEffect(() => {
    const refresh = () =>
      fetch("./events.json", { cache: "no-store" })
        .then((r) => r.json())
        .then((f) => {
          if (!f.events?.length) throw Error();
          load(f);
          fail(false);
        })
        .catch(() => fail(true));
    refresh();
    const t = setInterval(refresh, 3600000);
    window.onhashchange = () => open(location.hash.slice(1));
    return () => clearInterval(t);
  }, []);
  const [picked, pick] = state<string[]>(
    JSON.parse(localStorage.channels || "[]"),
  );
  const all = feed?.events || [];
  function near(a: Item) {
    return (
      !!pos &&
      !!a.center &&
      Math.hypot((pos[0] - a.center[0]) * 111, (pos[1] - a.center[1]) * 70) <=
        +(rad || 25)
    );
  }
  function enabled(a: Item) {
    return (
      picked.includes(a.channel!) ||
      ((a.source === "city16601" ||
        a.source.startsWith("venue") ||
        a.source.startsWith("site")) &&
        ["konzert", "disco", "Programm"].includes(a.tags || "") &&
        !picked.includes("-" + a.channel))
    );
  }
  const candidates = all
    .filter((a) => a.channel && near(a))
    .sort((a, b) => (b.ai?.rank ?? -1) - (a.ai?.rank ?? -1))
    .filter((a, i, r) => r.findIndex((x) => x.channel === a.channel) === i);
  const [hidden, hide] = state<string[]>(
    JSON.parse(localStorage.hiddenVenues || "[]"),
  );
  const frankfurt =
    !!pos &&
    Math.hypot((pos[0] - 50.1167) * 111, (pos[1] - 8.68333) * 70) <=
      +(rad || 25);
  const direct = all.filter((a) =>
    ["zoom", "batsch", "gibson", "west", "tip"].includes(a.source),
  );
  const clubs = [...new Set(direct.map((a) => a.venue))].sort();
  const items = all.filter(
      (a) => (!a.channel || enabled(a)) && !hidden.includes(a.venue),
    ),
    e = all.find((a) => a.id === id);
  useEffect(() => {
    if (e) dialog.current?.showModal();
    else dialog.current?.close();
  }, [e]);
  function love(a: Item) {
    const next = fav.includes(a.id)
      ? fav.filter((x) => x !== a.id)
      : [...fav, a.id];
    save(next);
    localStorage.fav = JSON.stringify(next);
  }
  function reset() {
    setEbOnly(false);
    searchDJ("");
    when("");
    order("Datum");
    setDate("");
    setGenre("");
    setVenue("");
    max("");
    if (!place) radius("");
    query("");
    msg("");
  }
  function distance(a: Item) {
    if (!pos || !a.geo) return Infinity;
    return Math.hypot((pos[0] - a.geo[0]) * 111.2, (pos[1] - a.geo[1]) * 67.7);
  }
  const city = place
    ? place.split(" · ")[0]
    : pos && rad
      ? "deiner Nähe"
      : "allen Städten";
  useEffect(() => {
    document.title =
      "Takt – " +
      ["Events", "Kalender", "Karte", "Favoriten"][mode] +
      " in " +
      city;
  }, [city, mode]);
  const local = items.filter(
    (a) => !rad || (a.center ? near(a) : distance(a) <= +rad),
  );
  const area = Object.values(feed?.directory || {}).filter(
    (a) =>
      pos &&
      Math.hypot((pos[0] - a.center[0]) * 111, (pos[1] - a.center[1]) * 70) <=
        +(rad || 25),
  );
  const venueLinks = area
    .flatMap((a) => Object.values(a.feeds).flatMap((f) => f.entries))
    .filter((v, i, rows) => rows.findIndex((x) => x.url === v.url) === i);
  const counts = new globalThis.Map<string, number>();
  for (const a of local)
    if (a.origin) counts.set(a.origin, (counts.get(a.origin) || 0) + 1);
  venueLinks.sort(
    (a, b) =>
      (counts.get(b.url) || 0) - (counts.get(a.url) || 0) ||
      (b.score || 0) - (a.score || 0),
  );
  const chosen = local.filter(
    (a) =>
      (!ebOnly || isEB(a)) &&
      (!slot || slot === period(a)) &&
      matches(a, dj) &&
      (mode !== 3 || fav.includes(a.id)) &&
      (!genre || genre === type(a)) &&
      (!venue || a.venue === venue) &&
      (!price || (a.price != null && a.price <= +price)) &&
      [
        a.title,
        a.artists?.join(" "),
        a.ai?.genre,
        a.genre,
        a.ai?.description,
        a.venue,
        a.info,
        a.tags,
        type(a),
        a.address,
      ]
        .join(" ")
        .toLowerCase()
        .includes(q.trim().toLowerCase()),
  );
  const list = chosen
    .filter((a) => !date || day(a) === date)
    .sort((a, b) => {
      const group = (e: Item) =>
        sort === "Genre"
          ? type(e)
          : sort === "Datum"
            ? ""
            : period(e) === sort
              ? "0"
              : "1";
      return (
        group(a).localeCompare(group(b), "de") || a.start.localeCompare(b.start)
      );
    });
  const heart = (a: Item) => (
    <button
      aria-label="Favorit"
      aria-pressed={fav.includes(a.id)}
      onClick={() => love(a)}
    >
      <Heart size={20} fill={fav.includes(a.id) ? "#fe6c83" : "none"} />
    </button>
  );
  async function share(a: Item) {
    try {
      if (navigator.share)
        await navigator.share({ title: a.title, url: location.href });
      else {
        await navigator.clipboard.writeText(location.href);
        msg("Link kopiert");
      }
    } catch {
      msg("Link zum Kopieren: " + location.href);
    }
  }
  return (
    <>
      <header className="flex justify-between items-center">
        <div className="flex items-center gap-2 text-3xl tracking-tighter font-black">
          <AudioLines className="active rounded-xl p-1" size={38} />
          takt
        </div>
        <div className="flex gap-2">
          <button aria-expanded={editing} onClick={() => edit(!editing)}>
            <Settings size={19} />
            Einstellungen
          </button>
          <button aria-label="Farbschema" onClick={() => theme(!light)}>
            {light ? <Moon /> : <Sun />}
          </button>
        </div>
      </header>
      <button
        className="active w-full mt-4"
        aria-expanded={editing}
        onClick={() => edit(!editing)}
      >
        <Sparkles size={20} />
        {editing ? "Quellensuche schließen" : "KI-Quellensuche öffnen"}
      </button>
      <div className="flex items-center justify-center gap-1 mt-2 text-sm">
        <MapPin size={15} />
        {place ? place.split("|")[0] : pos && rad ? "GPS" : "Alle Städte"}
        {place
          ? " · " +
            (candidates.length + (frankfurt ? clubs.length : 0)) +
            " Quellen"
          : ""}
      </div>
      {editing && (
        <section className="p-4 mt-4 grid gap-2">
          <div className="flex justify-between items-center">
            <b>Stadt & Quellen</b>
            <button onClick={() => edit(false)}>Fertig</button>
          </div>
          <label>
            Stadt oder PLZ in Deutschland
            <input
              placeholder="Stadt oder Postleitzahl"
              value={term}
              onChange={(v) => enter(v.target.value)}
            />
          </label>
          {term.trim().length >= 2 &&
            places
              .filter((row) =>
                row
                  .split("|")[0]
                  .toLowerCase()
                  .includes(term.trim().toLowerCase()),
              )
              .slice(0, 8)
              .map((row) => (
                <button key={row} onClick={() => choose(row)}>
                  {row.split("|")[0]}
                </button>
              ))}
          <small>
            Regionalquellen nach Entfernung zur Stadtmitte, nicht zum einzelnen
            Club. Daten von <a href="https://www.geonames.org/">GeoNames</a> (CC
            BY 4.0).
          </small>
          {place && (
            <>
              <h2>Automatische Ortssuche</h2>
              <p>
                Ohne Anmeldung · Takt sucht in offenen Verzeichnissen nach
                Spielstätten und prüft ihre Programme schrittweise.
              </p>
              {venueLinks.length ? (
                <details>
                  <summary className="cursor-pointer font-bold">
                    {venueLinks.length} Webseiten · {counts.size} mit
                    importierten Terminen
                  </summary>
                  <div className="max-h-72 overflow-auto">
                    {venueLinks.map((v) => (
                      <div key={v.url} className="py-2">
                        <a href={v.url} target="_blank" rel="noreferrer">
                          {v.name} ↗
                        </a>
                        <br />
                        <small>
                          {counts.has(v.url)
                            ? counts.get(v.url) + " Termine im Feed"
                            : "Noch keine Termine übernommen"}
                        </small>
                      </div>
                    ))}
                  </div>
                </details>
              ) : (
                <small>
                  Für diesen Umkreis liegen noch keine Verzeichnistreffer vor.
                </small>
              )}
              <small>
                ©{" "}
                <a href="https://www.openstreetmap.org/copyright">
                  OpenStreetMap-Mitwirkende (ODbL)
                </a>{" "}
                · <a href="https://www.wikidata.org/">Wikidata (CC0)</a>
              </small>
              <h2>Freie Websuche</h2>
              <label>
                Suchbegriffe
                <input value={web} onChange={(v) => setWeb(v.target.value)} />
              </label>
              <a
                className="btn"
                target="_blank"
                rel="noreferrer"
                href={
                  "https://www.google.com/search?q=" +
                  encodeURIComponent(city + " " + web)
                }
              >
                Auf Google suchen ↗
              </a>
              <small>
                Google öffnet sich separat. Ergänzend sucht Takt stündlich mit
                Tavily für Frankfurt und wechselnde Städte, soweit das
                Gratislimit reicht. Die Eingabe oben gilt nur für Google.
              </small>
              <button
                className={ebOnly ? "active" : ""}
                onClick={() => {
                  reset();
                  setEbOnly(!ebOnly);
                  view(0);
                  edit(false);
                }}
              >
                {ebOnly ? "Alle Quellen anzeigen" : "Nur Eventbrite zeigen"} ·{" "}
                {local.filter(isEB).length}
              </button>
              <small>
                Eventbrite über datierte Suchtreffer. Bitte Uhrzeit und
                Verfügbarkeit beim Anbieter prüfen.
              </small>
              {frankfurt && (
                <>
                  <h2>Automatische Quellensuche</h2>
                  <p>
                    Die KI bewertet Spielstätten aus regionalen Verzeichnissen.
                    Takt prüft deren Kalender und Webseiten auf Termine. Neue
                    Treffer landen im regionalen Feed oder unten in der
                    Quellenauswahl.
                  </p>
                  <small>
                    {
                      all
                        .filter(
                          (a) =>
                            a.source.startsWith("venue") ||
                            a.source.startsWith("site"),
                        )
                        .filter(near).length
                    }{" "}
                    Termine aus automatisch gefundenen Kalendern im Umkreis
                  </small>
                  <h2>Frankfurt · Direktlinks</h2>
                  <small>
                    Öffnet externe Programme ohne automatischen Import.
                  </small>
                  <div className="flex flex-wrap gap-2">
                    {portals.map(([name, url]) => (
                      <a
                        key={url}
                        href={url}
                        target="_blank"
                        rel="noreferrer"
                        className="btn"
                      >
                        {name} ↗
                      </a>
                    ))}
                  </div>
                  <h2 className="mt-4">Clubs & Spielstätten</h2>
                  <small>
                    Automatisch aus den Programmen von Batschkapp, ZOOM und
                    Gibson sowie Tanzhaus West und Frankfurt-Tipp. Je nach
                    Kalender ist nur ein Teil der Termine verfügbar.
                  </small>
                  {clubs.map((v) => {
                    const rows = direct.filter((a) => a.venue === v);
                    const off = hidden.includes(v);
                    return (
                      <div
                        key={v}
                        className="flex gap-2 justify-between items-center"
                      >
                        <div>
                          <b>{v}</b>
                          <br />
                          <small>
                            {rows.length} Termine ·{" "}
                            {rows[0].source === "batsch"
                              ? "Batschkapp"
                              : rows[0].source === "zoom"
                                ? "ZOOM"
                                : rows[0].source === "west"
                                  ? "Tanzhaus West"
                                  : rows[0].source === "tip"
                                    ? "Frankfurt-Tipp"
                                    : "Gibson"}
                          </small>
                        </div>
                        <button
                          aria-pressed={!off}
                          onClick={() => {
                            const next = off
                              ? hidden.filter((x) => x !== v)
                              : [...hidden, v];
                            hide(next);
                            localStorage.hiddenVenues = JSON.stringify(next);
                            setVenue("");
                          }}
                        >
                          {off ? "+ Hinzufügen" : "Entfernen"}
                        </button>
                      </div>
                    );
                  })}
                </>
              )}
              <h2>KI-Quellensuche</h2>
              <small>
                {place.split("|")[0]} · {rad} km · {candidates.length} Quellen
                über Was geht?{" "}
                {candidates.some((a) => a.ai?.rank != null)
                  ? "· KI sortiert nach Club- und Musikbezug"
                  : "· ohne KI-Ranking"}
              </small>
              {candidates.length === 0 && (
                <p>Keine Regionalquelle gefunden. Vergrößere den Suchradius.</p>
              )}
              <div className="max-h-72 overflow-auto">
                {candidates.map((a) => (
                  <div
                    key={a.channel}
                    className="flex items-center justify-between gap-2 py-2"
                  >
                    <div>
                      <a
                        href={
                          "https://www.wasgehtapp.de/location.php?id=" +
                          a.channel
                        }
                        target="_blank"
                        rel="noreferrer"
                      >
                        {a.venue}
                      </a>
                      <br />
                      <small>
                        {a.address} · {a.title}
                      </small>
                    </div>
                    <button
                      onClick={() => {
                        const next = [
                          ...picked.filter(
                            (x) => x !== a.channel && x !== "-" + a.channel,
                          ),
                          enabled(a) ? "-" + a.channel : a.channel!,
                        ];
                        pick(next);
                        localStorage.channels = JSON.stringify(next);
                      }}
                    >
                      {enabled(a) ? "Entfernen" : "+ Hinzufügen"}
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}
          <button onClick={() => choose("")}>Standort zurücksetzen</button>
        </section>
      )}
      {place && (
        <label className="block mt-3">
          Suchradius
          <select value={rad} onChange={(v) => radius(v.target.value)}>
            {[1, 3, 5, 10, 25, 50, 100, 250, 500, 1000].map((n) => (
              <option key={n} value={n}>
                {n} km
              </option>
            ))}
          </select>
        </label>
      )}
      <h1 className="break-words text-[clamp(34px,7vw,64px)] leading-none my-7 font-black tracking-[-.06em]">
        {["Events", "Kalender", "Veranstaltungsorte", "Favoriten"][mode]}
        {" in " + city}
      </h1>
      <div className="flex gap-2 mb-3">
        <div className="grow relative min-w-0">
          <Search className="absolute left-3 top-3" size={20} />
          <input
            className="pl-10 w-full"
            type="search"
            placeholder="Acts, Genres, Orte …"
            value={q}
            onChange={(v) => query(v.target.value)}
          />
        </div>
        <button
          className={filters ? "active" : ""}
          onClick={() => toggle(!filters)}
        >
          <SlidersHorizontal size={18} />
          Filter
        </button>
      </div>
      <div className="grid grid-cols-2 gap-2 mb-4">
        <label className="col-span-2">
          DJ-Suche · KI-Line-ups und Programm
          <input
            placeholder="DJ-Name eingeben"
            value={dj}
            onChange={(v) => searchDJ(v.target.value)}
          />
        </label>
        <label>
          Sortieren nach
          <select value={sort} onChange={(v) => order(v.target.value)}>
            <option>Datum</option>
            <option>Genre</option>
            <option value="Daytime">Daytime zuerst</option>
            <option value="Night">Night zuerst</option>
          </select>
        </label>
        <label>
          Tageszeit
          <select value={slot} onChange={(v) => when(v.target.value)}>
            <option value="">Alle Zeiten</option>
            <option value="Daytime">Daytime · 06–18</option>
            <option value="Night">Night · 18–06</option>
          </select>
        </label>
      </div>
      {filters && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-4">
          <label>
            Datum
            <input
              type="date"
              value={date}
              onChange={(v) => setDate(v.target.value)}
            />
          </label>
          <label>
            Genre
            <select value={genre} onChange={(v) => setGenre(v.target.value)}>
              <option value="">Alle</option>
              {[...new Set(local.map(type))].sort().map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </label>
          <label>
            Ort
            <select value={venue} onChange={(v) => setVenue(v.target.value)}>
              <option value="">Alle</option>
              {[...new Set(local.map((a) => a.venue))].map((g) => (
                <option key={g}>{g}</option>
              ))}
            </select>
          </label>
          <label>
            Bis €
            <input
              type="number"
              min="0"
              placeholder="Beliebig"
              value={price}
              onChange={(v) => max(v.target.value)}
            />
          </label>
          <label>
            Umkreis
            <select
              value={rad}
              onChange={(v) => {
                const r = v.target.value;
                if (!r && place) return choose("");
                if (!r || pos) return radius(r);
                msg("Standort wird ermittelt …");
                navigator.geolocation.getCurrentPosition(
                  (p) => {
                    loc([p.coords.latitude, p.coords.longitude]);
                    radius(r);
                    msg("");
                  },
                  () => msg("Standort nicht verfügbar"),
                  { timeout: 10000 },
                );
              }}
            >
              <option value="">Überall</option>
              {[1, 3, 5, 10, 25, 50, 100, 250, 500, 1000].map((n) => (
                <option value={n} key={n}>
                  {n} km
                </option>
              ))}
            </select>
          </label>
        </div>
      )}
      {note && !e && <p>{note}</p>}
      {mode === 1 && chosen.length > 0 && (
        <Calendar items={chosen} date={date} set={setDate} />
      )}
      {mode === 2 && (
        <>
          {list.some((a) => a.source === "zoom") && (
            <section className="p-4 mb-4">
              <a href="https://www.openstreetmap.org/?mlat=50.1207&mlon=8.75173#map=16/50.1207/8.75173">
                ZOOM Frankfurt auf OpenStreetMap öffnen ↗
              </a>
            </section>
          )}
          {list.some((a) => a.channel) && (
            <small>
              Regionalquellen ohne genaue Koordinaten erscheinen nur in der
              Liste.
            </small>
          )}
          {list.some((a) => a.geo && a.geo[0] > 52) && (
            <Berlin
              items={list.filter((a) => a.geo && a.geo[0] > 52)}
              pick={(v) => setVenue(venue === v ? "" : v)}
            />
          )}
        </>
      )}
      <div className="flex items-center gap-2 mb-4 flex-wrap">
        <b>{list.length} Events</b>
        <small>
          {date} {venue} {genre} {price && "≤ " + price + " €"}{" "}
          {rad && rad + " km"}
        </small>
        {(date ||
          venue ||
          genre ||
          price ||
          ebOnly ||
          (rad && !place) ||
          q ||
          dj ||
          slot ||
          sort !== "Datum") && <button onClick={reset}>Zurücksetzen</button>}
      </div>
      {error && (
        <p>
          Aktualisierung fehlgeschlagen.{" "}
          <button onClick={() => location.reload()}>Erneut laden</button>
        </p>
      )}
      {!!feed?.failed.length && (
        <p>Zuletzt gespeicherte Daten für {feed.failed.join(", ")}</p>
      )}
      {!feed && !error
        ? "Lade Termine …"
        : !list.length && (
            <p>
              {mode === 3
                ? "Markiere Events über das Herz oder prüfe deine Filter."
                : "Keine Treffer. Unter Einstellungen kannst du regionale Quellen hinzufügen."}
            </p>
          )}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {list.map((a) => (
          <article key={a.id}>
            <button onClick={() => (location.hash = a.id)}>
              <Art e={a} />
              <div className="px-4">
                <small>
                  {fmt(day(a), { dateStyle: "medium" })} · {period(a)}
                  <br />
                  {isEB(a) ? "Eventbrite · " : ""}
                  {status(a)} {time(a)} · {type(a)}
                  {a.ai?.genre ? " (KI)" : ""}
                </small>
                <h2 className="my-2">{a.title}</h2>
                {dj && (
                  <p className="mb-2 text-sm">
                    {[
                      a.artists?.join(" · "),
                      a.ai?.lineup,
                      a.info,
                      a.title,
                    ].find(
                      (t) =>
                        t &&
                        normalize(t).includes(
                          normalize(dj).replace(/^dj /, ""),
                        ),
                    )}
                  </p>
                )}
                <div className="flex items-center gap-1 muted">
                  <MapPin size={14} />
                  {a.venue} · {money(a)}
                </div>
              </div>
            </button>
            <div className="absolute top-3 right-3">{heart(a)}</div>
          </article>
        ))}
      </div>
      <footer className="mt-7 muted">
        Datenstand {feed && new Date(feed.updated).toLocaleString("de-DE")} ·
        Regionaldaten von <a href="https://www.wasgehtapp.de/">Was geht?</a> ·
        Ortszeit · Preise ggf. zzgl. Gebühren. Sportdaten von{" "}
        <a href="https://www.openligadb.de">OpenLigaDB</a> (
        <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>).{" "}
        <a href="./events.json">JSON</a>
      </footer>
      <nav>
        {[Radio, CalendarDays, Map, Heart].map((Icon, i) => (
          <button
            key={i}
            onClick={() => view(i)}
            className={mode === i ? "active" : ""}
          >
            <Icon size={20} />
            {["Feed", "Kalender", "Karte", "Favoriten"][i]}
          </button>
        ))}
      </nav>
      <dialog
        ref={dialog}
        onClose={() => {
          history.replaceState(null, "", location.pathname);
          open("");
          msg("");
        }}
      >
        {e && (
          <>
            <div className="flex justify-between mb-5">
              {heart(e)}
              <button
                aria-label="Schließen"
                onClick={() => dialog.current?.close()}
              >
                <X />
              </button>
            </div>
            <b>
              {status(e)} {fmt(day(e), { dateStyle: "full" })} · {time(e)}
            </b>
            <h2 className="my-4">{e.title}</h2>
            <p>
              {e.venue} · {e.address}
            </p>
            <p>
              {money(e)} · {type(e)} {e.ai?.genre ? "(KI)" : ""}
            </p>
            {e.ai?.description && (
              <div className="mt-4">
                <b>Kurzinfo · KI-Auszug</b>
                <p>{e.ai.description}</p>
              </div>
            )}
            {e.info &&
              e.info !== e.ai?.lineup &&
              !e.info.startsWith("Line Up:") && (
                <p className="muted my-3">{e.info}</p>
              )}
            {e.artists?.length || e.ai?.lineup ? (
              <div className="my-4">
                <b>Line-up</b>
                <p>{e.artists?.join(" · ") || e.ai?.lineup}</p>
              </div>
            ) : null}
            {e.listen && Object.keys(e.listen).length > 0 && (
              <>
                <b>Direkt hören · Links vom Veranstalter</b>
                <div className="flex flex-wrap gap-2 my-3">
                  {Object.entries(e.listen).map(([name, url]) => (
                    <a
                      key={name}
                      href={url}
                      target="_blank"
                      rel="noreferrer"
                      className="btn"
                    >
                      {name} ↗
                    </a>
                  ))}
                </div>
              </>
            )}
            <details className="my-4">
              <summary className="cursor-pointer">
                Hörproben nach Act oder Titel suchen
              </summary>
              <small>
                Suchergebnisse der Plattformen, keine bestätigten Aufnahmen.
              </small>
              {(e.artists?.length ? e.artists : [e.title]).map((act, i) => (
                <div className="my-2" key={i}>
                  <b>{act}</b>
                  <div className="flex gap-3 text-sm flex-wrap">
                    {Object.entries({
                      Spotify: "https://open.spotify.com/search/",
                      SoundCloud: "https://soundcloud.com/search/sounds?q=",
                      YouTube: "https://www.youtube.com/results?search_query=",
                    }).map(([name, base]) => (
                      <a
                        key={name}
                        href={base + encodeURIComponent(act)}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {name} ↗
                      </a>
                    ))}
                  </div>
                </div>
              ))}
            </details>
            <div className="flex flex-wrap gap-2 my-4">
              <a className="btn" href={e.url} target="_blank" rel="noreferrer">
                Zur Quelle
                <ArrowUpRight size={18} />
              </a>
              {e.ticket && !e.cancelled && (
                <a
                  className="btn"
                  href={e.ticket}
                  rel="noreferrer"
                  target="_blank"
                >
                  {isEB(e) ? "Eventbrite ↗" : "Tickets"}
                </a>
              )}
              <button onClick={() => share(e)}>
                <Share2 size={17} />
                Teilen
              </button>
            </div>
            <small className="break-all">{note}</small>
          </>
        )}
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
if ("serviceWorker" in navigator && location.protocol === "https:")
  navigator.serviceWorker.register("./sw.js");
