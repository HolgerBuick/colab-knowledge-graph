# Lern-App — Review und Redesign-Vorschlag (2026-12-08)

Grundlage: der gesamte Code von `index.html` (880 Zeilen) wurde gelesen. Verdächtige Stellen habe ich im Browser nachgeprüft. Abschnitt 2 ist belegt, Abschnitt 3 nur aus dem Code gelesen.

## 1. Kurzfazit

Die Basis trägt: kompakt, sauber gegen eingeschleusten HTML-Text geschützt, auf dem Handy bedienbar, Karteikarten und Quiz getestet. Fünf Schwächen sind wichtig:

1. **Stille Datenverluste** beim Laden und Speichern.
2. **Lernen ist ein Anhängsel.** Die App startet in der Gliederung, nicht beim Lernen.
3. **Speicher im localStorage** (kleines Limit, Fortschritt hängt am Titel).
4. **Keine Mehrdatei-Fähigkeit**, die Sie ausdrücklich wollen (große Themen auf mehrere Dateien aufteilen).
5. **Bilder nur online.** Das ist seit heute behoben (Abschnitt 8).

## 2. Belegt (im Browser nachgeprüft)

- **Verbindungen zu Knoten außerhalb der Datei werden beim Laden still gelöscht.** Test: Ein Graph mit einer Verbindung zu einem Knoten, der in einer anderen Datei stehen würde, hatte nach dem Laden 0 Verbindungen. Elternverweise auf unbekannte Knoten werden ebenfalls still auf "oberste Ebene" gesetzt. Beides verhindert das Aufteilen eines Themas auf mehrere Dateien.
- **Ein voller Browser-Speicher wird nicht gemeldet.** Test mit simuliertem Speicherfehler: kein Fehler, keine Meldung. Änderungen könnten unbemerkt verloren gehen.
- Im Beispielgraph enthält kein Funktionstext den Namen seines eigenen Knotens (kein Antwort-Verrat im Quiz). Bei echten Datensätzen muss das geprüft werden.

## 3. Aus dem Code gelesen (nicht getestet)

- Bibliothek und Fortschritt liegen im localStorage (Grenze meist um 5 MB). Bilder als eingebettete `data:`-Adressen würden das schnell sprengen.
- Der Fortschritt ist über den **Graph-Titel** zugeordnet. Umbenennen oder zwei Graphen mit gleichem Titel vermischen oder verlieren ihn.
- Das direkte Speichern in eine Datei geht nur in Chrome und Edge am Computer. Soweit ich weiß, nicht auf Handys, also nicht in Ihrem Hauptfall.
- Es gibt kein Rückgängig. Löschen eines Knotens entfernt auch seine Verbindungen.
- Quiz und Karteikarten sind getrennt: Quizantworten ändern die Boxen nicht, und Fragen werden zufällig statt nach Schwäche gewählt.
- Falsche Antwortmöglichkeiten kommen aus beliebigen Knoten. Plausibler wären Geschwister auf derselben Ebene.
- Die Suche findet nur Namen, keine Synonyme, Abkürzungen oder Funktionstexte.
- Der Baum wird bei jeder Auswahl komplett neu gezeichnet. Bei einigen tausend Knoten kann das langsam werden (nicht gemessen).
- Der Baum hat keine Tastatur- und Screenreader-Unterstützung.
- Die Zurück-Knopf-Logik ist umfangreich und damit fragil.
- Alles steht in einer Datei mit globalen Variablen. Jetzt ok, erschwert späteres Wachstum.

## 4. Redesign: Bedienung (Lernen zuerst)

1. **Startseite "Heute":** fällige Karten, Knopf "Jetzt lernen", Fortschritt je Thema, zuletzt geöffnetes Thema.
2. **Untere Navigation** statt Outline/Details: Learn · Browse · Search · More.
3. **Eine Lernsitzung statt zwei Modi:** gemischt aus Karteikarten und Multiple Choice. Fehler kommen schneller wieder, Quizantworten füllen dieselben Boxen, am Ende eine kurze Zusammenfassung.
4. **Auf der Detailseite:** "Diesen Zweig lernen", "Schwierig" markieren, eigene Notiz (nur auf dem Gerät, nicht im Datensatz).
5. **Bessere Fragen:** Antwortmöglichkeiten aus Geschwistern und Nachbarn, optional die Rückrichtung bei Karten (Funktion → Name), Namen im Fragetext verdecken.
6. **Themenbibliothek** als eigene Seite mit Fortschritt je Thema statt als Dialog.

