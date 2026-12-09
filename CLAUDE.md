# CLAUDE.md — Übergabe und Arbeitsregeln

Claude Code liest diese Datei beim Start automatisch. Sie ist die **aktuelle Kurzfassung**. Die lange Entstehungsgeschichte steht in `MASTER_DEVELOPMENT_PLAN.md` (Abschnitte 1 bis 41), Details zur Lern-App in `learning-app/KONZEPT.md` und `learning-app/REVIEW.md`.

Stand: 2026-12-08 (nach Umbau der Bibliothek; Commit siehe `git log`).

## 1. Mit wem du arbeitest

- **Holger**, kein Programmierer, schreibt Deutsch, arbeitet meist am Handy (Android; iPhone später). Antworte auf Deutsch, kurz und handytauglich, ohne Fachjargon.
- Du übernimmst Architektur und Programmierung und **schlägst selbst sinnvolle nächste Schritte vor**. Er will echte Ergebnisse, keine Pläne ohne Umsetzung.
- Er kopiert nichts von Hand zusammen. Liefere fertige Dateien, committe und pushe auf den Branch dieser Sitzung (Vorgabe der Sitzung, nicht hier festgelegt). Nach `main` kommt es erst, wenn Holger es ausdrücklich erlaubt (Merge oder Pull Request); GitHub Pages liest `main`. Das Repository ist öffentlich. Keine Fragmente zum Selbst-Kombinieren.
- Prüfe vor jeder Fertigmeldung wirklich (Tests laufen lassen, im Browser ansehen). Sage offen, was **nicht** geprüft werden konnte.
- Inhalte und Oberfläche der App sind **englisch**. Gespräch und interne Doku (`KONZEPT.md`, `REVIEW.md`, Masterplan-Ergänzungen) sind deutsch.

## 2. Zwei getrennte Anwendungen (Entscheidung vom 2026-12-08)

1. **Lern-App** in `learning-app/` — **hat Vorrang**. Handy-App zum Lernen von Anatomie und Physiologie, Nachfolger von PhysioApp 4 (`learning-app/PhysioApp4_original.html`, unverändert, nur Referenz).
2. **Wissensdatenbank** (Knowledge Graph 2.0: Aussagen mit Quellen und Belegen) — pausiert. Dateien: `schemas/`, `data/`, `tools/`, `tests/`, `docs/`, `Knowledge_Graph_2_Starter*`, Notebook. Das Colab-Notebook bleibt unverändert als Archiv; Entwicklung läuft direkt hier im Repository.

## 3. Lern-App: Aufbau

