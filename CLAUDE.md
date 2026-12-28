# CLAUDE.md — Übergabe und Arbeitsregeln

Claude Code liest diese Datei beim Start automatisch. Sie ist die **aktuelle Kurzfassung**. Gründe für Entscheidungen: `ENTSCHEIDUNGEN.md` (hier ergänzen). Lange Chronik: `docs/archiv/MASTERPLAN_*.md` — **nie ganz lesen, nur gezielt mit `grep`** (§ = Abschnittsnummer dort). Details: `learning-app/KONZEPT.md`, `learning-app/REVIEW.md`.

Stand: 2026-12-24.

## 1. Mit wem du arbeitest

- **Holger**, kein Programmierer, schreibt Deutsch, arbeitet meist am Handy (Android; iPhone später). Antworte auf Deutsch, kurz und handytauglich, ohne Fachjargon.
- Du übernimmst Architektur und Programmierung und **schlägst selbst sinnvolle nächste Schritte vor**. Er will echte Ergebnisse, keine Pläne ohne Umsetzung. Er kopiert nichts von Hand: fertige Dateien liefern.
- **Git:** direkt auf `main` committen und pushen, keine eigenen Zweige, kein Pull Request, auch wenn eine Sitzung einen Branch vorschlägt (Wunsch von Holger). Nur Getestetes pushen, vorher `git pull --rebase origin main`, nie Force-Push. GitHub Pages liest `main`; danach braucht es 1–2 Minuten, dann ⚙ Mehr → „Nach neuer Version sehen“. Das Repository ist öffentlich. Commit-Trailer so, wie die Sitzung sie vorgibt.
- Prüfe vor jeder Fertigmeldung wirklich (Tests, Browser). Sage offen, was **nicht** geprüft werden konnte.
- Die App gibt es **englisch und deutsch** (Oberfläche, Datensätze, Fallbeispiele). **Jede Textänderung immer in beiden Sprachen** (Abschnitt 5a). Gespräch und interne Doku sind deutsch.

## 2. Zwei getrennte Anwendungen

1. **Lern-App** in `learning-app/` — **hat Vorrang**. Handy-App für Anatomie und Physiologie, Nachfolger von PhysioApp 4 (`PhysioApp4_original.html`, unverändert, nur Referenz).
2. **Wissensdatenbank** (Knowledge Graph 2.0: Aussagen mit Quellen) — pausiert. Dateien: `schemas/`, `data/`, `tools/`, `tests/`, `docs/`, `Knowledge_Graph_2_Starter*`, Notebook (Archiv). Siehe Archiv `docs/archiv/MASTERPLAN_wissensdatenbank_1-31.md` und `learning-app/REVIEW.md` Abschnitt 10.

**Gehört zum Baukasten** (`HolgerBuick/baukasten`): Er verbindet die Apps (welche: dort `katalog.json`); Module sprechen nur mit ihm, nie miteinander. Architektur und Schnittstelle: dort `VERTRAG.md` (Regeln) und `UEBERGABE.md` (Gründe, Offenes); vor Änderungen am Zusammenspiel lesen. Von hier nutzt er `#id=<Datei>/<Struktur>`, die Meldungen aus `hostTell`/`hostSay`, `datasets/index.json` und die ids der Strukturen: nicht umbenennen, ohne dort mitzuändern. Nach Änderungen an Kennungen dort `python3 tests/bezuege.py` (bei Körperteilen vorher hier fertig bauen, in HumanMed `npm run verweise`, dort `python3 inhalte/bau.py`).
Auch **Neues** zählt, nicht nur Umbenanntes: Ein neuer Datensatz braucht dort einen Eintrag (`katalog.json`, `pakete`; `quellen/lernapp.html`, falls seine Wurzel anders heißt als die Datei). Danach `python3 tests/bezuege.py` (dort; mit `--hier` schon vor dem Hochladen).
Auch der Fernseher (`HolgerBuick/fernseher`) führt die Begriffe von hier in seinem Programm: nach neuen oder umbenannten Begriffen dort `python3 tools/baue_programm.py`, dann im Baukasten `python3 inhalte/bau.py`.
Alle Apps sind ein System (Zeichen, Knöpfe, Menü ⋯, „Als App installieren“, hell/dunkel): Sie sehen gleich aus und verhalten sich gleich, so auch der Lego-Knopf oben rechts (Klasse `bk-knopf`): dort `VERTRAG.md`, „Gemeinsame Bedienung“. Nicht nur hier ändern.

Hinweis: Das Kinderspiel **Pokémon Garden** ist am 2026-12-09 in das eigene Repository `HolgerBuick/Pokemonlabyrint` umgezogen und gehört nicht mehr hierher. Dort ist es seit 2026-12-11 durch **Harfimon** ersetzt (3D-Lernspiel für das arabische Alphabet; Beschreibung in der dortigen `README.md`).

## 3. Lern-App: Aufbau (Kurzfassung)

