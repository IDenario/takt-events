import React, { useState as state, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  Settings,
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
  artists?: string[];
  listen?: Record<string, string>;

  source: string;
  exception?: boolean;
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
type Feed = {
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
const time = (e: Item) =>
  e.dateOnly
    ? "Uhrzeit offen"
    : (e.doors ? "Einlass " : "") + e.start.slice(11, 16);
const colors = [
  "#bcafff",
  "#ff916a",
  "#ccf667",
  "#ffaed7",
  "#7ce3d6",
  "#ffcd77",
];
function Art({ e }: { e: Item }) {
  const seed = parseInt(e.id.slice(1, 6), 16);
  return (
    <div className="poster" style={{ background: colors[seed % 6] }}>
      <svg aria-hidden="true" viewBox="0 0 320 110" preserveAspectRatio="none">
        {Array.from({ length: 31 }, (_, i) => (
          <path
            key={i}
            d={Array.from({ length: 91 }, (_, j) => {
              const x = 80 + j * 3,
                t = i / 30;
              const y =
                15 +
                92 * t +
                (25 + 16 * Math.sin(t * 3)) *
                  Math.sin(x / (23 + (seed % 18)) + t * 2 + seed) *
                  Math.min(1, j / 29);
              return (j ? "L" : "M") + x + "," + y.toFixed(1);
            }).join(" ")}
            fill="none"
            stroke="currentColor"
            strokeWidth="1.45"
          />
        ))}
      </svg>
      <span>{fmt(day(e), { weekday: "short", month: "short" })}</span>
      <strong>{day(e).slice(-2)}</strong>
    </div>
  );
}
const isoDay = (d: Date) =>
  [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
function Calendar({
  items,
  date,
  set,
  anchor,
  move,
  week,
  toggle,
}: {
  items: Item[];
  date: string;
  set: (d: string) => void;
  anchor: string;
  move: (d: string) => void;
  week: boolean;
  toggle: (v: boolean) => void;
}) {
  const m = new Date(anchor + "T12:00"),
    y = m.getFullYear(),
    i = m.getMonth();
  const start = week
    ? new Date(y, i, m.getDate() - ((m.getDay() + 6) % 7))
    : new Date(y, i, 1);
  const days = Array.from(
    { length: week ? 7 : new Date(y, i + 1, 0).getDate() },
    (_, j) =>
      new Date(start.getFullYear(), start.getMonth(), start.getDate() + j),
  );
  function go(n: number) {
    set("");
    move(
      isoDay(
        week ? new Date(y, i, m.getDate() + 7 * n) : new Date(y, i + n, 1),
      ),
    );
  }
  return (
    <section className="calendar p-3 mb-4">
      <div className="flex justify-between">
        {["Monat", "Woche"].map((v, n) => (
          <button
            key={v}
            className={week === !!n ? "active" : ""}
            onClick={() => {
              toggle(!!n);
              move(date || anchor);
              set("");
            }}
          >
            {v}
          </button>
        ))}
        <button
          onClick={() => {
            set("");
            move(isoDay(new Date()));
          }}
        >
          Heute
        </button>
      </div>
      <div className="flex justify-between items-center my-2">
        <button aria-label="Zurückblättern" onClick={() => go(-1)}>
          ←
        </button>
        <b>
          {week
            ? days[0].toLocaleDateString("de-DE", {
                day: "numeric",
                month: "short",
              }) +
              " – " +
              days[6].toLocaleDateString("de-DE", {
                day: "numeric",
                month: "short",
                year: "numeric",
              })
            : m.toLocaleString("de-DE", { month: "long", year: "numeric" })}
        </b>
        <button aria-label="Weiterblättern" onClick={() => go(1)}>
          →
        </button>
      </div>
      <div className="calgrid">
        {"Mo Di Mi Do Fr Sa So".split(" ").map((w) => (
          <small key={w}>{w}</small>
        ))}
        {days.map((d, j) => {
          const k = isoDay(d),
            n = items.filter((a) => day(a) === k).length;
          return (
            <button
              key={k}
              disabled={!n}
              aria-label={k + " · " + n + " Events"}
              style={{
                gridColumnStart: j ? undefined : ((d.getDay() + 6) % 7) + 1,
              }}
              className={k === date ? "active" : n ? "hasShows" : ""}
              onClick={() => {
                move(k);
                set(date === k ? "" : k);
              }}
            >
              {d.getDate()}
              <small>{n || " "}</small>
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
  a.dateOnly
    ? "Zeit offen"
    : +a.start.slice(11, 13) >= 6 && +a.start.slice(11, 13) < 18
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

function App() {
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
    radius(row ? "100" : "");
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
    [week, setWeek] = state(false),
    [cursor, move] = state(""),
    [filters, toggle] = state(false),
    [q, query] = state(""),
    [date, setDate] = state(""),
    [genre, setGenre] = state(""),
    [venue, setVenue] = state(""),
    [price, max] = state(""),
    [rad, radius] = state(place ? localStorage.taktRadius || "100" : ""),
    [pos, loc] = state<Point | undefined>(point(place)),
    [note, msg] = state(""),
    [id, open] = state(location.hash.slice(1)),
    [light, theme] = state(localStorage.theme === "light"),
    [fav, save] = state<string[]>(JSON.parse(localStorage.fav || "[]"));
  useEffect(() => {
    if (place) localStorage.taktRadius = rad;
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
          if (!Array.isArray(f.events)) throw Error();
          load({
            ...f,
            events: f.events.filter(
              (x: Item) =>
                x.source === "GPT" &&
                Date.parse(x.start) + 21600000 > Date.now(),
            ),
          });
          fail(false);
        })
        .catch(() => fail(true));
    refresh();
    const t = setInterval(refresh, 3600000);
    window.onhashchange = () => open(location.hash.slice(1));
    return () => clearInterval(t);
  }, []);

  const all = feed?.events || [];
  function near(a: Item) {
    return (
      !!pos &&
      !!a.center &&
      Math.hypot((pos[0] - a.center[0]) * 111, (pos[1] - a.center[1]) * 70) <=
        +(rad || 25)
    );
  }
  const items = all,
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
    (a) =>
      !rad ||
      (a.exception && place.startsWith("Frankfurt am Main") && +rad >= 100) ||
      (a.center ? near(a) : distance(a) <= +rad),
  );

  const chosen = local.filter(
    (a) =>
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
  const anchor =
    cursor || date || (chosen.length ? day(chosen[0]) : isoDay(new Date()));
  const monday = new Date(anchor + "T12:00");
  monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
  const sunday = new Date(monday);
  sunday.setDate(monday.getDate() + 6);
  const list = chosen
    .filter(
      (a) =>
        mode !== 1 ||
        (week
          ? day(a) >= isoDay(monday) && day(a) <= isoDay(sunday)
          : day(a).slice(0, 7) === anchor.slice(0, 7)),
    )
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

      <button className="location" onClick={() => edit(!editing)}>
        <MapPin size={15} />
        {place ? city : pos && rad ? "Deine Nähe" : "Alle Städte"}{" "}
        {rad && " · " + rad + " km"}
      </button>
      {editing && (
        <section className="p-4 mt-4 grid gap-2">
          <div className="flex justify-between items-center">
            <b>Dein Standort</b>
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
            Ohne genaue Adresse zählt die Stadtmitte. Ortsdaten von{" "}
            <a href="https://www.geonames.org/">GeoNames</a> (CC BY 4.0).
          </small>

          <button onClick={() => choose("")}>Standort zurücksetzen</button>
          {place && (
            <label>
              Suchradius · ab 100 km inklusive GOTEC bei Frankfurt
              <select value={rad} onChange={(v) => radius(v.target.value)}>
                {[1, 3, 5, 10, 25, 50, 100, 250, 500, 1000].map((n) => (
                  <option key={n} value={n}>
                    {n} km
                  </option>
                ))}
              </select>
            </label>
          )}
        </section>
      )}
      <div className="edition">TAKT SELECT · VON GPT KURATIERT</div>
      <h1>
        {["Deine Nächte", "Kalender", "Spielstätten", "Favoriten"][mode]}
        <em>.</em>
      </h1>
      {mode < 2 && (
        <div className="viewtabs">
          {["Liste", "Kalender"].map((v, i) => (
            <button
              aria-label={i ? "Kalender öffnen" : "Liste öffnen"}
              className={mode === i ? "active" : ""}
              key={v}
              onClick={() => {
                view(i);
                move(date);
                if (!i) setDate("");
              }}
            >
              {i ? <CalendarDays size={17} /> : <Radio size={17} />}
              {v}
            </button>
          ))}
        </div>
      )}
      <div className="chips">
        {["", ...new Set(local.map(type))].map((g) => (
          <button
            key={g}
            className={genre === g ? "active" : ""}
            onClick={() => setGenre(g)}
          >
            {g || "Alle"}
          </button>
        ))}
      </div>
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
      {filters && (
        <div className="grid grid-cols-2 gap-2 mb-4">
          <label className="col-span-2">
            Act oder Line-up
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
      )}
      {filters && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mb-4">
          <label>
            Datum
            <input
              type="date"
              value={date}
              onChange={(v) => {
                setDate(v.target.value);
                move(v.target.value);
              }}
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
        <Calendar
          items={chosen}
          date={date}
          set={setDate}
          anchor={anchor}
          move={move}
          week={week}
          toggle={setWeek}
        />
      )}
      {mode === 2 && (
        <>
          {list.some(
            (a) =>
              a.geo &&
              Math.abs(a.geo[0] - 52.52) < 0.05 &&
              Math.abs(a.geo[1] - 13.4) < 0.1,
          ) && (
            <Berlin
              items={list.filter(
                (a) =>
                  a.geo &&
                  Math.abs(a.geo[0] - 52.52) < 0.05 &&
                  Math.abs(a.geo[1] - 13.4) < 0.1,
              )}
              pick={(v) => setVenue(venue === v ? "" : v)}
            />
          )}
          <div className="flex flex-wrap gap-2 mb-4">
            {list
              .filter(
                (a, i, r) =>
                  a.geo && r.findIndex((v) => v.venue === a.venue) === i,
              )
              .map((a) => (
                <a
                  key={a.id}
                  className="btn"
                  href={
                    "https://www.openstreetmap.org/?mlat=" +
                    a.geo![0] +
                    "&mlon=" +
                    a.geo![1]
                  }
                >
                  {a.venue} ↗
                </a>
              ))}
          </div>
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
        <details>
          <summary>Einige Programme sind derzeit nicht abrufbar</summary>
          {feed.failed.join(", ")}
        </details>
      )}
      {!feed && !error
        ? "Lade Termine …"
        : !list.length && (
            <p>
              {mode === 3
                ? "Markiere Events über das Herz oder prüfe deine Filter."
                : "Keine Treffer. Prüfe Standort und Filter."}
            </p>
          )}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {list.map((a) => (
          <article key={a.id}>
            <button onClick={() => (location.hash = a.id)}>
              <Art e={a} />
              <div className="px-4">
                <div className="meta">
                  <span>{type(a)}</span>
                  <b>
                    {status(a)} {time(a)}
                  </b>
                </div>

                <h2 className="my-2">{a.title}</h2>
                {a.artists?.length &&
                a.artists.join(" · ").toLowerCase() !==
                  a.title.toLowerCase() ? (
                  <p className="lineup">
                    {a.artists.slice(0, 3).join(" · ")}
                    {a.artists.length > 3 ? " +" + (a.artists.length - 3) : ""}
                  </p>
                ) : null}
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
                  {a.venue}
                  {a.price != null ? " · " + money(a) : ""}
                </div>
              </div>
            </button>
            <div className="absolute top-3 right-3">{heart(a)}</div>
          </article>
        ))}
      </div>
      <footer className="mt-7 muted">
        Datenstand {feed && new Date(feed.updated).toLocaleString("de-DE")} ·
        GPT-Auswahl · Ortszeit · <a href="./events.json">JSON</a>
      </footer>
      <nav>
        {[Radio, CalendarDays, Map, Heart].map((Icon, i) => (
          <button
            key={i}
            onClick={() => {
              view(i);
              move(date);
              if (mode === 1 && i !== 1) setDate("");
            }}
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

            {e.info &&
              e.info !== e.ai?.lineup &&
              !e.info.startsWith("Line Up:") && (
                <p className="muted my-3">{e.info}</p>
              )}
            {e.artists?.length ? (
              <div className="acts">
                <h3>Line-up · {e.artists.length}</h3>
                <p>Direkt hören · Aufnahmen und Künstlerprofile</p>
                {e.artists.map((name) => {
                  const url = e.listen?.[name];
                  return (
                    <div key={name}>
                      <b>{name}</b>
                      <a
                        className={url ? "btn" : "muted"}
                        href={
                          url ||
                          "https://soundcloud.com/search/sounds?q=" +
                            encodeURIComponent(name + " DJ set")
                        }
                        target="_blank"
                        rel="noreferrer"
                      >
                        {!url
                          ? "Set suchen ↗"
                          : url.includes("youtube.com") ||
                              url.includes("youtu.be")
                            ? "▶ YouTube"
                            : url.includes("soundcloud")
                              ? "SoundCloud ↗"
                              : url.includes("spotify")
                                ? "Spotify ↗"
                                : "▶ Apple Music"}
                      </a>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="muted">Line-up noch offen</p>
            )}
            <div className="flex flex-wrap gap-2 my-4">
              <a className="btn" href={e.url} target="_blank" rel="noreferrer">
                Originalseite
                <ArrowUpRight size={18} />
              </a>
              {e.ticket && !e.cancelled && (
                <a
                  className="btn"
                  href={e.ticket}
                  rel="noreferrer"
                  target="_blank"
                >
                  Tickets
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
