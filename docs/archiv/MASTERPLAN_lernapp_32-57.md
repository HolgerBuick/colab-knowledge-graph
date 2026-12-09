# Archiv: Chronik der Lern-App (Abschnitte 32–57)

Nur gezielt lesen (grep), nicht ganz. Aktuelle Regeln: `CLAUDE.md`, Gründe: `ENTSCHEIDUNGEN.md`.

## 32. Richtungswechsel: zwei Anwendungen, Arbeit mit Claude Code — 2026-12-08

- Entscheidung: **Lern-App** und **Wissensdatenbank** sind getrennte Anwendungen. Das Lernen hat Vorrang.
- Die Lern-App (Nachfolger von PhysioApp 4) liegt in `learning-app/`, Konzept und Stand in `learning-app/KONZEPT.md`.
- Die Entwicklung läuft vorerst direkt in Claude Code im Repository, nicht mehr über das Colab-Notebook. Das Notebook bleibt unverändert als Archiv.
- Die Wissensdatenbank (Abschnitte 1 bis 31) ruht, bis die Lern-App steht. Der Nucleus-Pull-Request, der Literatur-Adapter und ein Abfrageskript gehören dazu und warten. Der Fehler in Setup-Zelle 1 (fehlender `tests`-Ordner) ist behoben.

## 33. Lern-App Phase 1 abgeschlossen — 2026-12-08

- Umgesetzt laut `learning-app/REVIEW.md` Abschnitt 9: keine stillen Datenverluste (offene Verweise bleiben erhalten), Datencheck, sichtbare Speicherfehler, Speicher in IndexedDB mit Migration und Rückfall, Fortschritt exportieren/importieren, Sicherungs-Hinweis nach 14 Tagen.
- Tests: `learning-app/tests/` (drei Playwright-Dateien) laufen durch. Echtes Android-Gerät und echter Wikimedia-Abruf bleiben ungeprüft.
- Entscheidungen des Nutzers: Android zuerst, iPhone später; Repository darf öffentlich sein; App läuft vorerst lokal auf dem Handy.
- Nächster Schritt: erster echter Datensatz (Nervensystem) und Phase 2 (Lernsitzung, Startseite).

## 34. Lern-App: Beispiel entfernt, Nervensystem-Datensatz — 2026-12-08

- Beispielgraph und „Load example" entfernt; die App startet mit dem eingebauten Datensatz „Human Nervous System" (488 Strukturen, 159 Verbindungen, Englisch, ohne Bilder). Quelle: `learning-app/datasets/nervous_system/*.txt`, gebaut und geprüft mit `learning-app/datasets/build_dataset.py`.
- Datencheck erkennt „enthält" als Verbindung. Analyse zu Hierarchie versus Verbindungen: `learning-app/REVIEW.md` Abschnitt 10. Offen für KG2: Validator-Regeln für `part_of`/`has_part`, Agent-Prompt, Abbildung `parent` ↔ `part_of`.
- Tests: `learning-app/tests/` (vier Dateien) laufen durch. Fachliche Prüfung des Datensatzes gegen ein Lehrbuch steht aus.

## 35. Übergabe an Claude Code — 2026-12-08

