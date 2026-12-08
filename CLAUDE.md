# CLAUDE.md — Übergabe und Arbeitsregeln

Claude Code liest diese Datei beim Start automatisch. Sie ist die **aktuelle Kurzfassung**. Die lange Entstehungsgeschichte steht in `MASTER_DEVELOPMENT_PLAN.md` (Abschnitte 1 bis 34), Details zur Lern-App in `learning-app/KONZEPT.md` und `learning-app/REVIEW.md`.

Stand: 2026-12-08 (Commit `1e37a2b` und neuer).

## 1. Mit wem du arbeitest

- **Holger**, kein Programmierer, schreibt Deutsch, arbeitet meist am Handy (Android; iPhone später). Antworte auf Deutsch, kurz und handytauglich, ohne Fachjargon.
- Du übernimmst Architektur und Programmierung und **schlägst selbst sinnvolle nächste Schritte vor**. Er will echte Ergebnisse, keine Pläne ohne Umsetzung.
- Er kopiert nichts von Hand zusammen. Liefere fertige Dateien, committe und pushe auf `main` (Repository darf öffentlich sein). Keine Fragmente zum Selbst-Kombinieren.
- Prüfe vor jeder Fertigmeldung wirklich (Tests laufen lassen, im Browser ansehen). Sage offen, was **nicht** geprüft werden konnte.
- Inhalte und Oberfläche der App sind **englisch**. Gespräch und interne Doku (`KONZEPT.md`, `REVIEW.md`, Masterplan-Ergänzungen) sind deutsch.

## 2. Zwei getrennte Anwendungen (Entscheidung vom 2026-12-08)

1. **Lern-App** in `learning-app/` — **hat Vorrang**. Handy-App zum Lernen von Anatomie und Physiologie, Nachfolger von PhysioApp 4 (`learning-app/PhysioApp4_original.html`, unverändert, nur Referenz).
2. **Wissensdatenbank** (Knowledge Graph 2.0: Aussagen mit Quellen und Belegen) — pausiert. Dateien: `schemas/`, `data/`, `tools/`, `tests/`, `docs/`, `Knowledge_Graph_2_Starter*`, Notebook. Das Colab-Notebook bleibt unverändert als Archiv; Entwicklung läuft direkt hier im Repository.

## 3. Lern-App: Aufbau

