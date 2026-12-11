# Entscheidungen und ihre Gründe

Kurzliste dessen, was man dem Code nicht ansieht. Neue Entscheidungen hier ergänzen (Datum, Entscheidung, Grund). Die lange Chronik liegt in `docs/archiv/` und wird nur gezielt gelesen (`grep`).

## Aufbau und Arbeitsweise
- **2026-12-08 Zwei getrennte Anwendungen** (Lern-App, Wissensdatenbank). Lernen hat Vorrang; die Wissensdatenbank ruht. Entwicklung direkt im Repository mit Claude Code, das Colab-Notebook bleibt Archiv. Archiv zur Wissensdatenbank: `docs/archiv/MASTERPLAN_wissensdatenbank_1-31.md`.
- **Eine einzige `index.html`**, Vanilla JS, kein Build-Schritt: läuft offline und auf dem Handy ohne Werkzeuge; Holger kopiert nichts von Hand.
- **Android zuerst, iPhone später.** Repository ist öffentlich (GitHub Pages). Eine APK nur, falls der Browser-Speicher nicht reicht.
- **2026-12-09 Claude darf getestete Änderungen selbst nach `main` bringen** (Fast-Forward, kein Force-Push). Pages liest `main`.

## Datenmodell
- **„Enthält / Teil von“ nur in `parent`, nie als Kante.** Frühere Datensätze hatten es als Kanten; das machte Verbindungen unbrauchbar. Datencheck und `build_dataset.py` melden Verstöße. Analyse: `learning-app/REVIEW.md` Abschnitt 10.
- **Verweise auf nicht geladene Strukturen bleiben erhalten.** Sonst gehen bei Themen aus mehreren Dateien still Daten verloren.
- **Keine erfundenen Bild-URLs.** Bilder nur aus echten Quellen über „Suggest images“.

## Datensätze und Bibliothek
- **2026-12-08 Kein eingebauter Datensatz.** Gründe: später viele Datensätze, doppelte Einträge („built in“ und eigene Kopie) verwirrten, `index.html` war 170 KB größer. Datensätze sind JSON-Dateien, Import oder Katalog.
- **Keine automatische Zusammenführung** mit neuen Versionen: Konflikte mit eigenen Änderungen und Bilderlinks. Stattdessen Ersetzen mit Sicherungskopie (Fortschritt wird mitkopiert). Möglicher späterer Knopf „Bilder übernehmen“ (Zuordnung über Struktur-ID).
- **Inhalte aus Fachwissen, nicht gegen ein Lehrbuch geprüft.** Holger meldet Fehler, sie werden in den Textquellen korrigiert.

## Lernen
- **Anki-V2-Verfahren** für Spaced Repetition; eine Planung pro Karte für Karteikarten **und** Fragen. Lerntag beginnt um 4 Uhr. Alte Leitner-Einträge werden beim Lesen umgerechnet (`normCard`).
- **Bildunterschrift wird beim Lernen nicht gezeigt**, sie könnte die Antwort verraten.
- **Studienliste:** Verbindungen zählen nur, wenn beide Enden gewählt sind. Tippen im Auswahlmodus wählt nur eine Struktur, „＋n“ nimmt Unterstrukturen mit.

## Bildquellen
- **Genutzt:** Wikidata (P18, genau diese Struktur), Wikimedia Commons, Wellcome Collection (nur pdm/cc0/cc-by/cc-by-sa). Alle ohne Konto und Schlüssel.
- **Nicht genutzt:** Pexels, Unsplash, Pixabay (Schlüssel nötig, Stockfotos ohne Anatomie, eigene Lizenzregeln). **Openverse entfernt** (2026-12-09, funktionierte auf Holgers Handy nicht). Spätere Kandidaten: Open-i (NIH), Europe PMC.
- **Wellcome:** `thumbnail.url` ist eine `info.json`-Adresse; Bildadressen werden aus der IIIF-Basis gebaut (`/full/!320,320/0/default.jpg`).

## PWA und Update
- Service Worker nur unter http/https, nie bei `file://`. `stamp_sw.py` nach jeder Änderung, sonst erscheint kein Update-Band. Installierte Apps laufen tagelang im Hintergrund: Update-Prüfung beim Start, beim Zurückkehren und alle 30 Minuten.
- Katalog: als Web-Seite von der eigenen Adresse, als lokale Datei von `raw.githubusercontent.com` (CORS offen).

## Umgebung
- Die Arbeitsumgebung erreicht GitHub, aber nicht Wikimedia, Wellcome, Crossref, Europe PMC oder `*.github.io`. Echte Bild-APIs sind deshalb nur mit Mocks getestet; Bestätigung kommt vom Handy.

