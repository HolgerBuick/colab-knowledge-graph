# CLAUDE.md — Übergabe und Arbeitsregeln

Claude Code liest diese Datei beim Start automatisch. Sie ist die **aktuelle Kurzfassung**. Gründe für Entscheidungen: `ENTSCHEIDUNGEN.md` (hier ergänzen). Lange Chronik: `docs/archiv/MASTERPLAN_*.md` — **nie ganz lesen, nur gezielt mit `grep`** (§ = Abschnittsnummer dort). Details: `learning-app/KONZEPT.md`, `learning-app/REVIEW.md`.

Stand: 2026-12-09.

## 1. Mit wem du arbeitest

- **Holger**, kein Programmierer, schreibt Deutsch, arbeitet meist am Handy (Android; iPhone später). Antworte auf Deutsch, kurz und handytauglich, ohne Fachjargon.
- Du übernimmst Architektur und Programmierung und **schlägst selbst sinnvolle nächste Schritte vor**. Er will echte Ergebnisse, keine Pläne ohne Umsetzung. Er kopiert nichts von Hand: fertige Dateien liefern.
- **Git:** auf dem Sitzungs-Branch committen und pushen. **Nach `main` darfst du selbst, sobald eine Änderung getestet ist** (Holger hat das am 2026-12-09 dauerhaft erlaubt; nicht mehr jedes Mal fragen, nur Fast-Forward, nie Force-Push). GitHub Pages liest `main`; danach braucht es 1–2 Minuten, dann ☰ → „Check for updates“. Das Repository ist öffentlich. Commit-Trailer so, wie die Sitzung sie vorgibt.
- Prüfe vor jeder Fertigmeldung wirklich (Tests, Browser). Sage offen, was **nicht** geprüft werden konnte.
- Inhalte und Oberfläche der App sind **englisch**. Gespräch und interne Doku sind deutsch.

## 2. Zwei getrennte Anwendungen

1. **Lern-App** in `learning-app/` — **hat Vorrang**. Handy-App für Anatomie und Physiologie, Nachfolger von PhysioApp 4 (`PhysioApp4_original.html`, unverändert, nur Referenz).
2. **Wissensdatenbank** (Knowledge Graph 2.0: Aussagen mit Quellen) — pausiert. Dateien: `schemas/`, `data/`, `tools/`, `tests/`, `docs/`, `Knowledge_Graph_2_Starter*`, Notebook (Archiv). Siehe Archiv `docs/archiv/MASTERPLAN_wissensdatenbank_1-31.md` und `learning-app/REVIEW.md` Abschnitt 10.

## 3. Lern-App: Aufbau