## 5. Redesign: Technik

1. **Speicher:** IndexedDB für Bibliothek, Fortschritt und Bilder. localStorage nur für kleine Einstellungen. Speicherfehler sichtbar melden. Dauerhaften Speicher anfordern. Erinnerung an Sicherungen ("seit 14 Tagen kein Export").
2. **Datenmodell für mehrere Dateien:** stabile, global eindeutige IDs mit Themenpräfix (z. B. `nerv.cerebrum`). Datensätze werden zusammengeführt. Verbindungen zu noch nicht geladenen Knoten bleiben erhalten und werden als offen markiert, statt gelöscht. Der Validator **meldet** Probleme, statt still zu reparieren. Optionale neue Felder nur: `synonyms`, `abbr`, `type`. Keine weiteren Listen.
3. **Fortschritt:** Zuordnung über Themen-ID plus Knoten-ID statt Titel. Export und Import als eigene Datei, damit er auf ein anderes Gerät wandern kann.
4. **Code:** im Repository in Module aufteilen (Daten, Speicher, Lernen, Oberfläche) und per Skript zu **einer** HTML-Datei bauen. Für Sie bleibt es eine Datei, für mich wird es sicherer änderbar.
5. **Installierbare Web-App (optional):** Liegt die App auf einem Webserver (z. B. GitHub Pages), kann sie sich selbst offline speichern und sich auf dem Handy installieren lassen. Das schützt auch den Speicher besser. Als lokal geöffnete Datei bleibt alles wie bisher. Voraussetzung wäre ein öffentliches Repository oder ein bezahlter GitHub-Tarif.

## 6. Reihenfolge (Vorschlag)

| Phase | Inhalt |
|---|---|
| 1 ✅ | Stille Datenverluste beheben (Validator meldet, Verbindungen bleiben), Speicherfehler anzeigen, Fortschritt exportieren und importieren, Bibliothek in IndexedDB — **umgesetzt am 2026-12-08, siehe Abschnitt 9** |
| 2 ✅ | Einheitliche Lernsitzung, Startseite "Heute", untere Navigation — **umgesetzt am 2026-12-08, siehe Masterplan §40** |
| 3 | Mehrdatei-Schichten, Synonyme, bessere Suche, bessere Antwortmöglichkeiten |
| 4 | Modulaufbau, optional gehostete Web-App |

Der erste echte Datensatz (Nervensystem) kann parallel ab Phase 1 entstehen.

## 7. Offene Entscheidungen

1. Welches Handy? **Android, später iPhone** (beantwortet).
2. Repository öffentlich? **Ja, erlaubt** (beantwortet).
3. Phase 1 beginnen? **Ja, umgesetzt.**

## 8. Offline-Bilder (seit 2026-12-08 eingebaut)

- Beim Öffnen eines Graphen lädt die App alle Bilder im Hintergrund und speichert sie auf dem Gerät. Danach erscheinen sie ohne Internet.
- Menü → "Offline images" zeigt den Stand (z. B. "2/2 saved") und lädt fehlende oder fehlgeschlagene Bilder erneut. "Clear offline images" löscht den Speicher.
- Zwei Wege: direkter Abruf, und falls Wikimedia dafür keine Freigabe sendet, die Adresse des Vorschaubildes über die Wikimedia-Schnittstelle.
- **Getestet nur mit simulierten Wikimedia-Antworten**, weil meine Umgebung Wikimedia nicht erreicht. Ob der echte Abruf klappt, zeigt sich erst auf Ihrem Gerät. Bitte nach dem ersten Öffnen im Menü nachsehen.
- In der Chat-Vorschau funktioniert das nicht (Fremdzugriffe gesperrt), nur in der als Datei geöffneten App.