- **Eine einzige Datei `learning-app/index.html`** (Vanilla JS, kein Build-Schritt, läuft offline). Globaler Zustand: `data, N, E, kids, selId, selE, curTitle, lib, prog, cs`.
- Funktionen: Gliederungsbaum, Detailansicht, Quiz aus dem Graphen (`questions()`; falsche Antworten teils aus der Nachbarschaft), Karteikarten mit Spaced Repetition nach Anki-Art (`cardList()`, `schedule()`; Details unten bei „Spaced Repetition“, Sitzung höchstens 20 Karten), Fortschritt, Bildvorschläge von Wikimedia Commons mit Offline-Speicher, Bearbeiten, Suche, KI-Prompt-Generator, Import (mehrere Dateien) und Export.
- **Speicher:** IndexedDB `wg_main`/Store `kv` mit den Schlüsseln `g:<Titel>` (Graph), `prog`, `last`, `lastExport`, `firstUse`, `migrated`. Alte localStorage-Daten werden einmal kopiert und nicht gelöscht. Fällt IndexedDB aus, nutzt die App localStorage und zeigt ein Warnband. Schreibfehler zeigen immer das rote Band `#warn`. Bilder: IndexedDB `wg_images`.
- **Fortschritt** je Graphtitel: `prog[title]={cards:{'n:<id>'|'e:<id>':{st,step,ivl,ease,lapses,due,seen,b}}, quiz:{right,total}, day:{k,n,r,xn}}` (alte Leitner-Einträge `{b,due,seen}` werden von `normCard()` beim Lesen umgerechnet). Export/Import als `wg-progress`-Datei; beim Zusammenführen gewinnt pro Karte der Eintrag mit mehr `seen`.
- **Kein eingebauter Datensatz mehr (Entscheidung vom 2026-12-08).** `index.html` enthält keine Daten; die App startet leer (`showEmpty()`, Startansicht mit Import-Knopf). Datensätze sind JSON-Dateien (`learning-app/datasets/*.json`) und kommen über ☰ → „Import dataset" in die Bibliothek (`importTexts`, `addDataset`). Gleicher Titel: Ersetzen (alte Kopie bleibt als „<Titel> (backup <Datum>)", Fortschritt wird mitkopiert), beide behalten oder überspringen. **Was auf dem Handy liegt, gehört dem Nutzer; keine automatische Zusammenführung** mit neuen Versionen (bewusst, wegen Konflikten mit eigenen Änderungen und Bilderlinks). Menüpunkte ohne geöffneten Datensatz zeigen nur einen Hinweis (`need()`).
- **Katalog und Web-App (2026-12-08):** `datasets/index.json` listet die Datensätze; ☰ → „Dataset catalog" (`openCatalog`, `addFromCatalog`) lädt sie von der eigenen Adresse und nutzt `importTexts`. `manifest.webmanifest`, `icons/`, `sw.js` machen die App installierbar und offline-fähig (Service Worker nur unter http/https, nie bei `file://`). Neue Version meldet das Band `#upd` (Prüfung beim Start, beim Zurückkehren in die App und alle 30 Minuten; ☰ → „Check for updates“ prüft sofort, ☰ → „Reload app files“ löscht die gespeicherten App-Dateien als Notlösung, Daten bleiben); dafür muss `stamp_sw.py` nach Änderungen laufen. Test: `test_catalog.py`. **Quelle des Katalogs:** als Web-Seite geöffnet von der eigenen Adresse (`datasets/`), als lokale Datei direkt von `raw.githubusercontent.com/HolgerBuick/colab-knowledge-graph/main/learning-app/datasets/` (`GH_BASE`; CORS ist dort offen). Auch im Import-Dialog gibt es „From GitHub catalog". **Installationshilfe:** Band `#inst` (nur im Browser, nicht in der installierten App und nicht bei `file://`) mit „How?" → Dialog `#dInst` mit Schritten für Android, iPhone und Computer, echter Knopf „Install now" wenn der Browser `beforeinstallprompt` liefert; Schließen merkt sich `kv instHint`; Menüeintrag „Install app" bleibt erreichbar.
- **Phase 2 (2026-12-08):** Startseite **Today** (`showToday`, `deckInfo`): zeigt je gespeichertem Datensatz fällige/neue Karten, Fortschrittsbalken und „Learn"; die App startet damit, sobald ein Datensatz da ist (leere Bibliothek: Importbildschirm). **Einheitliche Lernsitzung** (`showLearn`, `startLearn`, `learnStep`, `learnAnswer`, `learnNext`, `gradeCard`): bis zu 20 fällige Karten gemischt; schon gesehene Karten kommen als Multiple-Choice-Frage (`questionFor`), neue Karten und Wiederholungen als Karteikarte; Antworten zählen für Karte (Leitner) und Quiz-Statistik zugleich; falsch beantwortete Karten kommen am Ende der Sitzung wieder. Untere Leiste: Today · Outline · Details · Learn (auf breiten Bildschirmen Knöpfe 🏠 🎓 im Kopf). Quiz (🎲) und Karteikarten (🃏) bleiben als eigene Modi. Test: `test_learn.py`.
- **Lernauswahl und Wege (2026-12-08, §41):** *Studienliste* je Datensatz (`prog[title].study={ids:[…]}`, `studySet`, `toggleBranch`, `hasList`): Auswahlmodus im Gliederungsbaum (☑ im Kopf; **Tippen wählt nur diese Struktur** (`toggleOne`), der Knopf „＋n“ an Zeilen mit Unterstrukturen nimmt alles darunter mit oder heraus (`toggleBranch`, `data-branch`); Leiste unten mit Zähler, Alle/Keine/Done), Strukturseite: „Add to study list“ (nur diese) und „Add with substructures“, Stern im Baum. Bereich „My study list" in Learn, Karteikarten und Quiz (`scopeOptions`); Karten der Liste: Strukturen der Liste, Verbindungen nur wenn **beide** Enden gewählt (`cardList('list')`); Today und `deckInfo` zählen die Liste, wenn sie aktiv ist (`cardScope==='list'`); Fortschritts-Import übernimmt eine Liste, wenn lokal keine existiert. **Verbindungen:** Strukturseite gruppiert „Leads to →" / „Comes from ←" mit großem Knopf direkt zur Struktur am anderen Ende und ⓘ für die Verbindung (`connRows`); Verbindungsseite hat große Knöpfe für Anfang und Ende und „Follow the path" mit nächsten und vorherigen Schritten (`pathRows`). **Brücke Struktur ↔ Lernen:** „🎓 Learn this" auf der Strukturseite (Bereich Auswahl + Unterstrukturen), „📍 In outline" in der Lernsitzung (`lshow`), Zusammenfassung „Look these up" mit Links zu verfehlten Karten. Test: `test_study.py`.
- **Spaced Repetition (2026-12-08, Masterplan §42):** Anki-V2-Verfahren in `schedule(card,rating)`; Bewertung 1 Again, 2 Hard, 3 Good, 4 Easy. Neue Karten durchlaufen Lernschritte (1 und 10 Min.), dann Wiederholung mit Intervall × Leichtigkeit (`ease`, Start 250 %); Again bei Wiederholung = Lapse, Relearning-Schritt 10 Min. Einstellungen `srs` (kv-Schlüssel `srs`, ☰ → „Study settings“, `sanitizeSrs`): neue Karten/Tag (20), Wiederholungen/Tag (200), Schritte, Start-Intervalle. Lerntag beginnt um 4 Uhr (`dayStart`); Tageszähler `prog[title].day`; „＋ 20 more new cards“ erhöht `day.xn`. Vier Knöpfe mit Zeitvorschau (`rateBar`, `previewLabels`, Attribute `data-crate`/`data-lrate`). **Lernsitzung, drei Arten (`learnMode`, Auswahl „How to learn“, `localStorage wg_lmode`):** „Cards + questions“ (Standard: neue Karte zuerst als Karteikarte; kommt sie nach der Bewertung wieder oder ist schon in Wiederholung, als Multiple-Choice-Frage), „Flashcards only“, „Questions only“ (auch neue Karten als Frage). Bei einer Frage: falsch = Again sofort, richtig = Hard/Good/Easy. **Rückgängig:** Vor jeder Antwort wird ein Schnappschuss von Kartendaten, Tageszähler, Quiz-Statistik und Sitzung gemacht (`snapState`); der Knopf „↶ Undo last answer“ (`undo`, `restoreData`) stellt die letzte Antwort wieder her, in Lernsitzung und Karteikarten. `FUZZ` (Zufallsstreuung ab 3 Tage) lässt sich in Tests ausschalten. `b` bleibt als grobe Reife (`boxOf`) für alte Dateien erhalten. Test: `test_srs.py`.
- **Bilder im Lernen (2026-12-08, §43):** `figHtml(img)` zeigt das erste Bild eines Eintrags (ohne Bildunterschrift, die könnte die Antwort verraten). Karteikarten-Rückseite (`cardBack`) zeigt das Bild; `questions()` erzeugt für Strukturen mit Bild die Frage „Which structure is shown in this image?“ (Feld `img:true`); `questionFor` wählt sie in etwa jeder zweiten Runde. Gilt für Lernsitzung, Quiz und Karteikarten (`hydrateImgs()` nach dem Zeichnen, Offline-Speicher wird genutzt). Karten von Strukturen mit Bild zeigen in etwa jeder zweiten Runde zuerst das Bild („Which structure is this?“, `markImgFront`, `c.imgFront`); die Rückseite nennt dann den Namen (`backOf`). Test: `test_learn_images.py`. Die Datensätze enthalten noch keine Bilder; sie kommen über „Suggest images“.
- **Bildquellen (2026-12-08, §44):** „Suggest images“ fragt drei Quellen ohne Konto und ohne Schlüssel parallel ab (`IMG_SRC`: `wikidata` = P18-Bild genau dieser Struktur, `commons` = Dateisuche, `wellcome` = Wellcome Collection, historische Anatomie-Zeichnungen, nur offene Lizenzen pdm/cc0/cc-by/cc-by-sa, Lizenz und Link im `credit`; **Openverse wurde am 2026-12-09 entfernt, weil es auf Holgers Handy nicht funktionierte**). Auswahl im Dialog (`#sSrc`, `localStorage wg_imgsrc`), ausgefallene Quellen werden gemeldet, die anderen trotzdem gezeigt. Bewusst nicht: Pexels, Unsplash, Pixabay (API-Schlüssel nötig, Stockfotos ohne Anatomie, Lizenzregeln). Alle APIs sind von der Arbeitsumgebung aus nicht erreichbar (Wellcome-Antwortform aus dem Gedächtnis gebaut, auf dem Handy noch unbestätigt); Test `test_image_sources.py` nutzt Mocks, echte Antworten sind **nicht** bestätigt.
- **Studienliste verwalten (2026-12-08, §45):** Seite „★ My study list“ (`showStudy`, ☰-Menü, Knopf „List“ in der Auswahlleiste): zeigt alle gewählten Strukturen in Baumreihenfolge, ✕ entfernt genau eine Struktur (`data-unstudy`), „Learn this list“, „Choose in outline“, „Clear list“. Stern-Knopf ★ im Gliederungskopf (`#bStar`, `treeOnly`, `treeVis`) zeigt den Baum nur mit der Liste und den Wegen dorthin. Ansicht `k:'s'` für die Zurück-Taste. Test: `test_study_manage.py`.
- **Übersicht (2026-12-08, §47):** Menü ☰ ist in Gruppen gegliedert (Learn, Datasets, Edit, Backup, Images and tools; zweispaltig, Klassen `.mh`/`.mg`); neuer Eintrag „Quiz“. Gliederungsbereich: Titelzeile, darunter Werkzeugzeile `.tools` (☑ Choose, ★ List, 🃏, 🎲, ⊞, ⊟); im Baum zeigt ein Zahlenkreis `.cnt` die Zahl der Unterstrukturen (`descN`). Tests klicken weiter `#bCards`, `#bRand`, `#bSel`, `#bStar` und `[data-m=…]` (Menüpunkte nie hinter einem Einklapp-Element verstecken).
- **Detailseite (2026-12-08, §50):** Reihenfolge der Strukturseite: Titel + „Part of“ (Link zur Elternstruktur, Pfad steht oben), Lernknöpfe, **Function**, Etymology (nur wenn vorhanden), Bilder, „Consists of“ als Chips (`.chips`), Verbindungen, **Edit-Gruppe ganz unten**, Quiz. Verbindungsseite entsprechend: Connects, Function, Etymology, Bilder, Weg, Edit.
- **Extras (2026-12-08, §53):** Gliederungsfilter (`#tq` Text, `#tf` Auswahl: ohne Funktion/Etymologie/Bild, mit Bild/Notiz; `treeQ`, `treeF`, `FILTERS`, in `renderTree`); eigene Notiz `note` an Strukturen/Verbindungen (Edit-Formular `f_note`, Detailseite, Kartenrückseite „My note“); Theme Auto/Hell/Dunkel (`cycleTheme`, `localStorage wg_theme`, `html[data-theme]`, Menü `#mTheme`); Verlauf `hist` (kv-Schlüssel `hist`, `dayKey`, `todayCount`, `streakDays`, `histBump` in `gradeCard`, Undo stellt ihn zurück): Tagesziel `srs.goal` (Standard 20) und Serie auf Today, Kalender „Last 28 days“ in Progress; „⏩ Study ahead“ (`buildAhead`, `learnAhead`, `deckInfo.ahead`, `data-ahead`) wenn nichts fällig ist; Detailseiten mit einklappbaren `<details class="dsec">` (Edit ist **zugeklappt**: Tests klicken zuerst `.dsec.ed>summary`). Test: `test_extras.py`.
- **Today-Zähler und Zellbiologie (2026-12-08, §54):** Die Zähler „n new / n learning / n to review“ und „★ study list“ auf Today sind Knöpfe (`data-lonly="Titel|new|learning|review"` startet eine Sitzung nur mit dieser Kartenart, `learnOnly` in `buildQueue`; `data-slist` öffnet die Studienliste); Zähler mit 0 sind abgeblendet (`.tag.off`), „open“ ist nur noch Text. Neuer Datensatz **Cell Biology** (`datasets/cell_biology/`, 337 Strukturen, 101 Verbindungen, `cell-biology.json`; aus Fachwissen, nicht gegen ein Lehrbuch geprüft). Test: `test_cell_biology.py`.
- **Einstellungen neu geordnet, vierte Lernart (2026-12-08, §55):** Dialog „Study settings“ (`#dSrs`) in drei Gruppen `.sgrp`: 1 Lernart (`#s_mode`, Erklärung `LMODE_INFO`), 2 Pro Tag (Ziel, neue Karten, Wiederholungen), 3 Abstände (gelten für Karteikarten **und** Fragen, eine Planung pro Karte; Voreinstellungen Relaxed/Standard/Exam soon über `data-preset`; Feinwerte in zugeklapptem `.adv`, `openSrs` klappt zu, Tests klicken `.adv>summary`). Neue Lernart **„Type the answer“** (`learnMode==='type'`, Schritt `mode:'t'`, `learnType`, `typedOk` mit Tippfehler-Toleranz, `maskName` blendet den Namen im Funktionstext aus; richtig → Hard/Good/Easy, falsch → Again; Verbindungen kommen als Fragen). Test: `test_methods.py`.
- `html[data-ready]` wird gesetzt, wenn der Start fertig ist (Tests warten darauf).