- **Eine einzige Datei `learning-app/index.html`** (Vanilla JS, kein Build-Schritt, offline lauffähig). Globaler Zustand: `data, N, E, kids, selId, selE, curTitle, lib, prog, cs`. `html[data-ready]` wird gesetzt, wenn der Start fertig ist (Tests warten darauf).
- **Kein eingebauter Datensatz.** Datensätze sind JSON-Dateien in `learning-app/datasets/`; sie kommen über ☰ → „Import dataset“ oder „Dataset catalog“ (`datasets/index.json`) in die Bibliothek (`importTexts`, `addDataset`, `openCatalog`). Gleicher Titel: Ersetzen (Sicherungskopie „<Titel> (backup <Datum>)“ mit Fortschritt), beide behalten oder überspringen. Was auf dem Handy liegt, gehört dem Nutzer: **keine automatische Zusammenführung** mit neuen Versionen.
- **Speicher:** IndexedDB `wg_main`/Store `kv` mit den Schlüsseln `g:<Titel>`, `prog`, `last`, `lastExport`, `firstUse`, `migrated`, `srs`, `hist`, `instHint`; Bilder in IndexedDB `wg_images`. Fällt IndexedDB aus, nutzt die App localStorage mit Warnband; Schreibfehler zeigen das rote Band `#warn`. Einstellungen im localStorage: `wg_lmode`, `wg_imgsrc`, `wg_theme`.
- **Fortschritt** je Titel: `prog[title]={cards:{'n:<id>'|'e:<id>':{st,step,ivl,ease,lapses,due,seen,b}}, quiz:{right,total}, day:{k,n,r,xn}, study:{ids}}`. Alte Leitner-Einträge rechnet `normCard()` um. Export/Import als `wg-progress`-Datei; beim Zusammenführen gewinnt pro Karte der Eintrag mit mehr `seen`.
- **PWA (§37):** `manifest.webmanifest`, `icons/`, `sw.js` (nur unter http/https). Neue Version meldet Band `#upd`; ☰ „Check for updates“ / „Reload app files“. **`stamp_sw.py` muss nach jeder Änderung an index.html/Manifest/Symbolen laufen.** Katalogquelle: als Web-Seite die eigene Adresse, als lokale Datei `raw.githubusercontent.com/HolgerBuick/colab-knowledge-graph/main/learning-app/datasets/` (`GH_BASE`). Installationshilfe: Band `#inst` / Dialog `#dInst`.
- **Heute und Lernsitzung (§40, §54):** Startseite Today (`showToday`, `deckInfo`) mit klickbaren Zählern (`data-lonly`, `data-slist`). Einheitliche Lernsitzung (`showLearn`, `startLearn`, `learnStep`, `learnAnswer`, `gradeCard`, `buildQueue`), höchstens 20 Karten, falsche kommen am Ende wieder. Untere Leiste: Today · Outline · Details · Learn. Quiz (🎲) und Karteikarten (🃏) bleiben eigene Modi.
- **Spaced Repetition (§42):** Anki-V2-Verfahren in `schedule(card,rating)` (1 Again, 2 Hard, 3 Good, 4 Easy; Lernschritte 1 und 10 Min., Start-Leichtigkeit 250 %). Einstellungen `srs` (`sanitizeSrs`, ☰ „Study settings“, `#dSrs`, §55): Ziel, neue Karten/Tag, Wiederholungen/Tag, Schritte, Voreinstellungen (`data-preset`), Feinwerte im zugeklappten `.adv`. Lerntag beginnt um 4 Uhr (`dayStart`). `FUZZ` lässt sich in Tests abschalten.
- **Vier Lernarten (`learnMode`, `LMODE_INFO`):** Cards + questions (Standard), Flashcards only, Questions only, **Type the answer** (`learnType`, `typedOk`, `maskName`). Knopf „↶ Undo last answer“ (`snapState`, `undo`, `restoreData`).
- **Studienliste (§41, §45):** `prog[title].study`, `studySet`, `toggleOne`, `toggleBranch`, Seite „★ My study list“ (`showStudy`), Bereich „My study list“ in Learn/Karten/Quiz (`scopeOptions`, `cardList('list')`: Verbindungen nur, wenn beide Enden gewählt). Auswahlmodus im Baum (`#bSel`), Sternfilter `#bStar`.
- **Auswahl und Navigation (2026-12-09):** Ein Datensatz ist "geöffnet" (`curTitle`). `switchTo(title)` wechselt ihn ohne die Ansicht zu ändern (`load(d,noSave,keep)`); Today-Karten haben Knöpfe Learn/Browse/Flashcards/Quiz/Practice (`data-deckact`, `DECK_ACT`). Learn, Flashcards, Quiz und Practice haben alle dieselbe Auswahlleiste `scopeBarHtml()` (Datensatz-Auswahl `#sb_ds`, Strukturen-Suchfeld `#sb_t` mit Liste `#sb_l`, ✕ `#sb_x`; Handler delegiert am document; `sbPick` setzt `selId` und Bereich "branch", `rerenderView` zeichnet die aktuelle Seite neu). Titel in der Kopfzeile öffnet die Bibliothek. Verlaufseinträge (`pushView`) tragen den Datensatz (`t`); `restoreView` wechselt bei Zurück auch den Datensatz. Test: `test_navigation.py`.
- **Detailseiten (§50, §53):** Reihenfolge Titel + „Part of“, Lernknöpfe, Function, Etymology, Bilder, „Consists of“ (`.chips`), Verbindungen (`connRows`: „Leads to →“ / „Comes from ←“), Edit (zugeklappt: `.dsec.ed>summary` anklicken), Quiz. Verbindungsseite mit „Follow the path“ (`pathRows`).
- **Extras (§53):** Gliederungsfilter (`#tq`, `#tf`), eigene Notiz `note`, Theme Auto/Hell/Dunkel, Verlauf `hist` (Tagesziel, Serie, Kalender), „⏩ Study ahead“. Menü ☰ in Gruppen (`.mh`/`.mg`); Tests klicken `#bCards`, `#bRand`, `#bSel`, `#bStar` und `[data-m=…]` (Menüpunkte nie hinter einem Einklapp-Element verstecken).
- **Bilderspeicher (2026-12-10):** Ein Bild liegt unter seiner Web-Adresse, einmal, egal wie viele Datensätze es nutzen (keine Vermischung). Ort: Browser (IndexedDB `wg_images`, Standard) oder ein vom Nutzer gewählter Ordner (z. B. SD-Karte) über `showDirectoryPicker` wie in der Koran-App; Dateiname = Hash der Adresse (`hashUrl`, 28 Hex) + Endung. Code: `IMGB.db`/`IMGB.dir`, `IMG`, `imgMove`, `imgUnused`, Dialog `#dImgSt` (☰ → Image storage). Wechsel des Ortes verschiebt die Bilder (Quelle erst nach sicherer Kopie löschen). Löscht man einen Datensatz, bleiben die Bilder; „Remove unused images“ löscht nur Bilder, die kein Datensatz der Bibliothek (inkl. Sicherungskopien) nutzt, und nur Dateien mit unserem Namensmuster. Test: `test_image_storage.py` (Ordner per OPFS gemockt, braucht http). Echte SD-Karte nie geprüft.
- **Bilder (§43, §44):** `figHtml`, Frage „Which structure is shown in this image?“, Bild-Vorderseite bei Karten. „Suggest images“ fragt parallel `IMG_SRC` ab: `wikidata`, `commons`, `wellcome` (nur offene Lizenzen, Lizenz und Link im `credit`; Openverse wurde entfernt). **Wellcome liefert als `thumbnail.url` eine `info.json`-Adresse; die App baut daraus `…/full/!320,320/0/default.jpg` und `!800,800` (Fix vom 2026-12-09, auf dem Handy noch unbestätigt).** Keine erfundenen Bild-URLs; Pexels/Unsplash/Pixabay bewusst nicht.

