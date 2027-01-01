# CLAUDE.md — Übergabe und Arbeitsregeln

Claude Code liest diese Datei beim Start automatisch. Sie ist die **aktuelle Kurzfassung**. Gründe für Entscheidungen: `ENTSCHEIDUNGEN.md` (hier ergänzen). Lange Chronik: `docs/archiv/MASTERPLAN_*.md` — **nie ganz lesen, nur gezielt mit `grep`** (§ = Abschnittsnummer dort). Details: `learning-app/KONZEPT.md`, `learning-app/REVIEW.md`.

Stand: 2026-12-28.

## 1. Mit wem du arbeitest

- **Holger**, kein Programmierer, schreibt Deutsch, arbeitet meist am Handy (Android; iPhone später). Antworte auf Deutsch, kurz und handytauglich, ohne Fachjargon.
- Du übernimmst Architektur und Programmierung und **schlägst selbst sinnvolle nächste Schritte vor**. Er will echte Ergebnisse, keine Pläne ohne Umsetzung. Er kopiert nichts von Hand: fertige Dateien liefern.
- **Git:** direkt auf `main` committen und pushen, keine eigenen Zweige, kein Pull Request, auch wenn eine Sitzung einen Branch vorschlägt (Wunsch von Holger). Nur Getestetes pushen, vorher `git pull --rebase origin main`, nie Force-Push. GitHub Pages liest `main`; danach braucht es 1–2 Minuten, dann ⚙ Mehr → „Nach neuer Version sehen“. Das Repository ist öffentlich. Commit-Trailer so, wie die Sitzung sie vorgibt.
- Prüfe vor jeder Fertigmeldung wirklich (Tests, Browser). Sage offen, was **nicht** geprüft werden konnte.
- Die App gibt es **englisch und deutsch** (Oberfläche, Datensätze, Fallbeispiele). **Jede Textänderung immer in beiden Sprachen** (Abschnitt 5a). Gespräch und interne Doku sind deutsch.

## 2. Was hier liegt

0. **Das gemeinsame Regal** in `buecher/`: alle Lernbücher, auch Geschichte. Es gehört keiner App; Lern-App, ChronoGlobe, Fernseher und Konsole lesen daraus. **Regeln: `buecher/README.md`**, vor jeder Arbeit an Büchern lesen.
1. **Lern-App** in `learning-app/` — **hat Vorrang**. Handy-App für Anatomie und Physiologie, Nachfolger von PhysioApp 4 (`PhysioApp4_original.html`, unverändert, nur Referenz).
2. **Wissensdatenbank** (Knowledge Graph 2.0: Aussagen mit Quellen) — pausiert. Dateien: `schemas/`, `data/`, `tools/`, `tests/`, `docs/`, `Knowledge_Graph_2_Starter*`, Notebook (Archiv). Siehe Archiv `docs/archiv/MASTERPLAN_wissensdatenbank_1-31.md` und `learning-app/REVIEW.md` Abschnitt 10.

**Vertrag** (Konsole, `VERTRAG.md`, „Die Konsole und ihre Apps“): Diese App läuft auch allein, wird aber zuerst für die Konsole entworfen und geprüft. Fertig ist sie erst, wenn sie dort läuft.
**Daten ergänzen** (Texte, Bilder, Videos, Ton, Modelle, Aufnahmen): erst `DATEN.md` in der Konsole (`HolgerBuick/baukasten`) lesen. Dort stehen die Schritte, was in den anderen Apps nachzuziehen ist, und was noch fehlt.

**Gehört zur Konsole** (`HolgerBuick/baukasten`): Sie verbindet die Apps (welche: dort `katalog.json`); Module sprechen nur mit ihr, nie miteinander. Architektur und Schnittstelle: dort `VERTRAG.md` (Regeln) und `UEBERGABE.md` (Gründe, Offenes); vor Änderungen am Zusammenspiel lesen. Von hier nutzt sie `#id=<Datei>/<Struktur>`, die Meldungen aus `hostTell`/`hostSay`, `buecher/index.json` und die ids der Strukturen: nicht umbenennen, ohne dort mitzuändern. Nach Änderungen an Kennungen dort `python3 tests/bezuege.py` (bei Körperteilen vorher hier fertig bauen, in HumanMed `npm run verweise`, dort `python3 inhalte/bau.py`).
Auch **Neues** zählt, nicht nur Umbenanntes: Nach einem neuen Buch dort `python3 tests/bezuege.py` (mit `--hier` schon vor dem Hochladen); es sagt, ob etwas fehlt.
Auch der Fernseher (`HolgerBuick/fernseher`) führt die Begriffe von hier in seinem Programm: nach neuen oder umbenannten Begriffen dort `python3 tools/baue_programm.py`, dann in der Konsole `python3 inhalte/bau.py`.
Alle Apps sind ein System (Zeichen, Knöpfe, Menü ⋯, „Als App installieren“, hell/dunkel): Sie sehen gleich aus und verhalten sich gleich, so auch der Konsolen-Knopf oben rechts (Klasse `bk-knopf`): dort `VERTRAG.md`, „Gemeinsame Bedienung“. Nicht nur hier ändern.

