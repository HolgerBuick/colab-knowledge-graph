# STAND — aktueller Arbeitsstand

Kurz halten und am Ende jeder Sitzung aktualisieren. Dauerhafte Regeln stehen in `CLAUDE.md`, Gründe in `ENTSCHEIDUNGEN.md`.

## Zuletzt gemacht
- 2026-12-09: Pokémon Garden ausgelagert; einheitliche Auswahlleiste und Today-Knöpfe; Skeletal-Datensatz; Praxis-Spiele.
- 2026-12-10: CLAUDE.md gekürzt, Aufbau-Details nach `learning-app/ARCHITEKTUR.md`, diese Datei angelegt.

- 2026-12-10: Bilderspeicher (Browser oder Ordner/SD-Karte, unbenutzte Bilder entfernen); vier neue Lernmethoden. Beides auf dem Handy noch ungeprüft.
- 2026-12-11: Gesamt-Review: Sicherung von allem (Datei, Teilen, Wiederherstellen), Schnellrunde, 7-Tage-Vorschau, „Forgotten most often“ → Studienliste, Aussprache 🔊, Textgröße, bessere Suche, Quiz-Rückmeldung, Tastatur, Fehlerbehebungen (Quizfragen mit zwei richtigen Antworten, Namen mit `<`, Zählung Today, Serie bei Zeitumstellung, Karten nach Löschen); 122 Verbindungstexte und schwache Herkunftsangaben verbessert. Test `test_review.py`. Auf dem Handy noch ungeprüft.

- 2026-12-19: App teilen (☰ → „Share this app with someone“: Link, Teilen-Menü, Kopieren). Auf dem Handy ungeprüft.