## Bedienung
- **2026-12-09 Suchfeld statt Auswahlliste** bei „Part of“, „From“, „To“ (`pickFld`, `wirePick`): bei hunderten Strukturen war das Dropdown unbrauchbar. Tippen zeigt höchstens 8 Treffer mit Pfad („in Body › Heart“); der echte Wert steckt im versteckten Feld `#f_par`/`#f_from`/`#f_to`, unbekannter Text fällt beim Verlassen auf die letzte Wahl zurück (nie stilles „Top level“). Test: `test_picker.py`.
- **2026-12-09 Wahr/Falsch und Lückentext als Fragearten** (nicht als eigene Lernart): sie erscheinen in „Cards + questions“, „Questions only“ und im Quiz, abschaltbar in Study settings (`extraQ`, localStorage `wg_xq`). Wahr/Falsch: falsche Aussage = Funktion einer nahen Struktur mit getauschtem Namen; Antworten stehen fest als „True, False“. Lückentext: ein Wort (≥ 7 Buchstaben) der Funktion, Ablenker aus Funktionstexten verwandter Strukturen, gleiche Groß-/Kleinschreibung, ähnliche Länge.
- **2026-12-09 Lernverlauf (`hist`) im Fortschritts-Export** (`history`): beim Import gewinnt pro Tag der größere Wert.
- **2026-12-09 Fragearten erweitert:** „Which description fits <Name>?“ (`kind:'rev'`, Rückrichtung) gehört zum selben Schalter `extraQ`. **Praxis-Spiele** (Paare zuordnen, Weg ordnen) sind bewusst **ohne Kartenplan**: Sie sollen Spaß machen, nicht den Spaced-Repetition-Verlauf verfälschen. Der Weg ordnen nutzt zufällige Ketten (3–6 Strukturen) entlang der gerichteten Verbindungen.
- **2026-12-09 Einstellungen im Export** (`settings`): beim Import nur übernommen, wenn dieses Gerät noch die Standardwerte hat; nie über eigene Wahl.
- **2026-12-09 Neuer Datensatz Skelett:** Verbindungen sind Gelenke (symmetrisch, Richtung nur technisch) und Entwicklungs-/Hormonwege; „Teil von“ steht im Baum. Funktionstexte der anderen Datensätze auf mindestens ein ganzer Satz erweitert, damit Lückentext und Wahr/Falsch brauchbar sind.
- **2026-12-09 Auswahl- und Navigationslogik vereinheitlicht:** Früher legte nur „Learn“ oder „Browse“ auf Today fest, welcher Datensatz offen ist, und Spiele/Quiz/Karten nutzten einfach den zuletzt offenen. Jetzt: jede Lernseite hat dieselbe Leiste (Datensatz, Struktur, Bereich), Today bietet alle Aktionen je Datensatz, und Zurück stellt Ansicht **und** Datensatz wieder her. Ein Datensatzwechsel aus Today/Lernseiten behält die Ansicht (`keep`), damit Zurück nicht in der Gliederung landet.

## Kinderspiel Harfimon (Repository Pokemonlabyrint)
- **2026-12-11 Neu begonnen statt Pokémon Garden erweitert** (Holgers Wunsch: arabisches Alphabet, hochwertiges 3D, für 5-Jährige). Eigene Fantasiewesen statt echter Pokémon (keine fremden Marken oder Figuren); jedes Wesen heißt wie ein arabisches Wort mit seinem Anfangsbuchstaben.
- **three.js mit esbuild zu einer Datei `game.js` gebündelt:** kein Build beim Spielen, läuft auch von `file://`; alle Modelle aus Grundformen im Code, weil fremde 3D-Modelle und Bildquellen aus der Arbeitsumgebung nicht erreichbar und lizenzrechtlich heikel sind.
- **Sprache über die Sprachausgabe des Geräts** (arabische Stimme bevorzugt), Hilfssprache Deutsch/Englisch/keine. Keine Tonaufnahmen, damit das Spiel klein bleibt und offline läuft.
- **Bäume vor der Spielfigur werden ganz durchsichtig** (pro Instanz, `updateFade`), nicht nur ein Loch im Bild: Kinder verlieren sonst ihre Figur hinter Palmen.
- **Scrollbare Tafeln mit 99 % deckendem Hintergrund:** Chromium blendete hinter einer undurchsichtigen, scrollbaren Tafel das WebGL-Bild aus (blaue Fläche); das kann auch Android-Chrome betreffen.