Hinweis: Das Kinderspiel **Pokémon Garden** ist am 2026-12-09 in das eigene Repository `HolgerBuick/Pokemonlabyrint` umgezogen und gehört nicht mehr hierher. Dort ist es seit 2026-12-11 durch **Harfimon** ersetzt (3D-Lernspiel für das arabische Alphabet; Beschreibung in der dortigen `README.md`).

## 3. Lern-App: Aufbau (Kurzfassung)

- **Eine einzige Datei `learning-app/index.html`** (Vanilla JS, kein Build, offline). Kein eingebauter Datensatz: sie liest das Regal `buecher/`, eigene Dateien über ⚙ Mehr. (`learning-app/datasets/index.json` ist nur noch ein Wegweiser für alte Fassungen auf Geräten.) Was auf dem Handy liegt, gehört dem Nutzer (neue Fassungen aus dem Katalog kommen seit 2026-12-23 auf Holgers Wunsch von selbst, abschaltbar im Katalog; eigene Einträge, Notizen, Bilder und Lernstand bleiben, siehe `mergeUpdate`, `autoUpdate`). Beim ersten Öffnen: „Get all datasets“.
- Speicher: IndexedDB (`wg_main`, `wg_images`), Fallback localStorage. PWA mit `sw.js`; **`stamp_sw.py` nach jeder Änderung an index.html/Manifest/Symbolen.**
- Lernen: Today, einheitliche Lernsitzung, Spaced Repetition (Anki V2), Studienliste, Quiz/Karten/Practice, Karte der Verbindungen und Weg zwischen zwei Strukturen (auch über Datensätze hinweg), „⭐ Essentials“ (das Wichtigste jedes Datensatzes), Themen-Zusammenfassung, Test mit Auswertung, **Krankheiten & Fälle** (🩺, Nachschlagen in Büchern mit Mustern, dazu Fallbeispiele über mehrere Systeme), Verwechslungen (🔀 Mix-ups) mit Gegenüberstellung (⚖ Compare), Wortstämme (🏛 Word roots), Vorlesen (🎧 Listen), Bilder-Vorschläge.
- **`bibliothek/`** (Wurzel): die Bibliothek als eigene App (nur lesen). Erzeugt von `learning-app/build_library.py` (läuft mit `stamp_sw.py`), nie von Hand ändern, immer mit committen. Test `test_library_app.py`.
- **Stolperfallen (nicht vergessen):** Tests warten auf `html[data-ready]`; **vier Orte** in der unteren Leiste (`[data-tab=t|l|o|m]`: Heute, Lernen, Nachschlagen, Mehr), jede Seite gehört zu genau einem und hat oben eine Zeile eine Stufe zurück (`upTo`, `upLearn`, `upNode`); neue Funktionen kommen als Kachel auf die Lernen-Seite (`showPractice()`) oder auf `#more`, nie an zwei Stellen; Seltenes ist dort eingeklappt; Tests klicken `#bSel`, `#bStar`, `#bFlt`; die Auswahl über den Karten ist eingeklappt (`#sbTog`, Klasse `cfg` am `html`, Tests setzen sie); `FUZZ` ist in Tests abschaltbar; keine erfundenen Bild-URLs.
- **Details (Funktionsnamen, Speicherschlüssel, Navigation, Bilderquellen, Tests): `learning-app/ARCHITEKTUR.md` — bei Bedarf gezielt mit `grep` lesen.**

## 4. Datenmodell und Regeln (wichtig, hier gab es Fehler)

- Knoten: `id, name, parent, etymology, function, images[], note`. Kanten: `id, from, to, name, etymology, function, images[], note`.
- **„Enthält / Teil von“ gehört nur in `parent` (Baum), niemals in eine Kante.** Kanten sind echte Verbindungen (Bahnen, Flüsse) zwischen getrennten Strukturen. Datencheck der App und `buecher/bauen.py` melden Verstöße.
- **Vier Ebenen: Ding (Baum), Verbindung, Muster (z. B. Krankheit), Beispiel (z. B. Fall).** Die App kennt nur diese vier und kein Fachgebiet; Fachwörter stehen im Inhalt (`muster` in `buch.json`, `sammlung.json`, `faecher.json`). Was in keine Ebene passt, wird nicht eingebaut. Details: `learning-app/ARCHITEKTUR.md`, „Vier Ebenen“.
- Verweise auf Strukturen außerhalb der geladenen Datei bleiben erhalten („not loaded“).
- Optional an Knoten: `synonyms` (Liste echter Zweitnamen; Suche und getippte Antworten). Offen: `type` an Kanten. Brücke zur Wissensdatenbank: `parent` ↔ `part_of`.

## 5. Bücher

20 Bücher (14 Körper und Medizin, 5 Geschichte, 1 Astronomie), dazu 73 Fälle, über 1500 Bilder, Aufnahmen. Welche: `buecher/index.json`.