- 2026-12-23: Alle 1.607 Strukturen und 560 Verbindungen einmal durchgelesen: rund 45 Texte berichtigt, etwa 500 Herkunftsangaben mit Bedeutung ergänzt, Zweitnamen (`synonyms.txt`). App: Datensatz-Updates mit Erhalt eigener Einträge und Rückweg, Suche über alle Datensätze, Zweitnamen und US-Schreibweise, tägliche Sicherung in den gewählten Bilder-Ordner, Quiz und Spiele zählen für das Tagesziel. Test `test_update_search.py`. Auf dem Handy ungeprüft.
- 2026-12-23: Neuer Datensatz **Human Muscular System** (414/131), Test `test_muscular.py`. Aus Fachwissen, nicht gegen ein Lehrbuch geprüft.
- 2026-12-23: Neuer Datensatz **Human Respiratory System** (313/100), Test `test_respiratory.py`. Aus Fachwissen, nicht gegen ein Lehrbuch geprüft.
- 2026-12-23: Neuer Datensatz **Human Digestive System** (286/105), Test `test_digestive.py`. App für viele Datensätze: gemeinsames Tageslimit für neue Karten, Reihenfolge auf Today, „Next: …“ nach einer Lernrunde, Katalog über die volle Breite (`test_today_many.py`).
- 2026-12-23: Zweite Code-Durchsicht mit Korrekturen (`test_session.py`): „Next“ nach falsch getippter Antwort, Namen ähnlicher Strukturen gelten nicht mehr als Tippfehler, Lernrunde geht nach dem Nachschlagen weiter, neue Karten vom Überblick zum Detail, ungespeicherter Text im Bearbeiten-Formular bleibt, Zurücksetzen behält die Studienliste. Neuer Datensatz **Human Urinary System** (335/125), Test `test_urinary.py`. Aus Fachwissen, auf dem Handy ungeprüft.
- 2026-12-23: Neuer Datensatz **Human Endocrine System** (309/148), Test `test_endocrine.py`. Aus Fachwissen, nicht gegen ein Lehrbuch geprüft.
- 2026-12-23: Neuer Datensatz **Human Immune System** (299/145), Test `test_immune.py`. Aus Fachwissen, nicht gegen ein Lehrbuch geprüft.
- 2026-12-23: App: **Karte** der Verbindungen um eine Struktur (🗺 Map), **„Learn all together“** (eine Lernrunde über alle Datensätze), **Test** mit 10/20/40 Fragen und Auswertung nach Themen, „Also in other datasets“, Fortschritt nach Themen (`test_map_mix.py`). Neuer Datensatz **Human Reproductive System** (426/206), Test `test_reproductive.py`. Aus Fachwissen, auf dem Handy ungeprüft.
- 2026-12-23: App: nach einer falschen Antwort steht dabei, was die gewählte Antwort wirklich ist; **„Way to…“** (Weg von einer Struktur zur anderen, auf der Karte); **Summary** (ganzes Thema auf einer Seite, abdeckbar, druckbar), Test `test_route_summary.py`. Neuer Datensatz **Human Skin and Senses** (388/170), Test `test_skin_senses.py`. Aus Fachwissen, auf dem Handy ungeprüft (vor allem Drucken / als PDF speichern).
- 2026-12-23: Datensätze verbunden: **Karte und „Way to…“ gehen über alle Datensätze**. **„⭐ Essentials“** (die 40–80 wichtigsten Strukturen je Datensatz) für Lernen, Karten, Quiz, Spiele, Test; Zeitschätzung auf Progress. Test `test_network_core.py`. **Erster Start: alle Datensätze mit einem Tipp**, neue Datensätze werden auf Today angeboten, **Updates der Datensätze kommen von selbst**. Test `test_get_all.py`. Auf dem Handy ungeprüft.
- 2026-12-23: **26 Fallbeispiele** (🩺 Cases, 78 Fragen, je ein Ablauf zum Ordnen), Wiederholung nach 14/45/120 Tagen, auf Today, im Menü und bei jeder beteiligten Struktur. Today: noch nicht begonnene Datensätze als eine Zeile (ab vier Datensätzen). Test `test_cases.py`. Fälle aus Fachwissen, nicht ärztlich oder am Lehrbuch geprüft; auf dem Handy ungeprüft.
- 2026-12-23: **Kontrollgang auf Widersprüche** durch alle zwölf Datensätze (278 mehrfach vorhandene Strukturen, Texte mit Zahlen, Verbindungen): 18 Texte berichtigt, z. B. Nervenzellen im Darm, Wurzeln des Medianus, Temperatur nach dem Eisprung, Anteile beim CO2-Transport. Weiterhin nur aus Fachwissen, nicht gegen ein Lehrbuch geprüft.
- 2026-12-23: Vier Erweiterungen: **🔀 Mix-ups** (falsche Antworten werden als Paar gemerkt und gezielt geübt), **⚖ Compare** (zwei Strukturen nebeneinander), **🏛 Word roots** (882 Wortstämme aus den Herkunftsangaben, mit Übung), **🎧 Listen** (Vorlesen mit Denkpause). Test `test_roots_mixups_listen.py`. Das Vorlesen ist nur mit einer nachgebauten Stimme getestet, auf dem Handy ungeprüft. „Fehler melden“-Knopf: von Holger vorerst abgelehnt.
- 2026-12-23: **Deutsche Fassung** der ganzen App: Oberfläche, alle zwölf Datensätze (4.377 Strukturen, 1.590 Verbindungen, Herkunftsangaben), 26 Fallbeispiele. Umschalten über ☰ → „App auf Deutsch“ / „App in English“; Handys mit deutscher Einstellung bekommen es angeboten. Lernstand, Notizen und eigene Texte bleiben. Test `test_german.py`. Übersetzung aus Fachwissen, nicht gegen ein Lehrbuch geprüft; auf dem Handy ungeprüft (vor allem die deutsche Vorlesestimme).
- 2026-12-23: **Sprachwechsel beschleunigt** (Holger meldete: sehr lange nichts zu sehen). Dateien laden gleichzeitig, beide Sprachen bleiben auf dem Gerät (zurück ohne Internet), Fortschrittsbalken auf Today, läuft auch außerhalb von Today weiter, Fehler mit „Noch einmal versuchen“. Test `test_language_switch.py`. Auf dem Handy ungeprüft.
- 2026-12-23: **Sprachwechsel an Ort und Stelle:** Struktur, Karte, Lernrunde usw. bleiben offen; Knopf **🌐 EN / DE** auf der Strukturseite zeigt einen Text in der anderen Sprache. Auf dem Handy ungeprüft.
- 2026-12-23: **Aufgeräumt:** kurzes Menü mit zweiter Seite, neue Seite „Alle Lernwege“, Today mit einem großen Block und kurzen Zeilen, Auswahl über den Karten in einer Zeile, Strukturseite beginnt mit der Beschreibung. Test `test_tidy.py`. Auf dem Handy ungeprüft.
- 2026-12-24: **Zweiter Durchgang:** Schriftgröße wirkt überall, Fragen auf der Strukturseite handeln von dieser Struktur, Katalog kurz, „Weg zu…“ schlägt Ziele vor, Erklärung der Karte unter der Zeichnung, Rückweg „‹ Alle Lernwege“, leerer Start ohne Werkzeugleiste. Prüfungen in `test_tidy.py`. Auf dem Handy ungeprüft.

## Offen / nächste Schritte

1. Holger lernt mit den Datensätzen und meldet Fehler; Bilder (Wellcome, Commons) und die neuen Spiele auf dem Handy bestätigen.
2. Auf dem Handy prüfen: „Back up everything“ und „Share backup“ (wohin speichert Android?), Wiederherstellen auf einem zweiten Gerät, Aussprache 🔊, Vorlesen 🎧 (Stimme, Pausen, bleibt der Bildschirm an?), Schnellrunde, Textgröße.
3. Fachliche Prüfung der zwölf Datensätze gegen ein Lehrbuch (auch das Durchlesen vom 2026-12-23 war nur aus Fachwissen). Auf dem Handy prüfen: kommen neue Texte von selbst an („Improved texts loaded“ auf Today)?
4. Automatische Sicherung auf einer echten SD-Karte prüfen (☰ → Storage and images). Zweitnamen bei Bedarf in `datasets/<name>/synonyms.txt` ergänzen.
5. Phase 3: Mehrdatei-Themen mit globalen IDs, `type` an Kanten. Mögliche weitere Themen: Blut, Stoffwechsel als eigene Quellordner (Muster: `datasets/skeletal/`, Test `test_skeletal.py`).
6. Android-APK nur falls der Browser-Speicher nicht reicht.
