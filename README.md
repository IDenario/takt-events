# Takt · Berlin

[App](https://idenario.github.io/takt-events/) · [Daten](https://idenario.github.io/takt-events/events.json) · [Betriebsprotokoll](https://github.com/IDenario/takt-events/actions/workflows/hourly.yml)

In Chrome über das Menü zum Startbildschirm hinzufügen. Nach dem ersten vollständigen Laden bleiben App und letzter Feed offline verfügbar. Favoriten und Farbschema bleiben auf dem Gerät. Der optionale Umkreis nutzt die Position lokal und näherungsweise für Berlin. Die Karte zeigt Bezirksgrenzen und nur bekannte Standorte. Keine externen Kartenkacheln. Bei unbekanntem Preis oder Standort schließt der jeweilige Filter den Eintrag aus.

## Betrieb

GitHub Actions läuft auf main bei Push, manuell und stündlich zur Minute 17 UTC. GitHub kann Läufe verzögern oder auslassen und Zeitpläne nach 60 Tagen Inaktivität deaktivieren. [Zeitplan und Einschränkungen](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Das Feld updated kennzeichnet die letzte Datenänderung. Bei unveränderten Daten entfällt das stündliche Deployment. Bei Bedarf unter Actions → Events → Run workflow neu veröffentlichen.

HTTPX und BeautifulSoup lesen [Schokoladen](https://www.schokoladen-mitte.de/), [Gretchen](https://www.gretchen-club.de/) sowie [OpenLigaDB](https://www.openligadb.de/). Quellen und Koordinaten stehen in sources.json. Neue Formate in parse() mit eigenem kind und stabiler ref ergänzen und mit HTML- oder JSON-Fixtures testen. Die Bundesliga-Saison wechselt im Juli. Spielansetzungen sind vorläufig. Keine Gewähr für Vollständigkeit, kurzfristige Änderungen oder Ticketverfügbarkeit.

events enthält id, start (ISO mit Berliner Offset), title, venue, genre, url und optionale Angaben wie ticket, price in EUR und geo als [Breite, Länge]. doors kennzeichnet Einlass. Titel, Ort und Beginn bestimmen Dubletten. Fehlende Termine werden als unbestätigt markiert, explizite Absagen als cancelled. Bei wechselnden Quell-IDs kann eine Verschiebung als neuer Termin erscheinen. Ohne Endzeiten gilt ein Archivfenster von sechs Stunden nach Beginn. archive.json hält bis zu 3000 Einträge.

Drei Abrufversuche, Validierung und atomischer Dateiaustausch schützen den Feed. Bei Teilausfall bleiben alte Termine erhalten, failed nennt betroffene Quellen. Bei Totalausfall oder ungültigem Build bleibt die letzte Pages-Version online. Git versioniert Daten und Code. Kein externer Datenbankdienst.

## KI und Kosten

[Gemini](https://ai.google.dev/gemini-api/docs/rate-limits), [Groq](https://console.groq.com/docs/rate-limits) und [OpenRouter](https://openrouter.ai/docs/api/reference/limits) haben modell- oder kontobezogene Limits. Für dieses Projekt ist lokale Inferenz ohne API-Abrechnung entscheidend. GitHub lädt bei Bedarf [multilingual MiniLM](https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2) in festgelegter Revision. ONNX vergleicht Texte mit Genres und wählt vorhandene Auszüge für Beschreibung und Line-up. Keine generierten Fakten. KI-Zuordnungen können irren. Maximal 80 neue oder geänderte Texte pro Lauf, Hash-Cache im Feed, bei Ausfällen regelbasierte Verarbeitung.

Nur [öffentliche Standard-Runner](https://docs.github.com/en/billing/concepts/product-billing/github-actions), 12 Minuten Timeout, keine kostenpflichtigen APIs, keine externen Secrets. GitHub stellt GITHUB_TOKEN und Pages-OIDC kurzzeitig bereit. Private Repos werden übersprungen. [Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) erlaubt 1 GB Website und hat ein weiches Bandbreitenlimit von 100 GB pro Monat. Build unter 5 MiB, Pages-Artefakt einen Tag aufbewahrt. Kein automatischer Wechsel zu kostenpflichtigen Tarifen. Providerlimits und Verfügbarkeit können sich ändern.

## Entwicklung

Python 3.12 und Node 24. In einer virtuellen Umgebung pip install -r requirements.txt, python pipeline.py und python -m unittest ausführen. Für lokale KI siehe Abhängigkeiten im Workflow und LOCAL_AI=1. npm ci und npm run dev starten die Oberfläche. npm run build prüft TypeScript und erstellt dist samt Service Worker. npm test prüft die veröffentlichte App mit Playwright und Chromium (CHROME setzt den Pfad). Der Test simuliert den Standort, prüft die Zwischenablage und sendet keine Nachrichten.

Sportdaten und daraus abgeleitete Spielplandaten von [OpenLigaDB](https://www.openligadb.de), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Vereinfachte Bezirksgrenzen nach [Berliner Morgenpost / m-hoerz / Amt für Statistik Berlin-Brandenburg](https://github.com/funkeinteraktiv/Berlin-Geodaten), CC BY. Veranstaltungsquellen sind pro Termin verlinkt.

## Standort und Musik

Standort öffnet die deutsche Orts- und PLZ-Suche. Die Auswahl und der Radius bleiben in diesem Browser, der Startwert ist 25 km. Frankfurt am Main ist der Standard für neue Browser. Für Regionalquellen zählt die Stadtmitte. places.txt enthält ausgewählte Felder von [GeoNames](https://www.geonames.org/) über [zauberware](https://github.com/zauberware/postal-codes-json-xml-csv), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Daytime beginnt um 06 Uhr, Night um 18 Uhr (Berliner Beginn oder gekennzeichneter Einlass). Die DJ-Suche vergleicht Namen lokal mit den von MiniLM vorausgewählten Line-ups sowie Programm und Titel. Auch Teiltreffer und andere Acts sind möglich. Eine externe Websuche findet nicht statt.

## Regionale Quellensuche
Unter Einstellungen Ort oder PLZ eingeben und einen Treffer wählen. MiniLM sortiert Veranstaltungsorte anhand der Ähnlichkeit ihrer Programme mit Konzerten und Clubnächten. Hinzufügen übernimmt die vorhandenen und zukünftigen Treffer dieses Orts in den lokalen Feed. Die Auswahl wird im Browser gespeichert. Bei fehlendem Modell bleibt die Liste ohne Ranking nutzbar.

Die Suche verwendet die öffentliche Städteübersicht von [Was geht?](https://www.wasgehtapp.de/), keine freie Websuche. Frankfurt und [ZOOM](https://zoomfrankfurt.com/programm) werden stündlich geladen, die übrigen Regionen rotieren über zwölf Stunden mit bis zu 24 Einträgen je Abruf. Regionale Treffer beziehen sich auf das Einzugsgebiet, nicht die genaue Adresse. Nur ein Ausschnitt des jeweiligen Programms ist verfügbar. Bei einer Erstinstallation des Backends kann INITIAL=1 alle Regionen einlesen.

## Frankfurt · Programme und Direktlinks
Batschkapp liefert auch Termine anderer Spielstätten, darunter Nachtleben, das Bett und Festhalle. Gibson liefert zusätzlich Line-ups, sofern veröffentlicht. Die Schalter blenden eine Spielstätte lokal ein oder aus. Für diese Programme wird die Frankfurter Stadtmitte als regionaler Bezug verwendet. Die separaten Direktlinks einschließlich Eventbrite öffnen Fremdseiten und speisen keine Termine ein.

## Automatische Entdeckung und Kuration
scout.py durchsucht die Spielstättenverzeichnisse von Was geht? für Frankfurt und rotierende weitere Regionen. MiniLM sortiert Kandidaten nach Musikbezug. Pro Region werden zwei bevorzugte und bis zu fünf wechselnde Kalender geprüft, dazu maximal drei verlinkte Websites auf öffentliches Event-JSON-LD. Nur auslesbare Termine mit Datum und Uhrzeit gelangen in den Feed. Neue Programme ergänzen die feste Auswahl einschließlich Frankfurt-Tipp und Tanzhaus West. Die PLZ filtert den vorberechneten Bestand lokal. Keine Live-Google-Suche, kein Eventbrite-Import.

Pro Lauf werden bis zu 24 weitere Veranstaltungsseiten der bisherigen Clubquellen geprüft. KI-Auszüge wählen einen relevanten Satz aus dem vorliegenden Text aus. Künstlerangaben stammen aus dem Programm. Direkte Hörlinks stammen aus verlinkten oder eingebetteten Medien der Veranstalter, separate Suchlinks verwenden Act oder Eventtitel. Keine Audioübernahme. Umfang und Richtigkeit hängen von den Quellen ab.

## Websuche und Eventbrite
Der Google-Button öffnet eine manuelle Suche nach Ort und Suchbegriffen. Der Server versendet keine persönlichen Suchbegriffe. websearch.py sucht bei jedem Lauf über [Tavily Keyless](https://docs.tavily.com/documentation/keyless) ohne Abrechnung nach Eventbrite-Terminen und Webkalendern in Frankfurt und einer wechselnden Stadt. Das geteilte Kontingent ist beschränkt. Bei HTTP 429 wird die Suche für diesen Lauf gestoppt. Vorhandene Termine bleiben bis zum Archivieren erhalten.

Eventbrite wird nicht direkt gecrawlt. Die Pipeline verarbeitet öffentlich indexierte Suchtreffer mit passender Stadt, Event-ID und explizitem deutschem Datum samt Uhrzeit im Titel. search_seed.json enthält fünf initiale Suchtreffer vom 28.12.2026 zum Testen und Starten des Feeds. Bei Dubletten wird der Ticketlink ergänzt. Daten aus dem Suchindex können veraltet sein. Andere Webtreffer werden auf strukturierte Veranstaltungsdaten mit passender Stadt geprüft. Diese Verarbeitung deckt nicht das vollständige Eventbrite-Angebot ab.

## Kontofreie Ausfallsicherung
OpenStreetMap (Overpass) und Wikidata werden unabhängig von Tavily abgefragt. Frankfurt ist die Standardregion, dazu kommt pro Stunde eine weitere Stadt aus dem öffentlichen Städteverzeichnis. Die Eingabe einer PLZ bleibt lokal und filtert die bereits vorliegenden Ergebnisse. Verzeichnisse werden bei Ausfällen weiterverwendet, pro Stadt höchstens einmal täglich erfolgreich aktualisiert und über MiniLM oder die verfügbare Reihenfolge ausgewertet. Das System prüft bevorzugte sowie rotierende Webseiten auf strukturierte Veranstaltungsdaten. Der Kunstverein Familie Montez dient zusätzlich als regelmäßig geprüfte Quelle. Eine gelistete Website garantiert keine importierbaren Termine.

Das Ortsverzeichnis in events.json enthält Daten von [© OpenStreetMap-Mitwirkenden](https://www.openstreetmap.org/copyright) unter [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) und [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) unter CC0. Die Verzeichnisdaten stehen über die JSON-Datei zum Download bereit. Der Ausfall der allgemeinen Websuche kann die Entdeckung neuer Eventbrite-Treffer weiterhin vorübergehend verhindern.
