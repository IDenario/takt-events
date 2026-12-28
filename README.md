# Takt Select

[App](https://idenario.github.io/takt-events/) · [Daten](https://idenario.github.io/takt-events/events.json)

GPT kuratiert die Auswahl für Frankfurt und Umgebung einschließlich ausgewählter überregionaler Clubs. Die einzige redaktionelle Eingabe ist curated.json. Die Quellenlinks in den Details dienen zur Überprüfung. Termine, Genre und Acts stammen aus der redaktionellen Auswahl. Die stündliche GitHub Action prüft die Daten und entfernt abgelaufene Termine. Sie lädt keine Programme oder Musikdaten nach.

Für redaktionelle Änderungen siehe CURATOR.md. Lokaler Test mit Python und den Paketen aus requirements.txt über python pipeline.py und python -m unittest. Danach npm ci und npm run build.