- **Eine einzige Datei `learning-app/index.html`** (Vanilla JS, kein Build, offline). Kein eingebauter Datensatz: JSON in `learning-app/datasets/`, Import über ⚙ Mehr. Was auf dem Handy liegt, gehört dem Nutzer (neue Fassungen aus dem Katalog kommen seit 2026-12-23 auf Holgers Wunsch von selbst, abschaltbar im Katalog; eigene Einträge, Notizen, Bilder und Lernstand bleiben, siehe `mergeUpdate`, `autoUpdate`). Beim ersten Öffnen: „Get all datasets“.
- Speicher: IndexedDB (`wg_main`, `wg_images`), Fallback localStorage. PWA mit `sw.js`; **`stamp_sw.py` nach jeder Änderung an index.html/Manifest/Symbolen.**
- Lernen: Today, einheitliche Lernsitzung, Spaced Repetition (Anki V2), Studienliste, Quiz/Karten/Practice, Karte der Verbindungen und Weg zwischen zwei Strukturen (auch über Datensätze hinweg), „⭐ Essentials“ (das Wichtigste jedes Datensatzes), Themen-Zusammenfassung, Test mit Auswertung, **Krankheiten & Fälle** (🩺, Nachschlagen im Datensatz Common Diseases, dazu Fallbeispiele über mehrere Systeme), Verwechslungen (🔀 Mix-ups) mit Gegenüberstellung (⚖ Compare), Wortstämme (🏛 Word roots), Vorlesen (🎧 Listen), Bilder-Vorschläge.
- **Stolperfallen (nicht vergessen):** Tests warten auf `html[data-ready]`; **vier Orte** in der unteren Leiste (`[data-tab=t|l|o|m]`: Heute, Lernen, Nachschlagen, Mehr), jede Seite gehört zu genau einem und hat oben eine Zeile eine Stufe zurück (`upTo`, `upLearn`, `upNode`); neue Funktionen kommen als Kachel auf die Lernen-Seite (`showPractice()`) oder auf `#more`, nie an zwei Stellen; Seltenes ist dort eingeklappt; Tests klicken `#bSel`, `#bStar`, `#bFlt`; die Auswahl über den Karten ist eingeklappt (`#sbTog`, Klasse `cfg` am `html`, Tests setzen sie); `FUZZ` ist in Tests abschaltbar; keine erfundenen Bild-URLs.
- **Details (Funktionsnamen, Speicherschlüssel, Navigation, Bilderquellen, Tests): `learning-app/ARCHITEKTUR.md` — bei Bedarf gezielt mit `grep` lesen.**

## 4. Datenmodell und Regeln (wichtig, hier gab es Fehler)

- Knoten: `id, name, parent, etymology, function, images[], note`. Kanten: `id, from, to, name, etymology, function, images[], note`.
- **„Enthält / Teil von“ gehört nur in `parent` (Baum), niemals in eine Kante.** Kanten sind echte Verbindungen (Bahnen, Flüsse) zwischen getrennten Strukturen. Datencheck der App und `build_dataset.py` melden Verstöße.
- **Vier Ebenen: Ding (Baum), Verbindung, Muster (z. B. Krankheit), Beispiel (z. B. Fall).** Die App kennt nur diese vier und kein Fachgebiet; Fachwörter stehen im Inhalt (`pattern.json`, `cases/words.json`). Was in keine Ebene passt, wird nicht eingebaut. Details: `learning-app/ARCHITEKTUR.md`, „Vier Ebenen“.
- Verweise auf Strukturen außerhalb der geladenen Datei bleiben erhalten („not loaded“).
- Optional an Knoten: `synonyms` (Liste echter Zweitnamen; Suche und getippte Antworten). Offen: `type` an Kanten. Brücke zur Wissensdatenbank: `parent` ↔ `part_of`.

## 5. Datensätze

**Entwurf, noch nicht umgesetzt:** `learning-app/BUECHER.md` (einheitliche Regeln für alle Bücher und ihre Verknüpfungen, keine Sonderfälle). Nichts Neues bauen, das ihm widerspricht.

