# Takt

[App](https://idenario.github.io/takt-events/) · [Daten](https://idenario.github.io/takt-events/events.json)

Die fünf ergänzenden Plattformen Eventbrite, Xceed, Songkick, WasGehtApp und Frankfurt-Tipp liefern ausgewählte regionale Übersichten. Die festen URLs stehen in sources.json. Zusätzlich verarbeitet Takt die Spielstätten aus venues.json und die Redaktionseinträge aus curated.json. Siehe CURATOR.md. Verzeichnisdaten © OpenStreetMap-Mitwirkende (ODbL) und Wikidata (CC0). Die Abdeckung variiert nach Stadt und Plattform. Bei leeren oder ausgefallenen Übersichten bleiben die letzten noch gültigen Termine der jeweiligen Region erhalten.

Genres stammen aus Stilangaben, Titel und Beschreibung. Electronic bündelt House, Techno und verwandte Stile. EDM bleibt separat. Optional unterstützt multilingual MiniLM die Einordnung unklarer Musiktermine. Das Modell läuft im GitHub-Workflow. Die Standortfilter verwenden ersatzweise die Stadtmitte. Bei dateOnly ist die Uhrzeit unbekannt und 23:59 dient der Sortierung.

Direktlinks stammen aus den Act-Profilen der Plattformen oder aus den Metadaten der Apple-Musiksuche. Pro Aktualisierung werden bis zu 16 fehlende Zuordnungen geprüft. Gleichnamige Acts können verwechselt werden. Takt speichert keine Audiodateien. Ohne Line-up dient ein ausdrücklich benannter Hauptact als Ersatz.

Der Workflow aktualisiert die Daten stündlich, bei Push oder manuell. Zur Entwicklung in einer Python-Umgebung mit den Paketen aus requirements.txt erst python pipeline.py und python -m unittest ausführen. Für die optionale KI siehe LOCAL_AI und die Abhängigkeiten im Workflow. Danach npm ci und npm run build ausführen. npm test verwendet Chromium für die veröffentlichte App.