- **Eine einzige Datei `learning-app/index.html`** (Vanilla JS, kein Build-Schritt, läuft offline). Globaler Zustand: `data, N, E, kids, selId, selE, curTitle, lib, prog, cs`.
- Funktionen: Gliederungsbaum, Detailansicht, Quiz aus dem Graphen (`questions()`; falsche Antworten teils aus der Nachbarschaft), Karteikarten nach Leitner (`cardList()`, Boxen 1–5, Abstände `GAP=[0,0,1,3,7,21]` Tage, Sitzung höchstens 20 Karten), Fortschritt, Bildvorschläge von Wikimedia Commons mit Offline-Speicher, Bearbeiten, Suche, KI-Prompt-Generator, Import/Export.
- **Speicher:** IndexedDB `wg_main`/Store `kv` mit den Schlüsseln `g:<Titel>` (Graph), `prog`, `last`, `lastExport`, `firstUse`, `migrated`. Alte localStorage-Daten werden einmal kopiert und nicht gelöscht. Fällt IndexedDB aus, nutzt die App localStorage und zeigt ein Warnband. Schreibfehler zeigen immer das rote Band `#warn`. Bilder: IndexedDB `wg_images`.
- **Fortschritt** je Graphtitel: `prog[title]={cards:{'n:<id>'|'e:<id>':{b,due,seen}}, quiz:{right,total}}`. Export/Import als `wg-progress`-Datei; beim Zusammenführen gewinnt pro Karte der Eintrag mit mehr `seen`.
- **Eingebauter Datensatz:** In `index.html` zwischen `/*DATASET-START*/` und `/*DATASET-END*/` steht `const BUILTIN=…`. **Nie von Hand ändern**, immer über `datasets/build_dataset.py --embed` erzeugen. Beim ersten Start wird er geladen; eigene gespeicherte Kopie hat danach Vorrang (Bibliothek → „Restore original").
- `html[data-ready]` wird gesetzt, wenn der Start fertig ist (Tests warten darauf).

## 4. Datenmodell und Regeln (wichtig, hier gab es Fehler)

- Knoten: `id, name, parent, etymology, function, images[]`. Kanten: `id, from, to, name, etymology, function, images[]`.
- **„Enthält / Teil von" gehört nur in `parent` (Baum), niemals in eine Kante.** Kanten sind echte Verbindungen (Bahnen, Flüsse) zwischen getrennten Strukturen. Der Datencheck der App und `build_dataset.py` melden Verstöße (verschachtelte Enden, Namen wie „contains", „part of").
- Verweise auf Strukturen außerhalb der geladenen Datei bleiben erhalten („not loaded") und werden nicht gelöscht. Das ist die Grundlage für Themen aus mehreren Dateien.
- Keine erfundenen Bild-URLs. Bilder nur aus echten, geprüften Quellen oder über „Suggest images".
- Vokabular noch offen: optionales `type` an Kanten (Teil von / Lage / Verbindung), `synonyms` für die Suche. Brücke zur Wissensdatenbank: `parent` ↔ `part_of`.

## 5. Datensatz „Human Nervous System"

- Quelle: `learning-app/datasets/nervous_system/*.txt` (eine Struktur pro Zeile `id | Name | Etymologie | Funktion`, Einrückung = Unterstruktur, `@ parent_id` hängt Zeilen unter einen Eltern-Knoten, `edges.txt` für Verbindungen `von > nach | Name | Etymologie | Funktion`).
- `python3 learning-app/datasets/build_dataset.py` prüft und schreibt `nervous-system.json` (488 Strukturen, 159 Verbindungen). Mit `--embed` zusätzlich in `index.html`. Der Bauer bricht bei Fehlern ab.
- Inhalte sind aus Fachwissen geschrieben und **nicht gegen ein Lehrbuch geprüft**. Fehler, die Holger meldet, in den Textquellen korrigieren, neu bauen, einbetten, testen.
- Neue Themen (Muskeln, Skelett, Herz-Kreislauf) als eigene Quellordner nach demselben Muster anlegen.

## 6. Befehle

```
python3 learning-app/tests/test_app.py
python3 learning-app/tests/test_phase1.py
python3 learning-app/tests/test_offline_images.py
python3 learning-app/tests/test_nervous_system.py
python3 learning-app/datasets/build_dataset.py --embed
```

- Tests nutzen Playwright mit Chromium (Handygröße 390×800), lesen `learning-app/index.html` direkt und enden mit `FAILED: none`. Die kleine Test-Karte liegt in `learning-app/tests/fixtures/brain_example.json`; die App selbst startet mit dem echten Datensatz.
- Nach jeder Speicheränderung vor `reload` `kvGet('last')` abwarten (Flush), sonst wird ein Test unzuverlässig.
- Wissensdatenbank: `python3 tools/validate_knowledge_graph_2.py GRAPH SCHEMA`, Adapter-Tests `tests/test_scholarly_source_adapter.py` (14 Tests, offline).

## 7. Bekannte Grenzen und Fallen

- Die Arbeitsumgebung erreicht GitHub, aber **nicht** Wikimedia, Crossref oder Europe PMC (Proxy 403). Der echte Bild-Download und die Literatursuche sind deshalb nur mit Mocks getestet. Auf Holgers Handy ist nichts davon bisher bestätigt (Bilder laden direkt oder über die Commons-API; eventuelle CORS-Probleme erst dort sichtbar).
- Nicht getestet: echtes Android-Gerät, Speichergrenzen dort, iPhone, `showSaveFilePicker` (auf Mobilgeräten vermutlich nicht verfügbar).
- Chat-Vorschau („Artefakt", Slug `198d6a45-9b5e-472d-b5cf-597fbbc4f4aa`, nur im Claude-Chat): sandboxed, kein `confirm/alert`, keine Remote-Bilder, Downloads nur über die `downloads`-Fähigkeit, localStorage unzuverlässig. Deshalb gibt es eigene Dialoge (`ask()`), „Copy JSON" und `saveText()`. Neu veröffentlichen nur mit `publish_files` (Slug und aktuelle `base_version`).
- Git: auf `main` committen und pushen; die Commit-Trailer (Co-Authored-By, Session) so setzen, wie die Sitzung es vorgibt.

## 8. Stand und nächste Schritte

Erledigt: Phase 1 (keine stillen Datenverluste, Datencheck, sichtbare Speicherfehler, IndexedDB mit Migration, Fortschritt Export/Import, Sicherungshinweis nach 14 Tagen), Offline-Bilder, Karteikarten und Fortschritt, Nervensystem-Datensatz eingebaut, Beispielgraph entfernt, Datencheck für „enthält als Kante".

Vorschlag in dieser Reihenfolge:

1. **Holger lernt einige Tage** mit dem Datensatz und meldet Fehler. Dann korrigieren und Datensatz nachbessern; prüfen, ob die Bilder auf dem Handy laden.
2. **Phase 2:** einheitliche Lernsitzung (Quiz und Karten zusammen), Startseite „Heute" (fällige Karten, Fortschritt), untere Navigation.
3. **Phase 3:** Mehrdatei-Themen mit globalen IDs, Synonyme und bessere Suche, optionales `type` an Kanten.
4. **Phase 4:** Modulaufbau, optional gehostete Web-App (GitHub Pages) und Installierbarkeit (PWA).
5. Wissensdatenbank (pausiert): Validator-Regeln für `part_of`/`has_part`, Agent-Prompt, Nucleus-Pull-Request, Literatur-Adapter live testen, Abfrageskript (damit große Graphen nie komplett in einen Chat müssen). Siehe `MASTER_DEVELOPMENT_PLAN.md` Abschnitte 26–34 und `learning-app/REVIEW.md` Abschnitt 10.

## 9. Start einer neuen Sitzung

1. `git pull`, diese Datei lesen, bei Bedarf `learning-app/KONZEPT.md` und `learning-app/REVIEW.md`.
2. Alle vier Testdateien laufen lassen, um den Ausgangszustand zu bestätigen.
3. Holger kurz sagen, was als Nächstes ansteht, und direkt anfangen; nur bei echten Weggabelungen fragen.
4. Am Ende Masterplan um einen kurzen Abschnitt ergänzen (Datum, was geändert, was offen).
