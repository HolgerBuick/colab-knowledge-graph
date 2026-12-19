# STAND — aktueller Arbeitsstand

Kurz halten und am Ende jeder Sitzung aktualisieren. Dauerhafte Regeln stehen in `CLAUDE.md`, Gründe in `ENTSCHEIDUNGEN.md`.

## Zuletzt gemacht
- 2026-12-09: Pokémon Garden ausgelagert; einheitliche Auswahlleiste und Today-Knöpfe; Skeletal-Datensatz; Praxis-Spiele.
- 2026-12-10: CLAUDE.md gekürzt, Aufbau-Details nach `learning-app/ARCHITEKTUR.md`, diese Datei angelegt.

- 2026-12-10: Bilderspeicher (Browser oder Ordner/SD-Karte, unbenutzte Bilder entfernen); vier neue Lernmethoden. Beides auf dem Handy noch ungeprüft.
- 2026-12-11: Gesamt-Review: Sicherung von allem (Datei, Teilen, Wiederherstellen), Schnellrunde, 7-Tage-Vorschau, „Forgotten most often“ → Studienliste, Aussprache 🔊, Textgröße, bessere Suche, Quiz-Rückmeldung, Tastatur, Fehlerbehebungen (Quizfragen mit zwei richtigen Antworten, Namen mit `<`, Zählung Today, Serie bei Zeitumstellung, Karten nach Löschen); 122 Verbindungstexte und schwache Herkunftsangaben verbessert. Test `test_review.py`. Auf dem Handy noch ungeprüft.

- 2026-12-19: App teilen (☰ → „Share this app with someone“: Link, Teilen-Menü, Kopieren). Auf dem Handy ungeprüft.

## Offen / nächste Schritte

1. Holger lernt mit den Datensätzen und meldet Fehler; Bilder (Wellcome, Commons) und die neuen Spiele auf dem Handy bestätigen.
2. Auf dem Handy prüfen: „Back up everything“ und „Share backup“ (wohin speichert Android?), Wiederherstellen auf einem zweiten Gerät, Aussprache 🔊, Schnellrunde, Textgröße.
3. Fachliche Prüfung der vier Datensätze gegen ein Lehrbuch (alles aus Fachwissen). Funktionstexte (2026-12-09) und kurze Verbindungstexte (2026-12-11) sind erweitert. Auf dem Handy: Katalog → „Get again“, damit die neuen Texte ankommen.
4. Praxis-Spiele (Match pairs, Order the path, Speed round) ändern den Kartenplan nicht; mögliche Erweiterung: Ergebnisse in den Verlauf (`hist`) zählen. Weitere Ideen: Synonyme in der Suche, Sicherung automatisch in den gewählten Bilder-Ordner (SD-Karte) schreiben.
5. Phase 3: Mehrdatei-Themen mit globalen IDs, Synonyme/Suche, `type` an Kanten. Weitere Themen: Muskeln, Atmung, Verdauung als eigene Quellordner (Muster: `datasets/skeletal/`, Test `test_skeletal.py`).
6. Android-APK nur falls der Browser-Speicher nicht reicht.