## Tests

`python3 learning-app/tests/test_app.py`, `test_offline_images.py` und `test_phase1.py` (Playwright mit Chromium).

## 9. Phase 1 (umgesetzt am 2026-12-08)

- **Keine stillen Verluste mehr.** Verbindungen und „Teil von"-Angaben, die auf Strukturen außerhalb der Datei zeigen, bleiben erhalten. Sie erscheinen als „… · not loaded" und werden vollständig, sobald die andere Datei geladen ist. Das ist die Grundlage für Themen aus mehreren Dateien. Verbindungen ohne Anfang oder Ende und Kreise in der Gliederung werden weiterhin bereinigt, aber gemeldet.
- **Datencheck** (☰ → 🩺 Data check) listet offene Verweise, bereinigte Fehler und Strukturen ohne Karteikarte. Beim Laden erscheint bei Auffälligkeiten ein kurzer Hinweis.
- **Speicherfehler sind sichtbar.** Schlägt das Speichern fehl (zum Beispiel Speicher voll), erscheint oben ein rotes Band mit dem Weg zur Sicherung (Copy JSON / Export JSON).
- **Neuer Speicher.** Bibliothek, Fortschritt und letzter Graph liegen jetzt in IndexedDB statt im kleinen localStorage. Beim ersten Start werden die alten Daten kopiert, die alte Kopie bleibt unberührt. Ist IndexedDB gesperrt, fällt die App auf den alten Speicher zurück und sagt das.
- **Fortschritt exportieren und importieren** (📈 Progress → Backup): als Datei, Kopie in die Zwischenablage oder Einfügen. Beim Import gewinnt pro Karte der Eintrag mit mehr Wiederholungen, neuere Daten werden nie überschrieben.
- **Sicherungs-Hinweis:** Nach 14 Tagen ohne Export erscheint ein Hinweis. Ein Export blendet ihn aus.
- Die App fragt den Browser zusätzlich nach „dauerhaftem Speicher" (schützt vor automatischem Löschen).

**Getestet** (Chromium, Handygröße, 3 Testdateien): offene Verweise bleiben und stürzen weder Ansicht noch Karten noch Bearbeiten ab; Speicherfehler zeigt Warnung; Migration aus dem alten Speicher; Fortschritt Hin- und Rückweg samt Mischregel; Hinweis nach 14 Tagen; Rückfall ohne IndexedDB.
**Nicht getestet:** das Verhalten auf einem echten Android-Handy und die Speichergrenze dort (nur simuliert).

## 10. Hierarchie und Verbindungen (2026-12-08, Abend)

Frage: Wurde das Problem gelöst, dass „enthält" als Verbindung modelliert wird?

- **Lern-App:** Das Modell trennt sauber (`parent` = enthält / Teil von, `edges` = Bahnen). Bisher stand das nur als Regel im KI-Prompt; geprüft wurde nichts. Nachgewiesen: Eine Kante „contains" von Cerebrum zu Frontal lobe wurde still akzeptiert. **Jetzt:** Der Datencheck meldet solche Kanten (verschachtelte Enden oder Name wie „contains", „part of", „enthält").
- **Wissensdatenbank (KG2):** Verbindungsarten sind dort differenziert (21 Prädikate, darunter `part_of` und `has_part` mit Umkehrung). Aber: `part_of` und `has_part` kommen in keiner der 11 Aussagen des Referenzgraphen vor, der Validator prüft keine Kreise und keine Doppelungen, und der Agent-Prompt im Notebook erwähnt die Unterscheidung nicht. **Offen.**
- **Brücke zwischen beiden fehlt:** `parent` ↔ `part_of`, Kantenarten ↔ Prädikate. Offen.
- **Grauzone:** Neben „Teil von" und „Verbindung" gibt es „Lage" (Kern liegt in Zelle). Eine optionale Art pro Kante (`type`) wäre der nächste Schritt.
- Der neue Datensatz wird beim Bauen auf diese Regeln geprüft.