## 4. Datenmodell und Regeln (wichtig, hier gab es Fehler)

- Knoten: `id, name, parent, etymology, function, images[], note`. Kanten: `id, from, to, name, etymology, function, images[], note`.
- **„Enthält / Teil von“ gehört nur in `parent` (Baum), niemals in eine Kante.** Kanten sind echte Verbindungen (Bahnen, Flüsse) zwischen getrennten Strukturen. Datencheck der App und `build_dataset.py` melden Verstöße.
- Verweise auf Strukturen außerhalb der geladenen Datei bleiben erhalten („not loaded“).
- Offen: optionales `type` an Kanten, `synonyms` für die Suche. Brücke zur Wissensdatenbank: `parent` ↔ `part_of`.

## 5. Datensätze

**Human Nervous System** (488 Strukturen, 159 Verbindungen), **Human Cardiovascular System** (445/246), **Cell Biology** (337/101), **Human Skeletal System** (337/54; Verbindungen = Gelenke und Knochenbildungswege). Inhalte aus Fachwissen, **nicht gegen ein Lehrbuch geprüft**; von Holger gemeldete Fehler in den Textquellen korrigieren.

- Quelle: `learning-app/datasets/<name>/*.txt` (eine Struktur pro Zeile `id | Name | Etymologie | Funktion`, Einrückung = Unterstruktur, `@ parent_id`, `edges.txt` mit `von > nach | Name | Etymologie | Funktion`).
- `python3 learning-app/datasets/build_dataset.py [name]` prüft und schreibt die JSON (bricht bei Fehlern ab); danach `build_catalog.py` für `index.json`. Neuer Datensatz: Eintrag in `DATASETS`, Quellordner, Test nach dem Muster `test_cardiovascular.py`.