- **Alles über Aufbau, Verknüpfungen und Prüfung: `buecher/README.md`.** Keine Sonderfälle für einzelne Bücher oder Apps (Holger).
- Ändern nur in `buecher/quellen/<buch>/`, `buecher/verknuepfungen/`, `buecher/beispiele/`; dann `python3 buecher/bauen.py`, bis „Alles entschieden.“ dasteht.
- **Neues Buch:** neuer Ordner in `quellen/`, bauen, jeden gemeldeten gleichen oder ähnlichen Namen entscheiden, einmal gegen die anderen Bücher lesen (hängt etwas zusammen?), Test nach dem Muster `test_cardiovascular.py`, Zahl der Bücher in den Tests anpassen, die `getAll()` benutzen.
- Inhalte aus Fachwissen, nicht gegen ein Lehrbuch geprüft; von Holger gemeldete Fehler in den Quellen korrigieren.

## 5a. Deutsche Fassung

- **Oberfläche:** `de.html` wird erzeugt, nie von Hand ändern: Texte in `i18n/de.txt`, dann `build_de.py` (bricht ab, wenn ein Text fehlt), dann `stamp_sw.py`. Nach jeder Änderung an `index.html` nötig.
- **Bücher und Fälle:** `de.txt` neben den englischen Quellen (Aufbau: `buecher/README.md`). Der Schlüssel bleibt der englische Titel (`meta.title`), angezeigt wird `meta.label`.
- Beide Seiten teilen einen Speicher; beim Umschalten (⚙ Mehr → „App auf Deutsch“ / „App in English“) bleiben Lernstand, Notizen und eigene Texte. Gleicher Name, andere Sache: `buecher/verknuepfungen/nicht_dasselbe.txt`. Tests: `test_german.py`, `test_language_switch.py`.

## 6. Befehle

```
for t in learning-app/tests/test_*.py; do python3 $t | tail -1; done   # 61 Testdateien (neue Tests pinnen `extraQ=false`, wenn sie vier Antwortknöpfe erwarten), jede endet mit "FAILED: none"
python3 buecher/bauen.py               # alle Bücher, Verknüpfungen, Bilder, Fälle: bauen und prüfen
python3 learning-app/build_de.py        # deutsche Seite de.html, nach jeder Änderung an index.html oder i18n/de.txt
python3 learning-app/stamp_sw.py        # danach; nach JEDER Änderung an index.html/Manifest/Symbolen
python3 tools/validate_knowledge_graph_2.py GRAPH SCHEMA   # Wissensdatenbank
```

- Tests nutzen Playwright/Chromium (390×800) und lesen das Regal `buecher/` und `learning-app/index.html` direkt; Test-Karte: `tests/fixtures/brain_example.json`.
- Nach Speicheränderungen vor `reload` `kvGet('last')` abwarten; nach Dialog-Schließen `wait_for_timeout(500)` (asynchrones `history.back()`).
- Falls Playwright fehlt: `pip install playwright`, dann Browser verlinken: `ln -s /opt/pw-browsers/chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-<Nummer aus der Fehlermeldung>`. `test_offline_images` hängt beim ersten Lauf manchmal; wiederholen.

## 7. Bekannte Grenzen

- Die Arbeitsumgebung erreicht GitHub und (seit 2026-12-24, stark gedrosselt) Wikimedia, aber **nicht** Wellcome, Crossref, Europe PMC, `*.github.io`. Bildquellen sind nur mit Mocks getestet, GitHub Pages und das echte Handy nie geprüft. Nicht getestet: echtes Android, iPhone, Speichergrenzen, `showSaveFilePicker`.
- Chat-Vorschau („Artefakt“, Slug `198d6a45-9b5e-472d-b5cf-597fbbc4f4aa`): sandboxed, kein `confirm/alert`, keine Remote-Bilder; deshalb `ask()`, „Copy JSON“, `saveText()`. Neu veröffentlichen nur mit `publish_files` (Slug und aktuelle `base_version`).

## 8. Offen / nächste Schritte

Siehe `STAND.md` (aktueller Stand und offene Punkte).

## 9. Start einer neuen Sitzung

1. `git pull`, diese Datei und `STAND.md` lesen, Tests laufen lassen (Abschnitt 6).
2. Holger kurz sagen, was ansteht, und anfangen; nur bei echten Weggabelungen fragen.
3. Am Ende neue Entscheidungen in `ENTSCHEIDUNGEN.md` ergänzen und `STAND.md` aktuell halten (keine Chronik mehr führen; Git-Log genügt).

## Suche
Die Lupe oben (`<hb-suche>` aus `menue.js`) und das Suchfeld der Konsole fragen beide `window.hbSuche` und finden dasselbe. Ein eigenes Suchfeld gibt es nicht mehr; in Lernen ist die Lupe ausgeblendet. Andere Namen (`synonyms`) stehen in den Büchern hier, die anderen Apps übernehmen sie beim Bauen. In Tests: `learning-app/tests/finder.py`. Regeln: in der Konsole `VERTRAG.md`, „Ein Suchfeld für alles“.