- Neu: `CLAUDE.md` im Wurzelverzeichnis. Claude Code liest sie beim Start automatisch. Inhalt: Arbeitsweise mit Holger (Deutsch, kurz, handytauglich, fertige geprüfte Ergebnisse), die zwei getrennten Anwendungen, Aufbau der Lern-App, Datenmodell-Regeln, Datensatz-Quellformat, Testbefehle, bekannte Grenzen, Stand und nächste Schritte.
- Dieses Dokument (`MASTER_DEVELOPMENT_PLAN.md`) bleibt die lange Historie. `CLAUDE.md` ist die aktuelle Kurzfassung und wird bei jeder größeren Änderung mitgepflegt.
- Weitere Unterlagen: `learning-app/KONZEPT.md` (Konzept), `learning-app/REVIEW.md` (Review, Phasenplan in Abschnitt 6, Hierarchie versus Verbindungen in Abschnitt 10), `learning-app/datasets/README.md` (Datensatz-Format und Regeln).
- Offen und ungeprüft: echtes Android-Gerät, echter Bild-Abruf von Wikimedia (Arbeitsumgebung hat keinen Zugriff), fachliche Prüfung des Nervensystem-Datensatzes, Phase 2 (einheitliche Lernsitzung, Startseite „Heute", untere Navigation).
- Veröffentlichte Chat-Vorschau der Lern-App: Slug `198d6a45-9b5e-472d-b5cf-597fbbc4f4aa`. Sie ist nur eine Vorschau im Claude-Chat; maßgeblich ist `learning-app/index.html` im Repository.

## 36. Lern-App: Bibliothek umgebaut, kein eingebauter Datensatz — 2026-12-08

- Entscheidung mit Holger: Datensätze sind **extern** (JSON-Dateien), nicht in `index.html` eingebaut. Gründe: später viele Datensätze, doppelte Einträge („built in" und eigene Kopie) verwirrten, die Datei wurde um etwa 170 KB größer.
- Umgesetzt: App startet leer; ☰ → „Import dataset" nimmt mehrere Dateien auf einmal; ein Eintrag je Datensatz in der Bibliothek; bei gleichem Titel Auswahl „Replace, keep a backup" / „Keep both" / „Skip"; Löschen des geöffneten Datensatzes öffnet einen anderen oder den Leerzustand; ungültige Dateien werden mit Dateinamen gemeldet, gültige trotzdem importiert. `build_dataset.py` hat kein `--embed` mehr. Neue Testdatei `learning-app/tests/test_library.py`; die anderen vier Testdateien angepasst.
- Bewusst **keine automatische Zusammenführung** zwischen einem neuen Original und der eigenen bearbeiteten Kopie (Konflikte bei geänderter Struktur und Bilderlinks). Neue Version = neue Datei oder Ersetzen mit Sicherung. Möglicher späterer Knopf „Bilder übernehmen" (Zuordnung über die Struktur-ID).
- Offen, hängt von Holger ab: Repository öffentlich stellen und GitHub Pages einschalten. Danach Katalog/Startseite mit Datensätzen und installierbare Web-App (PWA). Das Repository ist derzeit privat; die Chat-Vorschau (Artefakt) wurde nicht neu veröffentlicht, weil sie ohne eingebauten Datensatz leer und ohne Internet wäre.
- Holger öffnet die App bisher über den Datei-Explorer (unsicherer Speicher). Echtes Android-Gerät, Wikimedia-Abruf und Pages-Adresse sind ungeprüft.


## 37. Lern-App: Katalog und installierbare Web-App (Schritt 2 und 3) — 2026-12-08

- Das Repository ist inzwischen **öffentlich**. Ob GitHub Pages läuft, ist von der Arbeitsumgebung aus nicht prüfbar (Proxy sperrt `*.github.io` und die Pages-Schnittstelle). Alles wurde deshalb gegen einen lokalen Webserver getestet.
- **Katalog:** `learning-app/datasets/index.json` (gebaut mit `python3 learning-app/datasets/build_catalog.py`, listet jede `*.json` im Ordner mit Titel, Anzahl, Größe, Beschreibung). Die App holt ihn von der eigenen Adresse (☰ → „Dataset catalog", auch auf dem leeren Startbildschirm und in der Bibliothek). „Add" lädt die Datei und nutzt denselben Import wie Dateien (Gleicher-Titel-Auswahl mit Sicherung bleibt). Als lokale Datei geöffnet erklärt die App, dass der Katalog nur in der Web-Version geht.
- **Installierbare Web-App (PWA):** `manifest.webmanifest`, Symbole in `learning-app/icons/`, `sw.js` (App-Hülle aus dem Cache, Katalog und Datensätze zuerst aus dem Netz, sonst letzte Kopie). Neue Version: Hinweisband „Update"; erst nach Tippen wird umgeschaltet, Daten bleiben erhalten.
- **Wichtig bei jeder Änderung an `index.html`, Manifest oder Symbolen:** `python3 learning-app/stamp_sw.py` ausführen (trägt einen Hash in `sw.js` ein; sonst melden Geräte keine neue Version). Der Test `test_catalog.py` prüft das.
- Neuer Test `learning-app/tests/test_catalog.py` (Katalog, Offline-Start, Update-Hinweis, Fehlerfall).
- Offen: Pages einschalten (Branch `main`, Ordner `/ (root)`; App dann unter `https://holgerbuick.github.io/colab-knowledge-graph/learning-app/`), echte Installation und Offline-Start auf dem Android-Handy prüfen. Die Katalog-Adresse ist relativ, funktioniert also unter jeder Adresse.

## 38. Lern-App: Installationshilfe und Katalog auch aus der lokalen Datei — 2026-12-08

- Holger hat die Installation auf Android bestätigt (Pages, Installation, Offline-Start, Bilder offline funktionieren).
- **Installationshilfe:** Beim ersten Öffnen im Browser (nicht installiert, nicht `file://`) erscheint ein Band „Install this app" mit „How?". Der Dialog nennt die Schritte je nach Gerät (Android Chrome, iPhone Safari, Computer) und bietet „Install now", wenn der Browser die Installation anbietet. Schließen wird gemerkt; über ☰ → „Install app" jederzeit erreichbar; in der installierten App unsichtbar.
- **Datensätze von GitHub aus der App:** Der Katalog lädt jetzt auch dann, wenn die App als lokale Datei geöffnet ist, direkt von GitHub (`raw.githubusercontent.com`, CORS offen). Zusätzlich Knopf „From GitHub catalog" im Import-Dialog. Dateiimport bleibt gleichberechtigt daneben.
- Tests in `test_catalog.py` erweitert (GitHub-Quelle gemockt, Banner, Android/iPhone-Schritte, „Install now", installierter Modus). Nicht geprüft: das Verhalten auf iPhone, echter Installationsdialog (nur simuliert).

## 39. Lern-App: Datensatz „Human Cardiovascular System" — 2026-12-08

- Auf Holgers Wunsch ein zweiter Datensatz aus Physiologie/Medizin. Gewählt: Herz-Kreislauf-System (Vorschlag mit Begründung im Chat, Zustimmung erteilt).
- Quellen: `learning-app/datasets/cardiovascular/*.txt` (Herz-Anatomie, Herzphysiologie mit Aktionspotenzialen und Herzzyklus, EKG, Arterien, Venen, Lymphe, Blut mit Atemgasen und Gerinnung, Hämodynamik und Regulation). Ergebnis `cardiovascular-system.json`: **445 Strukturen, 246 Verbindungen**.
- Verbindungen sind echte Wege: Blutfluss durch Herz und Körper, Reizleitung, Herzzyklus-Phasen, Reflexbögen (Barorezeptoren), RAAS, Gerinnung, Zusammenhänge von Herzzeitvolumen und Druck. „Teil von" steht nur im Baum.
- `build_dataset.py` kann jetzt mehrere Datensätze (`DATASETS`); `build_catalog.py` hat beide in `index.json`. Neuer Test `test_cardiovascular.py` prüft Inhalt (Wege vom Bauer aus erreichbar: Blutkreislauf, Reizleitung, Barorezeptor-Reflex, RAAS, Gerinnung) und die App (Import, Datencheck, Quiz, Karteikarten). `test_catalog.py` unabhängig von der Reihenfolge im Katalog.
- Inhalte aus Fachwissen, **nicht gegen ein Lehrbuch geprüft**. Wahrscheinliche Schwachstellen: Zahlenangaben (Druckwerte, Anteile), Herkunft einzelner Fachbegriffe, strittige Einordnungen (z. B. Chordae tendineae unter den AV-Klappen statt unter einer Kammer). Fehler, die Holger beim Lernen meldet, in den Textquellen korrigieren.

## 40. Lern-App Phase 2: Startseite „Today", einheitliche Lernsitzung, untere Navigation — 2026-12-08

- **Startseite „Today":** Sobald ein Datensatz in der Bibliothek ist, startet die App auf „Today". Je Datensatz: Zahl der zu wiederholenden und neuen Karten, Balken „gemeistert", Knöpfe „Learn" und „Browse". Die Zahlen werden auch für nicht geöffnete Datensätze berechnet (`deckInfo`, gleiche Regel wie `cardList`; ein Test vergleicht beide). „Learn" öffnet bei Bedarf den anderen Datensatz.
- **Einheitliche Lernsitzung („Learn"):** bis zu 20 fällige Karten, gemischt. Schon gesehene Karten werden als Multiple-Choice-Frage gestellt (aus dem vorhandenen Quiz-Generator), neue Karten und Wiederholungen als Karteikarte (aufdecken, „Knew it" / „Didn't know"). Eine Antwort bewegt die Karte im Leitner-System **und** zählt in der Quiz-Statistik. Falsch: Karte fällt in Box 1, kommt am Ende derselben Sitzung als Karteikarte wieder. Nach der Sitzung Zusammenfassung („richtig beim ersten Mal"), „Study more" wenn mehr fällig ist. Bereich wählbar (ganzer Datensatz / Auswahl mit Unterstrukturen / nur Auswahl), geteilt mit den Karteikarten.
- **Untere Leiste (Handy):** Today · Outline · Details · Learn. Auf breiten Bildschirmen stehen 🏠 und 🎓 im Kopf neben dem Gliederungsbaum. Der alte Quiz-Knopf (🎲) und die Karteikarten (🃏) bleiben als eigene Modi erhalten.
- Technik: `gradeCard()` ist die eine Stelle, die Karten zwischen Boxen verschiebt (Karteikarten und Lernsitzung). Rückwärts-Taste kennt die neuen Ansichten (`t`, `l`). Neuer Test `learn`: `learning-app/tests/test_learn.py`; `test_app.py` angepasst (Start auf Today). `stamp_sw.py` nach Änderung ausgeführt.
- **Nicht geprüft:** Bedienung auf einem echten Handy (Größen, Gefühl für Sitzungslänge), iPhone. Bewusst nicht gebaut: Tagesziel/Serien, Vorlernen bei „nichts fällig", einstellbare Sitzungslänge.

## 41. Lern-App: bequemere Wege, eigene Lernauswahl, Brücke zwischen Struktur und Lernen — 2026-12-08

Rückmeldung von Holger nach dem Ausprobieren (sinngemäß): Das Navigieren in den Verbindungen ist umständlich; er will selbst wählen, welche Strukturen in die Lernkarten kommen; es soll eine bessere Verbindung zwischen dem Strukturteil und dem Lernteil geben. Umsetzung (meine Lesart, in dieser Reihenfolge):

- **Verbindungen:** Strukturseite zeigt „Leads to →" und „Comes from ←"; jede Zeile ist ein großer Knopf direkt zur Struktur am anderen Ende (mit dem Namen der Verbindung darunter), ⓘ öffnet die Verbindung. Verbindungsseite: große Knöpfe für Anfang und Ende, darunter „Follow the path" mit den nächsten und den vorherigen Schritten, sodass man einen Weg (z. B. Blutfluss, Reizleitung) von Schritt zu Schritt verfolgen kann.
- **Lernauswahl („Studienliste"):** Je Datensatz wählt man Strukturen selbst: ☑ im Gliederungsbaum schaltet den Auswahlmodus ein; Tippen wählt eine Struktur samt allem darunter (erneut tippen entfernt), Leiste unten zeigt Zahl der Strukturen und Karten, „Done" speichert. Auch auf der Strukturseite („Add to study list"). Die Liste ist im Baum mit ★ markiert und gilt als Bereich „My study list" in Learn, Karteikarten und Quiz; Today zählt dann nur die Liste. Regel für Verbindungskarten: nur wenn **beide** Enden gewählt sind. Die Liste wird mit dem Fortschritt exportiert und beim Import übernommen, wenn das Gerät noch keine hat.
- **Brücke:** „🎓 Learn this" auf jeder Strukturseite; in der Lernsitzung „📍 In outline" springt zur Struktur; die Zusammenfassung nennt unter „Look these up" die verfehlten Karten als Links.
- Tests: `test_study.py` neu; `test_catalog.py` wartet vor `reload` (Dialog-Schließen löst `history.back()` aus, das kollidierte mit dem Reload).
- Nicht geprüft: Bedienung auf dem echten Handy (Tippflächen, Größe der Auswahlleiste). Bewusst offen: Auswahl per Suche, mehrere benannte Listen, Verbindungen schon bei einem gewählten Ende.

## 42. Spaced Repetition nach Anki-Art (2026-12-08)

**Geändert:** Das Leitner-System (5 Boxen) ist durch ein Anki-ähnliches Verfahren ersetzt (`schedule()` in `learning-app/index.html`). Neue Karten durchlaufen Lernschritte (1 und 10 Minuten), danach wachsen die Abstände mit der Leichtigkeit (Start 250 %); „Again“ bei einer Wiederholung zählt als Lapse und schickt die Karte in Relearning. Vier Knöpfe (Again, Hard, Good, Easy) mit Zeitvorschau wie bei Anki, in Karteikarten und Lernsitzung. Tageslimits (20 neue, 200 Wiederholungen), Lerntag ab 4 Uhr, „20 more new cards“ nach Erreichen des Limits. Einstellungen unter ☰ → Study settings. Today zeigt neu / lernend / zu wiederholen, Fortschritt zeigt New / Learning / Young / Mature, Lapses und mittlere Leichtigkeit. Alte Karten werden beim Lesen umgerechnet (Box 1 → Lernen, Box 2–5 → Wiederholung mit 1/3/7/21 Tagen); Fortschritts-Import behält Intervall, Leichtigkeit und Lapses. Test `test_srs.py`; vorhandene Tests angepasst.

**Offen:** Auf dem echten Handy ausprobieren (Knopfgröße, Vorschau-Texte). Nicht umgesetzt: Anki-FSRS, Leech-Markierung, Tagesziel-Serie, Rückgängig-Knopf, eigene Intervall-Faktoren in den Einstellungen.

## 43. Bilder im Lernbereich (2026-12-08)

**Geändert:** Bilder aus den Strukturen und Verbindungen erscheinen jetzt im Lernen: auf der Rückseite der Karteikarten (Lernsitzung und Karteikarten-Modus) und als neue Frage „Which structure is shown in this image?“ (Lernsitzung, Quiz). Bildunterschriften werden in Fragen nicht gezeigt. Test `test_learn_images.py`.

**Offen:** Die mitgelieferten Datensätze haben noch keine Bilder (über „Suggest images“ hinzufügen, auf dem Handy testen). Mögliche Erweiterungen: Bild auf der Kartenvorderseite („Was ist das?“), Beschriftungsaufgaben mit Bildmarkierungen.

## 44. Weitere Bildquellen (2026-12-08)

**Bewertung der Liste:** Übernommen: **Wikidata** (Bild P18, von Redakteuren für genau diese Struktur gewählt, hohe Trefferqualität, Datei liegt auf Commons), **Openverse** (CC-lizenzierte Bilder aus Flickr, Museen, Wikimedia; API ohne Anmeldung, CORS offen, Autor und Lizenz in der Antwort). Beide zusammen mit dem bisherigen **Wikimedia Commons**. Nicht übernommen: **Pexels, Unsplash, Pixabay** – API-Schlüssel nötig (Anmeldung), Stockfotos ohne medizinische Motive, eigene Lizenzbedingungen. Spätere Kandidaten: Open-i (NIH, medizinische Abbildungen aus offenen Artikeln), Europe PMC.

**Geändert:** `IMG_SRC` in `index.html`, Quellenauswahl im Bilddialog, Quellenname unter jedem Vorschaubild, Ausfall einer Quelle blockiert die anderen nicht. Test `test_image_sources.py` (Mocks).

**Offen:** Echte Antworten der drei APIs auf dem Handy prüfen (CORS bei Openverse-Vorschaubildern und Offline-Speichern, Trefferqualität bei Fachbegriffen). Lizenzen vor dem Weitergeben eines Datensatzes prüfen; `credit` enthält die Angaben.

## 45. Studienliste verwalten (2026-12-08)

**Anlass:** Holger war unsicher, ob er die Liste verwalten (Einträge entfernen) und im Zusammenhang mit dem Gliederungsbaum sehen kann. Vorher ging nur: Auswahlmodus im Baum (ganze Zweige an/aus), Stern im Baum.

**Geändert:** Eigene Seite „My study list“ (Menü ☰, Knopf „List“ im Auswahlmodus) mit allen gewählten Strukturen, ✕ pro Eintrag, Liste leeren, direkt lernen, im Baum weiterwählen. Stern-Knopf ★ im Gliederungskopf: Baum zeigt nur die Liste mit den Wegen dorthin. Kopfzeile des Gliederungsbereichs bricht jetzt um, damit auf schmalen und breiten Bildschirmen alle Knöpfe erreichbar bleiben.

**Offen:** auf dem Handy ausprobieren (zweizeilige Kopfzeile); mögliche Erweiterungen: mehrere Listen je Datensatz, Liste teilen/exportieren.

## 46. Bild auf der Kartenvorderseite (2026-12-08)

Karteikarten von Strukturen mit Bild zeigen in etwa jeder zweiten Runde das Bild zuerst („Which structure is this?“); die Rückseite zeigt dann den Namen samt Funktion und Herkunft. Gilt für Karteikarten-Modus und Lernsitzung (neue und lernende Karten). Test in `test_learn_images.py`. Offen: Verbindungen (Kanten) mit Bild bleiben bei Bild nur auf der Rückseite.

## 47. Übersichtlichere Oberfläche (2026-12-08)

**Anlass:** Das Menü hatte 17 Einträge in einer Liste, die Kopfzeile des Gliederungsbaums neun Symbolknöpfe in einer Reihe.

**Geändert:** Menü in fünf Gruppen mit Überschriften und zwei Spalten, Alltägliches (Lernen) oben, Seltenes (Backup, Werkzeuge) unten; „Quiz“ im Menü ergänzt. Gliederung: Titelzeile und eigene Werkzeugzeile mit beschrifteten Knöpfen; im Baum Zahlenkreise mit der Anzahl der Unterstrukturen, damit große Zweige auf einen Blick erkennbar sind. Test `test_study_manage.py` an die Zahlenkreise angepasst.

**Ideen für später:** Baum mit Suchfeld und Filter („nur Strukturen mit Bild / ohne Funktion“), Details-Seite in einklappbare Abschnitte gliedern, Today mit Knopf „Study list“.

## 48. Studienliste: einzelne Struktur wählen (2026-12-08)

**Fehler (von Holger gemeldet):** Im Auswahlmodus wählte ein Tipp auf eine Struktur (z. B. Heart) immer alle Unterstrukturen mit; die Struktur allein ließ sich nicht wählen.

**Geändert:** Tipp auf die Zeile wählt nur diese Struktur. An Zeilen mit Unterstrukturen steht ein Knopf „＋n“ (n = Zahl darunter), der alles darunter hinzufügt oder wieder entfernt. Strukturseite hat „Add to study list“ (nur diese) und „Add with substructures (n)“. Markierung: ☑ gewählt, ▣ nur etwas darunter gewählt. Tests `test_study.py` und `test_study_manage.py` angepasst.

## 49. Update-Hinweis zuverlässiger (2026-12-08)

**Meldung von Holger:** Die App zeigte das Band „Neue Version“ nicht. **Wahrscheinliche Ursache:** Der Service Worker sucht nur beim Öffnen der Seite nach einer neuen Version; eine installierte App bleibt auf dem Handy oft tagelang im Hintergrund und wird nur fortgesetzt, nicht neu geladen. (Serverseitig stimmte der Stempel in `sw.js` auf `main`; ob GitHub Pages ausgeliefert hat, ist von hier aus nicht prüfbar.)

**Geändert:** Prüfung auch beim Zurückkehren in die App und alle 30 Minuten; Menü ☰ → „Check for updates“ (meldet Stand oder zeigt das Band) und „Reload app files“ (Service Worker und App-Dateien-Cache löschen, Daten bleiben). Test in `test_catalog.py`.

**Offen:** Auf dem Handy bestätigen. Wer noch die alte Version hat, muss sie einmal komplett schließen und neu öffnen (eventuell zweimal), bis das Band erscheint.

## 50. Detailseite neu geordnet (2026-12-08)

**Anlass:** Holger: Das Muster der Details-Seite ergebe wenig Sinn. Vorher kamen nach dem Titel drei Knopfreihen (auch Bearbeiten), dann Bilder, „Part of“, „Consists of“, Etymologie und erst weit unten die Funktion. **Geändert:** Inhalt zuerst (Funktion, Etymologie, Bilder, Bestandteile als Chips, Verbindungen), Bearbeiten-Knöpfe ans Ende, „Part of“ als eine Zeile unter dem Titel (der Pfad steht schon oben), leere Etymologie ausgeblendet. Gleiche Logik für Verbindungsseiten. **Offen:** Rückfrage, ob mit „Details“ genau diese Seite gemeint war.

## 51. Lernen: Karten und Multiple Choice zusammen (2026-12-08)

**Anlass:** Holger: Der Learn-Knopf führte nur zu den Karteikarten, nicht zu Multiple Choice; beides sei Lernen. **Ursache:** Fragen kamen nur für Karten im Status `review`; wer neu anfängt, sah nur Karteikarten. **Geändert:** Neue Karten erscheinen zuerst als Karteikarte, danach (Wiederkehr nach der Bewertung oder in der Wiederholung) als Frage. Zusätzlich Auswahl „How to learn“ in der Lernsitzung: Cards + questions / Flashcards only / Questions only. Tests angepasst (`test_learn`, `test_study`), neue Prüfungen in `test_srs.py`.

## 52. Rückgängig-Knopf beim Lernen (2026-12-08)

**Anlass:** Holger bat um Verbesserungsvorschläge. Ein Fehltipp auf dem Handy (Again statt Good) verfälscht sonst den Lernplan. **Geändert:** „↶ Undo last answer“ in der Lernsitzung und im Karteikarten-Modus (eine Stufe zurück: Karte, Tageszähler, Quiz-Statistik und Warteschlange werden wiederhergestellt). Test in `test_srs.py`. **Weitere Vorschläge (nicht gebaut):** Tagesziel und Serie, „Vorlernen“ wenn nichts fällig ist, Suchfeld und Filter im Baum, Einklapp-Abschnitte auf der Detailseite, Dunkelmodus, eigene Notizen je Struktur, Eselsbrücken-Feld, Bilder-Beschriftungsaufgaben, Fortschritts-Verlauf (Kalender).


## 53. Extras-Paket (2026-12-08)

Auf Holgers Wunsch („Mach einfach alles“) umgesetzt: Gliederungsfilter, eigene Notizen/Eselsbrücken, Theme Auto/Hell/Dunkel, Tagesziel und Serie, Lernkalender (28 Tage), „Study ahead“ wenn nichts fällig ist, einklappbare Abschnitte auf den Detailseiten (Edit zugeklappt). Dazu Undo (Commit 71f576d). Test `test_extras.py`; alle 14 Testdateien grün. Offen: Bedienung auf dem echten Handy, Verlauf (`hist`) wird nicht exportiert/importiert (nur lokal).


## 54. Today-Zähler klickbar, Datensatz Zellbiologie (2026-12-08)

Auf Today sind die Zähler (new / learning / to review) und „study list“ jetzt Knöpfe; „open“ ist nur Text. Neuer Datensatz Cell Biology (Membran und Transport, Organellen, Zytoskelett, Verbindungen, Biomoleküle, Genexpression, Signalwege, Zellzyklus, Zelltod, Zelltypen, Methoden). Offen: fachliche Prüfung gegen ein Lehrbuch, Bilder über „Suggest images“.


## 55. Einstellungen übersichtlicher, Lernart „Type the answer“ (2026-12-08)

Einstellungsdialog in drei Gruppen mit Erklärung, dass die Abstände für Karten und Fragen gemeinsam gelten; Voreinstellungen; Feinwerte eingeklappt; Lernart auch im Dialog wählbar. Neue Lernart: Namen eintippen. Ideen offen: Lückentext, Wahr/Falsch, Paare zuordnen, Wegfolge ordnen, Rückrichtung (Funktion → Name als Karte), Bild beschriften.


## 56. Bildquelle Openverse ersetzt durch Wellcome Collection (2026-12-09)

Openverse lieferte auf Holgers Handy nichts. Ersatz: Wellcome Collection (`api.wellcomecollection.org/catalogue/v2/images`, kein Schlüssel; nur Bilder mit offener Lizenz). Antwortform nur mit Mocks getestet; Wikimedia und Wikidata funktionieren laut Holger. Offen: Wellcome auf dem Handy bestätigen; weitere Kandidaten NIH Open-i (Lizenz je Artikel), Wikipedia-Titelbilder.

## 57. Wellcome-Bilder und Kurzfassung der CLAUDE.md (2026-12-09)

Wellcome-Treffer zeigten kein Bild: Die Antwort liefert als `thumbnail.url` die `info.json`-Adresse. Die App baut jetzt aus der IIIF-Basis die Bildadressen (`/full/!320,320/0/default.jpg`, `/full/!800,800/0/default.jpg`); Test in `test_image_sources.py`. Auf dem Handy noch zu bestätigen. `CLAUDE.md` von 23 KB auf etwa die Hälfte gekürzt (Feature-Chroniken stehen hier im Masterplan). Holger erlaubt dauerhaft, getestete Änderungen selbst nach `main` zu bringen (Fast-Forward, kein Force-Push).