## 6. Befehle

```
for t in learning-app/tests/test_*.py; do python3 $t | tail -1; done   # 22 Testdateien (neue Tests pinnen `extraQ=false`, wenn sie vier Antwortknöpfe erwarten), jede endet mit "FAILED: none"
python3 learning-app/datasets/build_dataset.py
python3 learning-app/datasets/build_catalog.py
python3 learning-app/stamp_sw.py        # nach JEDER Änderung an index.html/Manifest/Symbolen
python3 tools/validate_knowledge_graph_2.py GRAPH SCHEMA   # Wissensdatenbank
```

- Tests nutzen Playwright/Chromium (390×800) und lesen `learning-app/index.html` direkt; Test-Karte: `tests/fixtures/brain_example.json`.
- Nach Speicheränderungen vor `reload` `kvGet('last')` abwarten; nach Dialog-Schließen `wait_for_timeout(500)` (asynchrones `history.back()`).
- Falls Playwright fehlt: `pip install playwright`, dann Browser verlinken: `ln -s /opt/pw-browsers/chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-<Nummer aus der Fehlermeldung>`. `test_offline_images` hängt beim ersten Lauf manchmal; wiederholen.

## 7. Bekannte Grenzen

- Die Arbeitsumgebung erreicht GitHub, aber **nicht** Wikimedia, Wellcome, Crossref, Europe PMC, `*.github.io`. Bildquellen sind nur mit Mocks getestet, GitHub Pages und das echte Handy nie geprüft. Nicht getestet: echtes Android, iPhone, Speichergrenzen, `showSaveFilePicker`.
- Chat-Vorschau („Artefakt“, Slug `198d6a45-9b5e-472d-b5cf-597fbbc4f4aa`): sandboxed, kein `confirm/alert`, keine Remote-Bilder; deshalb `ask()`, „Copy JSON“, `saveText()`. Neu veröffentlichen nur mit `publish_files` (Slug und aktuelle `base_version`).

## 8. Offen / nächste Schritte

1. Holger lernt mit den Datensätzen und meldet Fehler; Bilder (Wellcome, Commons) und die neuen Spiele auf dem Handy bestätigen.
2. Praxis-Spiele (`showPractice`: „Match pairs“, „Order the path“, ☰ → Practice games) ändern den Kartenplan nicht; mögliche Erweiterung: Ergebnisse in den Verlauf (`hist`) zählen.
3. Fachliche Prüfung der vier Datensätze gegen ein Lehrbuch (alles aus Fachwissen). Kurze Funktionstexte wurden am 2026-12-09 auf volle Sätze erweitert; Verbindungstexte sind teils noch kurz.
4. Phase 3: Mehrdatei-Themen mit globalen IDs, Synonyme/Suche, `type` an Kanten. Weitere Themen: Muskeln, Atmung, Verdauung als eigene Quellordner (Muster: `datasets/skeletal/`, Test `test_skeletal.py`).
5. Android-APK nur falls der Browser-Speicher nicht reicht.

## 9. Start einer neuen Sitzung

1. `git pull`, diese Datei lesen, Tests laufen lassen (Abschnitt 6).
2. Holger kurz sagen, was ansteht, und anfangen; nur bei echten Weggabelungen fragen.
3. Am Ende neue Entscheidungen in `ENTSCHEIDUNGEN.md` ergänzen und diese Datei aktuell halten (keine Chronik mehr führen; Git-Log genügt).