## 4. Datenmodell und Regeln (wichtig, hier gab es Fehler)

- Knoten: `id, name, parent, etymology, function, images[]`. Kanten: `id, from, to, name, etymology, function, images[]`.
- **„Enthält / Teil von" gehört nur in `parent` (Baum), niemals in eine Kante.** Kanten sind echte Verbindungen (Bahnen, Flüsse) zwischen getrennten Strukturen. Der Datencheck der App und `build_dataset.py` melden Verstöße (verschachtelte Enden, Namen wie „contains", „part of").
- Verweise auf Strukturen außerhalb der geladenen Datei bleiben erhalten („not loaded") und werden nicht gelöscht. Das ist die Grundlage für Themen aus mehreren Dateien.
- Keine erfundenen Bild-URLs. Bilder nur aus echten, geprüften Quellen oder über „Suggest images".
- Vokabular noch offen: optionales `type` an Kanten (Teil von / Lage / Verbindung), `synonyms` für die Suche. Brücke zur Wissensdatenbank: `parent` ↔ `part_of`.

## 5. Datensätze (Quellen als Textdateien)

Drei Datensätze (der dritte, **Cell Biology**, steht unten): **Human Nervous System** (`nervous_system/`, 488 Strukturen, 159 Verbindungen) und **Human Cardiovascular System** (`cardiovascular/`, 445 Strukturen, 246 Verbindungen: Herz, Gefäße, Blut, Reizleitung, Herzzyklus, EKG, Hämodynamik, Gerinnung, Regulation). Beschreibung unten gilt für beide; Aufruf `python3 learning-app/datasets/build_dataset.py [nervous_system|cardiovascular]` (ohne Namen: beide).

- Quelle: `learning-app/datasets/nervous_system/*.txt` (eine Struktur pro Zeile `id | Name | Etymologie | Funktion`, Einrückung = Unterstruktur, `@ parent_id` hängt Zeilen unter einen Eltern-Knoten, `edges.txt` für Verbindungen `von > nach | Name | Etymologie | Funktion`).
- `build_dataset.py` prüft und schreibt `nervous-system.json` bzw. `cardiovascular-system.json`. Der Bauer bricht bei Fehlern ab. Danach `build_catalog.py` laufen lassen, damit der Katalog (`index.json`) stimmt. Die Dateien werden in der App importiert, nicht eingebettet. Neuer Datensatz: Eintrag in `DATASETS` in `build_dataset.py`, Quellordner anlegen, Test nach dem Muster `test_cardiovascular.py`.
- Inhalte beider Datensätze sind aus Fachwissen geschrieben und **nicht gegen ein Lehrbuch geprüft**. Fehler, die Holger meldet, in den Textquellen korrigieren, neu bauen, einbetten, testen.
- Neue Themen (Muskeln, Skelett, Herz-Kreislauf) als eigene Quellordner nach demselben Muster anlegen.

## 6. Befehle

```
python3 learning-app/tests/test_app.py
python3 learning-app/tests/test_phase1.py
python3 learning-app/tests/test_offline_images.py
python3 learning-app/tests/test_nervous_system.py
python3 learning-app/tests/test_library.py
python3 learning-app/tests/test_catalog.py
python3 learning-app/tests/test_cardiovascular.py
python3 learning-app/tests/test_learn.py
python3 learning-app/tests/test_study.py
python3 learning-app/tests/test_srs.py
python3 learning-app/tests/test_learn_images.py
python3 learning-app/tests/test_image_sources.py
python3 learning-app/tests/test_study_manage.py
python3 learning-app/tests/test_extras.py
python3 learning-app/tests/test_cell_biology.py
python3 learning-app/tests/test_methods.py
python3 learning-app/datasets/build_dataset.py
python3 learning-app/datasets/build_catalog.py   # Katalog index.json nach jedem Datensatz-Neubau
python3 learning-app/stamp_sw.py                 # nach JEDER Aenderung an index.html/Manifest/Symbolen
```

- Tests nutzen Playwright mit Chromium (Handygröße 390×800), lesen `learning-app/index.html` direkt und enden mit `FAILED: none`. Die kleine Test-Karte liegt in `learning-app/tests/fixtures/brain_example.json`; die App selbst startet mit dem echten Datensatz.
- Nach jeder Speicheränderung vor `reload` `kvGet('last')` abwarten (Flush), sonst wird ein Test unzuverlässig.
- Wissensdatenbank: `python3 tools/validate_knowledge_graph_2.py GRAPH SCHEMA`, Adapter-Tests `tests/test_scholarly_source_adapter.py` (14 Tests, offline).

## 7. Bekannte Grenzen und Fallen

- Die Arbeitsumgebung erreicht GitHub, aber **nicht** Wikimedia, Crossref oder Europe PMC (Proxy 403). Der echte Bild-Download und die Literatursuche sind deshalb nur mit Mocks getestet. Auf Holgers Handy ist nichts davon bisher bestätigt (Bilder laden direkt oder über die Commons-API; eventuelle CORS-Probleme erst dort sichtbar).
- Nicht getestet: echtes Android-Gerät, Speichergrenzen dort, iPhone, `showSaveFilePicker` (auf Mobilgeräten vermutlich nicht verfügbar).
- Chat-Vorschau („Artefakt", Slug `198d6a45-9b5e-472d-b5cf-597fbbc4f4aa`, nur im Claude-Chat): sandboxed, kein `confirm/alert`, keine Remote-Bilder, Downloads nur über die `downloads`-Fähigkeit, localStorage unzuverlässig. Deshalb gibt es eigene Dialoge (`ask()`), „Copy JSON" und `saveText()`. Neu veröffentlichen nur mit `publish_files` (Slug und aktuelle `base_version`).
- Git: auf dem Sitzungs-Branch committen und pushen, nach `main` nur mit ausdrücklicher Erlaubnis von Holger (die Sitzung erlaubt sonst keinen anderen Branch); die Commit-Trailer (Co-Authored-By, Session) so setzen, wie die Sitzung es vorgibt.

## 8. Stand und nächste Schritte

Erledigt: Phase 1 (keine stillen Datenverluste, Datencheck, sichtbare Speicherfehler, IndexedDB mit Migration, Fortschritt Export/Import, Sicherungshinweis nach 14 Tagen), Offline-Bilder, Karteikarten und Fortschritt, Nervensystem-Datensatz (als JSON-Datei), Beispielgraph entfernt, Datencheck für „enthält als Kante", **Bibliothek umgebaut (kein eingebauter Datensatz, Import mehrerer Dateien, Sicherung beim Ersetzen)**.

Holger öffnet die App bisher als `index.html` über den Datei-Explorer des Handys (unsicher: Speicher kann dort verloren gehen). Sein Plan: Repository öffentlich stellen, GitHub Pages einschalten (Branch `main`, Ordner `/ (root)`), dann Startseite mit Katalog der Datensätze und installierbare Web-App (PWA, offline). Das Repository ist inzwischen **öffentlich**; ob Pages eingeschaltet ist, ist von der Arbeitsumgebung aus nicht prüfbar (Proxy sperrt `*.github.io`). Eine echte Android-App (APK) ist bewusst später, falls der Browser-Speicher nicht reicht; die HTML ließe sich einpacken.

Vorschlag in dieser Reihenfolge:

0. **Schritt 2 und 3 (Katalog, PWA) sind gebaut und lokal getestet** (Masterplan §37). Offen: GitHub Pages einschalten (Branch `main`, `/ (root)`), dann auf der echten Adresse und dem Handy prüfen. Ursprünglicher Plan: Katalog (`datasets/index.json`, Abruf von der eigenen Adresse, Speichern auf dem Gerät) und Startseite; dann PWA mit Service Worker (Offline, „Neue Version"-Hinweis), Manifest und Symbol. Auf Pages-Adresse und echtem Handy testen; hier nur gegen GitHub prüfbar.
1. **Holger lernt einige Tage** mit dem Datensatz und meldet Fehler. Dann korrigieren und Datensatz nachbessern; prüfen, ob die Bilder auf dem Handy laden.
2. **Phase 2 ist gebaut** (Masterplan §40: Today, einheitliche Lernsitzung, untere Navigation). Offen davon: auf dem echten Handy ausprobieren (Bedienung, Länge der Sitzung, Schriftgrößen); mögliche Verfeinerungen: Tagesziel/Serie, „Vorlernen" wenn nichts fällig ist, Sitzungslänge einstellbar.
3. **Phase 3:** Mehrdatei-Themen mit globalen IDs, Synonyme und bessere Suche, optionales `type` an Kanten.
4. **Phase 4:** Modulaufbau, optional gehostete Web-App (GitHub Pages) und Installierbarkeit (PWA).
5. Wissensdatenbank (pausiert): Validator-Regeln für `part_of`/`has_part`, Agent-Prompt, Nucleus-Pull-Request, Literatur-Adapter live testen, Abfrageskript (damit große Graphen nie komplett in einen Chat müssen). Siehe `MASTER_DEVELOPMENT_PLAN.md` Abschnitte 26–34 und `learning-app/REVIEW.md` Abschnitt 10.

## 9. Start einer neuen Sitzung

1. `git pull`, diese Datei lesen, bei Bedarf `learning-app/KONZEPT.md` und `learning-app/REVIEW.md`.
2. Alle sechzehn Testdateien (Abschnitt 6) laufen lassen, um den Ausgangszustand zu bestätigen. Falls Playwright fehlt: `pip install playwright`, dann den passenden Browser verlinken (`ln -s /opt/pw-browsers/chromium_headless_shell-1243 /opt/pw-browsers/chromium_headless_shell-<Nummer aus der Fehlermeldung>`). Ein Test (`test_offline_images`) bleibt beim ersten Lauf manchmal hängen; einfach wiederholen. In Tests vor `reload` kurz warten (`wait_for_timeout(500)`), weil das Schließen eines Dialogs asynchron `history.back()` ausführt.
3. Holger kurz sagen, was als Nächstes ansteht, und direkt anfangen; nur bei echten Weggabelungen fragen.
4. Am Ende Masterplan um einen kurzen Abschnitt ergänzen (Datum, was geändert, was offen).