**Human Nervous System** (488 Strukturen, 159 Verbindungen), **Human Cardiovascular System** (445/246), **Cell Biology** (337/101), **Human Skeletal System** (337/54; Verbindungen = Gelenke und Knochenbildungswege), **Human Muscular System** (414/131; Verbindungen = Nervenversorgung und Ablauf der Kontraktion), **Human Respiratory System** (313/100; Verbindungen = Weg der Luft, Gastransport, Steuerung), **Human Digestive System** (286/105; Verbindungen = Weg der Nahrung, Säfte, Aufnahme, Blut, Hormone), **Human Urinary System** (335/125; Verbindungen = Weg des Harns, Blut, Wasser- und Salzregelung, Säuren, Blasenentleerung), **Human Endocrine System** (309/148; Verbindungen = Hormonachsen mit Rückkopplung, Blutzucker, Kalzium, Zyklus, Geburt), **Human Immune System** (299/145; Verbindungen = Blutbildung, Entzündung, Komplement, Weg der Lymphe, T- und B-Zell-Antwort, Allergie), **Human Reproductive System** (426/206; Verbindungen = Weg von Samen- und Eizelle, Zyklus, Befruchtung, Entwicklung, Kreislauf vor der Geburt, Geburt, Stillen), **Human Skin and Senses** (388/170; Verbindungen = Hauterneuerung, Wärme, Berührung und Schmerz, Seh-, Hör-, Gleichgewichts-, Riech- und Schmeckbahn), **Biochemistry** („Biochemie“, 433/132; Verbindungen = Stoffwechselwege, Signalwege, Vitamin → Coenzym; verknüpft über gleiche Namen), **Common Diseases** („Häufige Krankheiten“, 275 Krankheiten/180, dazu 73 Fälle; Verbindungen = was wozu führt; `datasets/diseases/`, `links.txt` nennt je Krankheit die betroffenen Strukturen der anderen Datensätze, deshalb zuletzt bauen; danach `build_cases.py`). Inhalte aus Fachwissen, **nicht gegen ein Lehrbuch geprüft**; von Holger gemeldete Fehler in den Textquellen korrigieren. Ausnahme Common Diseases: am 2026-12-24 in den zweifelhaften Punkten gegen Leitlinien abgeglichen (Quellen in `learning-app/datasets/diseases/QUELLEN.md`); neue Texte dort im Muster „Entstehung. Typical: … Treatment: … Danger signs: …“ (deutsch Typisch, Behandlung, Warnzeichen; Letzteres nur, wo es zählt).

- Quelle: `learning-app/datasets/<name>/*.txt` (eine Struktur pro Zeile `id | Name | Etymologie | Funktion`, Einrückung = Unterstruktur, `@ parent_id`, `edges.txt` mit `von > nach | Name | Etymologie | Funktion`, `synonyms.txt` mit `id | Name; Name`).
- `python3 learning-app/datasets/build_dataset.py [name]` prüft und schreibt die JSON (bricht bei Fehlern ab); danach `build_catalog.py` für `index.json`. **Fallbeispiele:** Quelle `datasets/cases/cases_*.txt` (Format im Kopf von `build_cases.py`), bauen mit `build_cases.py`, dann `build_catalog.py`; nach Umbenennung von Strukturen ebenfalls neu bauen. **Datensätze anderer Apps** (z. B. Weltgeschichte aus `HolgerBuick/chronoglobe`, Ordner `lernen/`): `SOURCES` in `build_catalog.py`; Texte dort ändern, nicht hier. Neuer Datensatz: Eintrag in `DATASETS`, Quellordner, Test nach dem Muster `test_cardiovascular.py`.

## 5a. Deutsche Fassung

- **Oberfläche:** `de.html` wird erzeugt, nie von Hand ändern: Texte in `i18n/de.txt`, dann `build_de.py` (bricht ab, wenn ein Text fehlt), dann `stamp_sw.py`. Nach jeder Änderung an `index.html` nötig.
- **Datensätze:** `datasets/<name>/de.txt` (gleiche ids, `id | Name | Funktion | Zweitnamen`, Verbindungen in der Reihenfolge von `edges.txt`). Herkunftsangaben übersetzt `etym_de.py` mit `datasets/de_words.txt`; ein neues Wort dort ergänzen. Ergebnis: `datasets/de/*.json`. Der Schlüssel bleibt der englische Titel (`meta.title`), angezeigt wird `meta.label`.
- **Fallbeispiele:** `datasets/cases/de.txt`, gleiche Reihenfolge wie die englischen.
- Beide Seiten teilen einen Speicher; beim Umschalten (⚙ Mehr → „App auf Deutsch“ / „App in English“) bleiben Lernstand, Notizen und eigene Texte. Gleicher Name, andere Sache: `HOMONYMS` in `build_dataset.py`. Tests: `test_german.py`, `test_language_switch.py`.

## 6. Befehle

```
for t in learning-app/tests/test_*.py; do python3 $t | tail -1; done   # 58 Testdateien (neue Tests pinnen `extraQ=false`, wenn sie vier Antwortknöpfe erwarten), jede endet mit "FAILED: none"
python3 learning-app/datasets/build_dataset.py
python3 learning-app/datasets/build_cases.py
python3 learning-app/datasets/build_pictures.py   # Bildersammlung der App (datasets/pictures/*.txt), dann build_catalog.py
python3 learning-app/datasets/build_catalog.py
python3 learning-app/build_de.py        # deutsche Seite de.html, nach jeder Änderung an index.html oder i18n/de.txt
python3 learning-app/stamp_sw.py        # danach; nach JEDER Änderung an index.html/Manifest/Symbolen
python3 tools/validate_knowledge_graph_2.py GRAPH SCHEMA   # Wissensdatenbank
```

- Tests nutzen Playwright/Chromium (390×800) und lesen `learning-app/index.html` direkt; Test-Karte: `tests/fixtures/brain_example.json`.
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
