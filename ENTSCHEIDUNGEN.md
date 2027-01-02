# Entscheidungen und ihre Gründe

Kurzliste dessen, was man dem Code nicht ansieht. Neue Entscheidungen hier ergänzen (Datum, Entscheidung, Grund). Die lange Chronik liegt in `docs/archiv/` und wird nur gezielt gelesen (`grep`).

## Aufbau und Arbeitsweise
- **2026-12-08 Zwei getrennte Anwendungen** (Lern-App, Wissensdatenbank). Lernen hat Vorrang; die Wissensdatenbank ruht. Entwicklung direkt im Repository mit Claude Code, das Colab-Notebook bleibt Archiv. Archiv zur Wissensdatenbank: `docs/archiv/MASTERPLAN_wissensdatenbank_1-31.md`.
- **Eine einzige `index.html`**, Vanilla JS, kein Build-Schritt: läuft offline und auf dem Handy ohne Werkzeuge; Holger kopiert nichts von Hand.
- **Android zuerst, iPhone später.** Repository ist öffentlich (GitHub Pages). Eine APK nur, falls der Browser-Speicher nicht reicht.
- **2026-12-09 Claude darf getestete Änderungen selbst nach `main` bringen** (Fast-Forward, kein Force-Push). Pages liest `main`.

## Datenmodell
- **„Enthält / Teil von“ nur in `parent`, nie als Kante.** Frühere Datensätze hatten es als Kanten; das machte Verbindungen unbrauchbar. Datencheck und `buecher/bauen.py` melden Verstöße. Analyse: `learning-app/REVIEW.md` Abschnitt 10.
- **Verweise auf nicht geladene Strukturen bleiben erhalten.** Sonst gehen bei Themen aus mehreren Dateien still Daten verloren.
- **Keine erfundenen Bild-URLs.** Bilder nur aus echten Quellen über „Suggest images“.

## Datensätze und Bibliothek
- **2026-12-08 Kein eingebauter Datensatz.** Gründe: später viele Datensätze, doppelte Einträge („built in“ und eigene Kopie) verwirrten, `index.html` war 170 KB größer. Datensätze sind JSON-Dateien, Import oder Katalog.
- **Keine automatische Zusammenführung** mit neuen Versionen: Konflikte mit eigenen Änderungen und Bilderlinks. Stattdessen Ersetzen mit Sicherungskopie (Fortschritt wird mitkopiert). Möglicher späterer Knopf „Bilder übernehmen“ (Zuordnung über Struktur-ID).
- **Inhalte aus Fachwissen, nicht gegen ein Lehrbuch geprüft.** Holger meldet Fehler, sie werden in den Textquellen korrigiert.

## Lernen
- **Anki-V2-Verfahren** für Spaced Repetition; eine Planung pro Karte für Karteikarten **und** Fragen. Lerntag beginnt um 4 Uhr. Alte Leitner-Einträge werden beim Lesen umgerechnet (`normCard`).
- **Eigene Wiederholungszeiten (2027-01-02, von Holger gewünscht, wie in der Koran-App):** in den Lerneinstellungen statt „Automatisch“ wählbar: Liste von Abständen (Minuten bis Monate), danach immer wieder oder fertig; nicht gewusst = wieder von vorn. Standard bleibt Anki. Kürzere neue Zeiten rücken wartende Karten vor, nie nach hinten.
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

## Repositories
- **2026-12-09 Pokémon Garden ausgelagert:** Das Kinderspiel (`pokemon-garden/`) hat mit Lern-App und Wissensdatenbank nichts zu tun und liegt jetzt im eigenen Repository `HolgerBuick/Pokemonlabyrint` (Dateien im Hauptverzeichnis, alle Pfade relativ, daher unverändert lauffähig). Im Verlauf dieses Repositorys bleibt die alte Fassung erhalten (Commit 565ca24).

## Arbeitsweise
- **2026-12-10 Kurze CLAUDE.md, Details auslagern:** Nach Anthropics Hinweisen zu Kontext und langen Agenten-Aufgaben ist `CLAUDE.md` nur noch die Kurzfassung mit den Stolperfallen; Aufbau-Details stehen in `learning-app/ARCHITEKTUR.md` (gezielt mit `grep`), der Arbeitsstand in `STAND.md`. Spart Tokens in jeder Sitzung, ohne dass Regeln verloren gehen.
- **2026-12-10 index.html vorerst nicht aufteilen:** Erwogen war `src/` plus Script, das wieder eine einzige `index.html` baut. Bei ~150 KB reicht gezieltes Lesen mit `grep` und Zeilenbereichen. Neu prüfen, wenn die Datei deutlich wächst (etwa über 250 KB) oder viele neue Funktionen anstehen.

## 2026-12-10 · Bilderspeicher: Browser oder eigener Ordner (SD-Karte)
- Schlüssel eines Bildes ist seine Web-Adresse; eine Datei pro Bild für alle Datensätze. Dadurch keine Vermischung, und ein gelöschter, später wieder importierter Datensatz findet seine Bilder.
- Ordner statt Browser nur auf Wunsch (nicht Standard): die Erlaubnis muss nach einem Neustart oft neu erteilt werden, und eine entfernte SD-Karte soll die App nicht kaputt machen (Fallback: Bild aus dem Web).
- Verwaiste Bilder bleiben bewusst liegen, bis „Remove unused images“ sie entfernt. Beim Wechsel Ordner → Browser bleiben Dateien ohne bekannte Adresse im Ordner (Adresse nicht rekonstruierbar); fremde Dateien im Ordner werden nie angefasst.

## 2026-12-10 · Weitere Lernmethoden als Fragefilter
- Vier neue Methoden (Name the structure, Describe it, Relations, Pictures only) sind nur Filter auf die vorhandenen Fragen und Karten. Der Kartenplan bleibt einer pro Karte, egal wie sie gefragt wird. Karten ohne passende Frage fallen auf die Karteikarte zurück; bei „Pictures only“ und „Describe it“ werden Karten ohne Bild bzw. Funktionstext gar nicht erst aufgenommen.
- Erwogen, aber nicht gebaut: „Odd one out“ und Reihenfolge-Aufgaben in der Lernsitzung (Reihenfolge gibt es bereits als Spiel unter Practice).

## 2026-12-11 · Gesamt-Review der Lern-App
- **Gesamtsicherung statt Einzelexporte:** Eine Datei enthält alle Datensätze, den Fortschritt, den Verlauf und die Einstellungen; das ist die Absicherung gegen Handyverlust und Browser-Löschung. Beim Wiederherstellen werden identische Datensätze still übersprungen, geänderte über den bekannten Duplikat-Dialog erfragt (nie stilles Überschreiben, passt zu „was auf dem Handy liegt, gehört dem Nutzer“). Bilder sind nicht in der Sicherung (zu groß); sie kommen über ihre Web-Adresse wieder.
- **Teilen nur, wo es geht:** Der Menüpunkt „Share backup“ erscheint nur, wenn der Browser Dateien teilen kann (Android-Chrome); sonst bleibt der normale Download.
- **Erinnerungsband mit Knopf:** Die 14-Tage-Erinnerung hat jetzt „Back up now“, weil ein Hinweis ohne direkten Weg meist ignoriert wird.
- **Schnellrunde ohne Kartenplan:** wie die anderen Spiele; nur der Bestwert wird gespeichert.
- **Bereichsfeld zeigt einen Namen nur, wenn diese Struktur der Bereich ist:** Vorher stand dort die zuletzt angetippte Struktur, auch wenn „Whole dataset“ gewählt war, und das wirkte wie ein Filter.
- **Bild-Fehlermeldung im Hintergrund nur einmal pro Sitzung:** Sie überdeckte andere Meldungen; Wiederholen geht über „Offline images“.
- **Textgröße über eine CSS-Variable (`--fz`)** statt Browser-Zoom: wirkt nur auf Text, das Layout bleibt handytauglich.
- **Quiz: nie eine zweite richtige Antwort.** Falsche Antworten dürfen die gefragte Struktur nicht enthalten (sonst wäre „Papillary muscle belongs to Heart“ auch richtig), keinen gleichen Funktions- oder Herkunftstext und kein gleiches Bild haben; bei Verbindungen nicht dasselbe Paar und nicht ein anderes Ziel derselben Verbindung. Anlass: Viele Strukturen teilen eine Herkunftsangabe (rund jede vierte, z. B. „Greek pyramis 'pyramid'“), und die Wahr/Falsch-Frage „X is part of Y“ konnte die übergeordnete Struktur nehmen und die wahre Aussage als falsch werten. Teile der gefragten Struktur (bei Bild- und „leads to“-Fragen nur halb falsch) werden gemieden, solange noch drei andere falsche Antworten übrig sind; in sehr kleinen Datensätzen dürfen sie vorkommen, damit überhaupt eine Frage entsteht. Nähe-Ablenker (Geschwister) bleiben, damit die Fragen fordernd bleiben. Gleiches gilt für „Match pairs“ (keine zwei gleichen Beschreibungen).
- **Bereichsmenü „Whole dataset“ statt „Whole graph“:** überall sonst heißt es „dataset“.
- **Keine Leistungsarbeit nötig:** Messung mit 337 Strukturen: Today 6 ms, Gliederung 2 ms, 20 Quizfragen 8 ms.
- **Verbindungstexte erweitert:** 122 sehr kurze Funktionstexte (unter 40 Zeichen) in Herz-Kreislauf, Nervensystem und Zellbiologie auf 1–2 Sätze mit Lage, Mechanismus und klinischem Bezug gebracht (aus Fachwissen, nicht gegen ein Lehrbuch geprüft). Dazu schwache Herkunftsangaben der EKG-Wellen („Letter“) und der Zellzyklus-Phasen ausformuliert. Handy-Kopien ändern sich nicht von selbst: Katalog → „Get again“.

## 2026-12-19 · App teilen
- ☰ → „Share this app with someone“ öffnet einen Dialog mit dem Link, „Share…“ (Teilen-Menü des Handys, nur wenn vorhanden) und „Copy link“. Geteilt wird nur der Link, nie eigene Datensätze oder Fortschritt (dafür gibt es die Sicherung); der Empfänger holt Datensätze aus dem Katalog.
- Link = die eigene Web-Adresse der App; aus einer Datei, der Chat-Vorschau oder localhost geöffnet, gilt die GitHub-Pages-Adresse `https://holgerbuick.github.io/colab-knowledge-graph/learning-app/` (`APP_URL`). Kein QR-Code (bräuchte eine fremde Bibliothek oder viel eigenen Code).

## 2026-12-23 · Datensatz-Updates, Suche, automatische Sicherung
- **Update statt „Get again“:** Ein Katalog-Datensatz merkt sich Version (`src.sha`) und einen Fingerabdruck jedes Originaltexts (`src.base`). So erkennt das Update eigene Änderungen: Sie gewinnen, alles andere kommt aus der neuen Version. Notizen, Bilder, eigene und selbst gelöschte Einträge bleiben, wie sie sind. Verbindungen werden über Anfang, Ende und Name erkannt, nicht über die laufende Nummer, damit der Lernfortschritt an der richtigen Karte bleibt.
- **Kopien ohne Version (vor heute geholt):** Eigene Textänderungen sind dort nicht erkennbar, die neuen Texte gewinnen. Deshalb behält jedes Update die vorige Fassung im selben Eintrag (`old`), Rückweg über ☰ → Library → „Undo update“. Bewusst keine Sicherungskopie als eigener Datensatz, weil sie „Today“ verdoppeln würde.
- **Nie automatisch:** „Today“ weist nur hin, geändert wird erst auf Knopfdruck („was auf dem Handy liegt, gehört dem Nutzer“).
- **Zweitnamen nur, wenn sie wirklich dasselbe bezeichnen**, weil sie auch als getippte Antwort gelten. Krankheiten („heart attack“) sind keine; dafür zeigt die Suche ähnliche Namen.
- **Automatische Sicherung nur mit gewähltem Ordner**, einmal am Tag. Es bleiben die neuesten drei und immer die größte Datei, damit eine fast leere App nie eine volle Sicherung verdrängt.
- **Quiz und Spiele zählen für Tagesziel und Serie**, ändern aber weiterhin keinen Kartenplan.

## 2026-12-23 · Datensatz Muskeln
- **Verbindungen = Nerv → Muskel und der Ablauf der Kontraktion.** Ansatz und Ursprung stehen im Funktionstext, weil die Knochen in einem anderen Datensatz liegen.
- **Verbindungen heißen nach der Bewegung** („Motor supply for lifting the arm to the side“), nicht nach dem Muskel, damit das Quiz die Antwort nicht verrät. `test_muscular.py` prüft das.

## 2026-12-23 · Datensatz Atmung
- **Muskeln, Nerven und Hämoglobin stehen hier noch einmal**, obwohl es sie in anderen Datensätzen gibt: Jeder Datensatz soll allein lernbar sein, und Verbindungen über Dateigrenzen gibt es noch nicht (Phase 3).
- **Häufige Krankheiten sind dabei**, aber nur kurz und als Beispiel dafür, was ein Teil normalerweise leistet.

## 2026-12-23 · Viele Datensätze gleichzeitig
- **„New cards per day“ gilt für alle Datensätze zusammen.** Vorher galt es je Datensatz: sieben Datensätze ergaben 140 neue Karten am Tag und wenige Tage später eine nicht mehr schaffbare Menge an Wiederholungen. Wiederholungen bleiben je Datensatz begrenzt, damit nichts Gelerntes liegen bleibt. Wer mehr will, bekommt mit „＋ 20 more new“ Nachschub.
- **Reihenfolge auf Today:** offener Datensatz, dann solche mit Wiederholungen, dann begonnene, dann neue. Alle behalten dieselben Knöpfe (Entscheidung vom 2026-12-09).
- **Datensatz Verdauung:** Weg der Nahrung, Säfte und Aufnahme als Verbindungen; Bauchgefäße nur, soweit sie für den Darm nötig sind.

## 2026-12-23 · Zweite Durchsicht und Datensatz Harnwege
- **Neue Karten vom Überblick zum Detail** (`overviewOrder`): erst die oberen Ebenen der Gliederung, Verbindungen erst nach ihren beiden Enden. Vorher rein zufällig, sodass man oft mit einem Detail ohne Zusammenhang anfing. Umstellbar auf „Mixed“ (Study settings, `srs.mixNew`).
- **Getippte Antworten:** Ein Tippfehler wird nur verziehen, wenn keine andere Struktur gleich nah oder näher ist (`typedRight`). Sonst galt „adductor hallucis“ als richtig für „Abductor hallucis“.
- **Eine Lernrunde überlebt das Nachschlagen** (`canResume`), höchstens zwei Stunden und nur, wenn sich Bereich, Einstellungen und Karten nicht geändert haben. „Learn this“ und ein geänderter Bereich beginnen immer neu.
- **Export eines einzelnen Datensatzes zählt nicht als Sicherung**, weil der Lernfortschritt darin fehlt; die Erinnerung bleibt also bestehen.
- **„Reset progress“ behält die Studienliste**, denn die Rückfrage nennt nur Karten und Quiz.
- **Quizfragen verdecken den Namen im Funktionstext** (`maskPhrase`), auch Zweitnamen.
- **Datensatz Harnwege:** Die Regelkreise (ADH, Renin-Angiotensin-Aldosteron, Macula densa) sind als Verbindungen angelegt, damit „Order the path“ sie abfragt.

## 2026-12-23 · Datensatz Hormone
- **Rückkopplungen sind eigene Verbindungen** (z. B. Cortisol → CRH), damit jede Achse als Kreis sichtbar ist. Ihre Namen nennen die Wirkung („Report: enough stress steroid“), nicht das Ziel.
- **Hormone stehen bei ihrer Drüse**, auch wenn Niere, Herz und Verdauung sie im eigenen Datensatz schon haben; jeder Datensatz soll allein lernbar sein.

## 2026-12-23 · Datensatz Immunsystem
- **Lymphgefäße gehören hierher**, nicht zum Kreislauf, weil Lymphknoten und wandernde Abwehrzellen ohne sie nicht verständlich sind.
- **Hemmende Wirkungen sind auch Verbindungen** (z. B. PD-1 → Killerzelle); der Name sagt, dass gebremst wird („Brake in the tissue“).

## 2026-12-23 · Karte, gemeinsame Lernrunde, Test und Datensatz Fortpflanzung
- **Karte in Ebenen statt frei schwebendem Netz:** oben, was vorher kommt, unten, was folgt. Auf dem Handy bleibt das lesbar, passt in die Breite und braucht keine Fremdbibliothek. Vorgabe zwei Schritte, volle Ebenen werden mit „＋ more“ gekürzt.
- **„Learn all together“ nimmt neue Karten nur aus begonnenen Datensätzen** (oder dem geöffneten). Sonst kämen bei elf Datensätzen jeden Tag Karten aus allen Gebieten durcheinander. Das gemeinsame Tageslimit gilt weiter.
- **Der Test ändert den Kartenplan nicht**, sondern zeigt nur Lücken; Fehler lassen sich in die Studienliste übernehmen. Antworten erscheinen erst am Ende.
- **„Also in other datasets“ vergleicht nur Namen und Zweitnamen**, bis es globale IDs gibt (Phase 3).
- **Datensatz Fortpflanzung enthält Schwangerschaft, Entwicklung und Geburt**, weil Hormone, Plazenta und Kreislauf vor der Geburt nur zusammen verständlich sind.

## 2026-12-23 · Erklärte Fehler, Wege, Zusammenfassung und Datensatz Haut und Sinne
- **Nach einem Fehler wird auch die gewählte Antwort erklärt** (`whyNot`), weil Verwechslungen meist zwei ähnliche Strukturen betreffen. Nicht bei Richtig/Falsch und Lücken, dort gäbe es nichts zu erklären.
- **„Way to…“ folgt zuerst den Pfeilen.** Gibt es nur den umgekehrten Weg, wird er angeboten; sonst zeigt die App die kürzeste Verknüpfung und kennzeichnet Schritte gegen die Richtung.
- **Die Zusammenfassung bewertet nichts** und ändert den Kartenplan nicht; sie ist zum Lesen, Abdecken und Drucken da.
- **Haut und Sinne sind ein Datensatz**, weil die Haut selbst ein Sinnesorgan ist. Seh- und Hörbahn stehen auch im Nervensystem; jeder Datensatz soll allein lernbar sein.

## 2026-12-23 · Verbundene Datensätze, Essentials, alles laden und selbst aktualisieren
- **Datensätze werden beim Anzeigen verbunden, nicht in den Dateien.** Jeder bleibt allein lernbar. Zusammengefügt wird über Namen und Zweitnamen; Kürzel bis drei Buchstaben zählen nicht, und eine kleine Liste trennt gleiche Namen mit anderer Bedeutung (Foramen ovale in Herz und Schädel, Hauptzellen in Magen und Nebenschilddrüse).
- **Ein Weg im geöffneten Datensatz geht vor,** auch wenn über andere ein kürzerer führt.
- **Essentials werden berechnet statt von Hand gepflegt.** 4.377 Strukturen sind bei 20 neuen Karten am Tag fast ein Jahr; der Einstieg über das Wichtigste ist in Wochen zu schaffen. Eine fachliche Auswahl kann später dazukommen.
- **Datensatz-Updates kommen von selbst** (Wunsch von Holger, ersetzt „nur auf Knopfdruck“). Eigenes bleibt, der Rückweg auch; wer zurückgeht, bekommt dieselbe Fassung nicht erneut. Nie mitten im Lernen. Datensätze ohne Katalog-Herkunft werden nur angeboten, weil eigene Texte dort nicht erkennbar sind.
- **Beim ersten Öffnen fragt die App auf der Startseite**, statt ungefragt zu laden. Neue Datensätze werden einmal angeboten, gelöschte nicht wieder.

## 2026-12-23 · Fallbeispiele
- **Fälle sind eine eigene Datei, kein Datensatz,** weil sie Strukturen aus mehreren Datensätzen verbinden. Der Bau bricht ab, wenn eine genannte Struktur fehlt.
- **Jede falsche Antwort hat eine eigene Begründung,** und am Ende werden die Ereignisse geordnet: Ursache und Wirkung sind das eigentliche Lernziel.
- **Die richtige Antwort darf nicht an der Länge erkennbar sein** (Test: höchstens 40 % sind die längste).
- **Fälle kommen seltener wieder als Karten** (14, 45, 120 Tage, nach Fehlern 3). Zu frühes Wiederholen verlängert den Abstand nicht.
- **Hinweis „keine medizinische Beratung“** steht auf der Übersichtsseite.

## 2026-12-23 · Gleiche Angaben in allen Datensätzen
- **Steht eine Zahl in mehreren Datensätzen, muss sie überall gleich sein.** Nennen Quellen verschiedene Werte, steht überall dieselbe Spanne (z. B. 100 bis 500 Millionen Nervenzellen im Darm). Vor einer Änderung mit `grep` in allen Quellordnern und den Fallbeispielen suchen.

## 2026-12-23 · Verwechslungen, Wortstämme, Vorlesen
- **Eine falsche Antwort ist eine Information:** gemerkt wird das Paar (richtig, gewählt), nicht nur der Fehler. Nicht gemerkt werden Schnellrunde (Tippfehler aus Eile), Wahr/Falsch, Lückenwörter und Verbindungsnamen.
- **Ein Paar gilt nach drei fehlerfreien Runden an verschiedenen Tagen als unterschieden.** Es bleibt gespeichert, damit eine ältere Sicherung es nicht zurückbringt.
- **Wortstämme werden aus den vorhandenen Herkunftsangaben gelesen**, keine eigene Datei. Deshalb die Schreibweise `Greek haima 'blood' + philos 'loving'` in den Quelltexten beibehalten. Feste Wendungen aus mehreren Wörtern zählen nicht als Stamm. Antworten mit ähnlicher Bedeutung (`ROOT_SAME`) stehen nie nebeneinander.
- **Vorlesen ändert den Lernplan nicht** und endet beim Verlassen der Seite. Der Bildschirm bleibt an, weil viele Handys sonst verstummen.

## 2026-12-23 · Deutsche Fassung
- **Zwei Seiten, ein Speicher:** `de.html` wird aus `index.html` erzeugt. So gibt es nur einen Code, und der Bau bricht ab, sobald ein Text nicht übersetzt ist.
- **Der deutsche Datensatz ist eine zweite Textfassung, kein zweiter Datensatz:** gleiche ids, gleicher Titel als Schlüssel. Nur deshalb überleben Lernstand, Notizen und Bilder das Umschalten.
- **Deutscher Name zuerst, Fachwort als Zweitname oder in Klammern;** wo nur das lateinische Wort üblich ist, bleibt es. Der englische Name steht dabei und dient der Bildersuche.
- **Herkunftsangaben werden mit einer Wortliste übersetzt** (rund 1.900 Bedeutungen), damit dasselbe Wort überall gleich übersetzt ist.
- **Zahlen müssen in beiden Sprachen gleich sein;** der Bau prüft das bei jedem Text.
- **Deutsch wird angeboten, nicht erzwungen** (nur bei deutscher Handysprache, bis man sich entschieden hat).
- **Kein Umschalten ohne Neuladen der Seite:** großer Umbau für etwa eine Sekunde Gewinn. Stattdessen merkt sich die App die Stelle und kehrt dorthin zurück. Ein laufendes Quiz oder ein Fall beginnt dabei neu, eine Lernrunde nicht.
- **Den Knopf „EN / DE“ gibt es nur auf der Strukturseite,** nicht auf Lernkarten, damit diese übersichtlich bleiben und nichts verraten.

## 2026-12-23 · Aufräumen der Oberfläche
- **Jede Funktion hat einen festen Ort:** Lernarten auf „Alle Lernwege“, Alltägliches auf der ersten Menüseite, Seltenes (Bearbeiten, Dateien, Bilder) auf der zweiten. Neue Lernarten kommen auf die Seite „Alle Lernwege“, nicht ins Menü.
- **Knöpfe stehen dort, wo sie hingehören:** Zusammenfassung bei „Besteht aus“, Karte und Vergleich bei „Verbindungen“. Oben nur Lernen, Studienliste, Sprache.
- **Erst die Frage, dann die Einstellungen:** Datensatz, Struktur, Umfang und Lernart stehen in einer Zeile und klappen auf Tippen auf.
- **Today:** nur der geöffnete Datensatz ausführlich, die übrigen als Zeile (ab vier Datensätzen), nicht begonnene eingeklappt.
- **Fragen auf der Strukturseite** beginnen mit dieser Struktur, dann kommen ihre Teile (ohne Teile: die Nachbarn). Diese Wahl ist von der Quiz-Seite getrennt.
- **Schriftgrößen im CSS immer mit `calc(…px*var(--fz,1))`,** sonst wirkt „Schrift: Größer“ dort nicht (Ausnahme: Leiste unten, kein Platz).
- **Lernplan (2026-12-24, von Holger gewünscht, „nicht unübersichtlich“):** kein neuer Menüpunkt, sondern ein Knopf unten auf Today, der mit laufendem Plan zu einer Zeile oben wird; dafür entfiel dort „Library“ (steht im Menü). Der Plan ändert nur die Tagesmenge neuer Karten, nicht die Abstände der Wiederholungen. Reserve zum Wiederholen: 15 % der Zeit, höchstens 10 Tage.
- **Online speichern (2026-12-24):** Code (16 Zeichen) statt Konto und E-Mail; der Server sieht nur Unlesbares, deshalb kann ohne Code niemand helfen. Es werden nur eigene Dinge übertragen (Lernstand, Notizen, eigene Einträge, Listen, Einstellungen), keine Katalogtexte. Bei gleichzeitiger Änderung desselben Eintrags bleiben beide Texte (der andere in der Notiz). Auf einem Gerät gelöschte eigene Datensätze bleiben auf dem anderen. Ohne erreichbaren Server zeigt die App nur die Datei-Sicherung.
- **Karte auf der Strukturseite (2026-12-24, Wunsch von Holger):** ein Schritt in jede Richtung, nur der eigene Datensatz; Antippen eines Feldes öffnet die Struktur (in der großen Karte rückt es in die Mitte). Die Liste bleibt eingeklappt, die App merkt sich, ob sie offen war.
- **Menüführung (2026-12-24, Wunsch von Holger: „man soll immer wissen, wo man ist“):** vier feste Orte, jede Funktion an genau einer Stelle, das Menüfenster ☰ ist eine normale Seite („Mehr“). Der Tab „Lernen“ öffnet immer die Startseite und bietet eine laufende Runde zum Fortsetzen an, statt mal dies und mal das zu zeigen. „Details“ ist kein eigener Tab mehr, eine Strukturseite gehört zu „Nachschlagen“.
- **Farben (2026-12-24, Wunsch von Holger):** Hauptknöpfe hell getönt mit dunkler Schrift (`--pb`, `--pt`) statt kräftigem Blau.
- **Fälle als Detektivarbeit (2026-12-24):** Untersuchungen (freiwillig) und Verdacht zählen nicht für das Ergebnis und werden erst am Ende aufgelöst, damit man frei raten darf. Diagnose steht vorher nirgends, in der Liste erst nach dem Lösen.
- **Bilder teilen (2026-12-24, Holgers Wunsch):** Freigeben und Übernehmen sind zwei getrennte Entscheidungen, beide zuerst aus. Übertragen werden nur Links mit Beschriftung und Quelle, ohne Namen, und nur von Wikimedia und Wellcome: freie Lizenzen, keine anstößigen oder ausspähenden fremden Adressen, keine Bilddateien auf dem Server. „Passt nicht“ von zwei Personen nimmt ein Bild für alle heraus. Freigeben braucht das Online-Speichern, damit man es zurücknehmen kann.
- **Lerngruppe (2026-12-24, Holger: „ja, baue die lerngruppe“):** Eine Gruppe je Person, ohne Verwalter und ohne Rauswerfen: Wer den Code hat, gehört dazu (steht so im Fenster). Verschlüsselt wie das Online-Speichern, deshalb sind hier auch Bilder anderer Webseiten erlaubt. Notizen sind zuerst aus. Lernstand wird nie geteilt. Themen anderer werden erst auf Tippen geladen, eine neue Fassung ebenso. Wer geht, nimmt seinen Teil mit; Übernommenes bleibt.
- **QR-Code nur für eigene Geräte (2026-12-24):** Der Code steht hinter `#` und geht so an keinen Server; vor dem Verbinden wird immer gefragt, weil ein fremder Code die eigenen Daten preisgäbe. Für andere Personen gibt es nur den QR-Code der App ohne Code.
- **Weitere Bildquellen geprüft (2026-12-24):** dazu kamen Wikipedia-Artikel und eine gezielte Suche nach Lehrbildern auf Commons (OpenStax, Blausen, Servier, Gray). Open-i: Lizenz je Bild verschieden, Zugriff aus dem Browser nicht belegt; Openverse bleibt draußen (enge Tagesgrenzen, lief auf Holgers Handy nicht).
- **Sicherungsdatei Version 2 (2026-12-24, Holger: „warum so riesengroß?“):** nur eigene Dinge (`own` wie beim Online-Speichern) und die Namen der Datensätze; deren Texte holt das Zurückholen aus dem Katalog (braucht dann Internet). Alte Dateien (Version 1) gehen weiter. Zurückholen fügt nur hinzu, leert nie etwas.
- **Bildlinks beim Abgleich (2026-12-24, Wunsch von Holger):** erst holen, dann zusammenführen, dann hochladen. Haben beide Geräte Bilder an derselben Stelle, bleiben alle. Ein neu geladener oder zurückgesetzter Datensatz (andere Marke `born`) zählt nie als Löschung; nur einzeln entfernte Bilder verschwinden überall.
- **„Mehr“ für normale Nutzer (2026-12-24, Holger):** sichtbar nur Themen holen, Sichern, Sprache, Schrift, Farben, Version, Teilen; Bibliothek und Import stehen eingeklappt unter „Für Fortgeschrittene“.
- **KI-Auftrag (2026-12-24, Wunsch von Holger: einfach, auch aus einer Vorlesung):** Datei hängt man in der KI an, die App liest keine PDFs. Bei Dokumenten darf die KI nichts dazuerfinden. Standard etwa 60 Einträge, weil sehr lange Antworten abbrechen. Keine Bildlinks von der KI (oft erfunden).
- **Speicherdienst eigenständig (2026-12-24, Holger: „soll unabhängig sein“):** eigener Container, eigener Ordner, eigene Daten; nichts davon im Repository des Inselspiels. Gemeinsam ist nur der https-Eingang (Caddy des Spiels), der über `docker-compose.override.yml` eine Weiche `/api/lernstand` bekommt. Ändert das Inselspiel einmal seine `Caddyfile`, muss die Kopie in `/opt/lernapp/Caddyfile` angepasst werden. Aktualisieren nur von Hand (gleicher Befehl), nichts läuft von selbst.
- **Krankheiten als eigene Bibliothek (2026-12-24, Wunsch von Holger):** eigener Datensatz statt Text im Programm, erreichbar bei den Fällen. Texte haben immer drei Teile (was passiert, typische Zeichen, Behandlung). Deutscher Alltagsname zuerst, Fachname als Zweitname. Gleichnamiges in den Organ-Datensätzen bleibt dort und wird verknüpft, nicht verschoben. Ohne Dosierungen; „zum Lernen, keine medizinische Beratung“.
- **Warnzeichen (2026-12-24):** eigener Absatz mit Randstrich, nur bei Krankheiten, bei denen man sonst zu lange warten könnte oder die harmlos aussehen. Wo Leitlinien sich widersprechen (z. B. Kühldauer bei Verbrennung), steht beides mit Land dabei, statt eine Zahl zu wählen. Umstrittenes (Alzheimer-Antikörper, Kortison beim Hörsturz) heißt auch so.
- **Vier Ebenen statt Medizin-App (2026-12-24, mit Holger):** Baum und Verbindungen sagen, wie etwas ist; Muster und Beispiele sagen, was damit geschieht. Anamnese, Diagnose, Therapie sind der medizinische Name für beobachten, erklären, eingreifen. Darum kennt das Programm nur die vier Ebenen, und jedes Gebiet bringt seine Wörter mit. Die Medizin wird nicht herausgelöst, sie ist ein austauschbarer Inhalt. Probe: der Fahrrad-Datensatz läuft ohne Sonderregel. Die Teile eines Mustertexts bleiben im Text („Typical: …“) und werden nur im Datensatz benannt: so bleiben Suche, Quiz, Bearbeiten und alte Fassungen gleich. Verworfen: getippte Diagnose (Wortspiel). Zurückgestellt: Bibliothek „Medikamente und Untersuchungen“.
- **Bilder der App wie von einem weiteren Nutzer (2026-12-24, Holgers Idee):** Von Claude gesuchte Bilder werden nicht in die Datensätze eingebaut, sondern sind eine eigene Quelle mit festem Rang (eigene, Lerngruppe, App, andere Nutzer). Kein Konto auf dem Server, sondern eine Datei neben den Datensätzen: für alle da, ohne Online-Speichern, im Git nachvollziehbar. Anders als Bilder fremder Nutzer springen sie auf Karten und im Quiz ein, weil jedes einzeln angesehen wurde. Nur Links, nur freie Lizenzen.
- **Offline-Bilder (2026-12-25):** Der Knopf in „Mehr“ meint alle Datensätze (so steht es auf ihm), das stille Laden im Hintergrund nur den offenen. Nach zwölf Absagen hintereinander hört die App auf zu fragen, weil Wikimedia sonst länger sperrt.
- **Durchsicht ohne Neuschreiben (2026-12-25):** Fehler gezielt behoben statt die eine große Datei umzubauen, damit Lernstand und Notizen sicher bleiben.
- **App in einer anderen Seite (2026-12-25, Wunsch von Holger: beim Lernen das 3D-Modell sehen):** Die Lern-App läuft als Baustein im Projekt „Konsole“. Sie wird nicht kopiert, sondern eingebettet: ein Lernstand, eine Fassung. Sie meldet eine Struktur erst nach der Antwort, sonst verriete das Modell daneben die Lösung. Eine Auswahl von außen reißt keine laufende Lernrunde weg, sondern bietet „Öffnen“ an.
- **Zwei offene Fenster (2026-12-25):** Der Lernstand wird im Ganzen gespeichert. Damit ein zweites Fenster ihn nicht mit einem alten Stand überschreibt, lesen alle offenen Fenster jede Änderung sofort nach.
- **Inhalte anderer Apps (2026-12-25, Wunsch von Holger: ChronoGlobe nach dem Baukastenprinzip anschließen):** Die Lern-App liest zusätzlich den Katalog einer anderen App (`sources` in `index.json`). Texte bleiben dort, wo sie gepflegt werden; nichts wird kopiert. Solche Themen stehen unter eigener Überschrift und kommen nur auf Antippen, damit „Alle holen“ niemandem ein fremdes Fach aufdrängt. Antwortet die andere App nicht, bleibt der eigene Katalog vollständig.
- **Jahr und Ort sind Eigenschaften eines Dings, keine fünfte Ebene (2026-12-25):** `year`, `place`, `geo` am Knoten. Daraus entstehen die Fragen „Wann war das?“, „Wo war das?“, „Was war zuerst?“ für jedes Fach, das Jahre hat. Eine Folge ist eine gewöhnliche Verbindung.
- **Wörter des Fachs aus dem Inhalt (2026-12-25):** `meta.words` ersetzt „Struktur“ und ähnliche Wörter („Welches Ereignis wird hier beschrieben?“). Ohne eigene Wörter bleibt alles wie bisher.
- **Ein Ort für Themen, keine Rückfrage beim Holen (2026-12-26, Holger):** Der Titel über der Gliederung ist nur zum Wechseln da (kurze Liste). Holen, aktualisieren und löschen gibt es einmal, unter Mehr → „Themen“. „Neu holen“ entfällt: Was da ist, hält die App selbst aktuell. „Ersetzen oder beide behalten“ entfällt auch beim Import einer Datei: Die App führt zusammen, Eigenes bleibt, ein Schritt zurück ist möglich, es entstehen keine Kopien. Eine Sicherung überschreibt nie, was auf dem Gerät steht.
- **Eigene Themen zweisprachig (2026-12-26, Frage von Holger):** Deutsch und Englisch ist voreingestellt, weil die App beides kann; das Thema wechselt mit der App. Beide Sprachen liegen in einem Datensatz, damit Lernstand und Notizen nur einmal da sind. Andere Sprachen gibt es für Themen, nicht für die Oberfläche: Jede weitere Oberflächensprache müsste bei jeder Änderung mitgepflegt werden. Zweisprachig sind die Größen kleiner (50/100 statt 60/150), weil lange KI-Antworten abbrechen.
- **Neue Fächer: Inhalte richten sich nie nach Ansichten (2026-12-26, Holger):** Verworfen wurde die Idee, jedem Gebiet vorab ein „Hauptbild“ zuzuweisen: Welche Ansichten es später gibt, wissen wir nicht. Fest sind nur Kennungen (Datensatz und id) und Verbindungen, sie sind später teuer zu ändern. Fach und Regal sind Beschriftung. Ob es zu einem Eintrag ein Bild gibt, sagt die Ansicht in der Konsole je Eintrag. Von den 4.665 Einträgen kennt HumanMed 770 direkt. Vorgeschlagen, nicht entschieden: „Stoffe“ als nächstes Fach, weil es Körper und Geschichte verbindet.
- **Verbindungen zwischen Fächern liegen in der Konsole (2026-12-26, Holger: „ja baue das“):** Sie gehören keinem der beiden Fächer, sonst müsste ein Fach das andere kennen. `refs` an Ereignissen schied aus, weil die Lern-App jeden Eintrag mit `refs` als Muster (Krankheit) behandelt. Pest und Pocken wurden nicht als Krankheiten ergänzt, sie sind nicht häufig.

- 2026-12-26: Online-Abgleich: Ein eigenes Thema überschreibt nie ein gleichnamiges Thema der App. Sind bei einem Thema der App über die Hälfte der Einträge „gelöscht“ und andere an ihrer Stelle, gilt das als Fehlerrest; nur Notizen und Bilder werden übernommen.
- **Ein Aussehen für alle Apps (2026-12-27, Holger: „was optisch noch nicht zusammenpasst“):** Dunkel ist der Anfang (dunkelblau wie HumanMed, Chemie, ChronoGlobe); hell und automatisch bleiben unter „Mehr“ wählbar. Das Menü trägt in allen Apps das Zeichen ⋯.
- **Hell oder dunkel gilt für alle Apps gemeinsam (2026-12-27, Holger):** Gemerkt unter `hb:aussehen` statt `wg_theme`; die `aussehen.js` aus der Konsole steht unverändert in `index.html`, damit die Seite auch allein läuft. Umschalten hier oder in jeder anderen App wirkt überall.
- **Ein gemeinsames Regal für alle Bücher (2026-12-28, Holger: „keine Sonderbehandlungen“, „ein einheitliches Konzept“):** Alle Bücher liegen in `buecher/` und gehören keiner App, auch die Geschichtsbücher, die vorher bei ChronoGlobe ein eigenes Bauprogramm hatten. Ersetzt „Inhalte anderer Apps“ vom 25.12. Lernen und Nachschlagen bleiben vorerst in einer App; eine zweite könnte dasselbe Regal lesen.
- **Verknüpfungen stehen in einer Liste, nicht im Namen (2026-12-28):** Gleiche Namen wurden bisher ungeprüft gleichgesetzt („Foramen ovale“ im Herzen und im Schädel). Jetzt entscheidet eine durchgesehene Liste, und die Prüfung meldet jeden unentschiedenen Fall. Nur selbst angelegte Themen werden weiter nach Namen verknüpft, weil sie in keiner Liste stehen können. Die Konsole bleibt davon getrennt: Er verbindet Apps, nicht Wissen.
- **Bibliothek und Lernen sind zwei Hälften einer App (2026-12-29, Holger: „für mich ist das ein hinweis, dass wir die lernapp und die bibliothek trennen könnten“):** Allein bleibt die Lern-App, wie sie ist. In der Konsole zeigt `?part=read` nur das Nachschlagen und `?part=learn` nur das Üben; dort sind es zwei Kacheln. Ein Programm, ein Lernstand, ein Regal, darum nichts doppelt zu pflegen. Beim Lernen öffnet „Text dazu“ die Erklärung im selben Fenster, auch ohne die Bibliothek.
- **Lernen setzt die Bibliothek voraus (2026-12-29, Holger: „die bibliothek ist getrennt von der lernapp, ist aber voraussetzung für die lernapp“):** In der Konsole stand mit beiden Kacheln manches doppelt da. Jetzt hat jede Sache einen Platz: Bücher wählen, lesen, suchen und eigene anlegen nur in der Bibliothek; Lernen zeigt keine Buchseite, sondern schickt `voraus {id}`, und die Konsole holt die Bibliothek nach vorn. Ein neues Buch ist in Lernen sofort da, ein gelöschtes sofort weg.
- **Die Bibliothek ist auch allein eine eigene App (2026-12-30, Holger: „wenn ich sie alleine öffnen will, dann öffnet die sich trotzdem in der Konsole. Dadurch kann ich sie auch nicht alleine installieren“):** „Allein öffnen“ führte zur ganzen Lern-App, eine Bibliothek zum Installieren gab es nicht. Jetzt liegt sie unter `bibliothek/` (eigener Name, eigenes Symbol, eigener Bereich, sonst trennt Android zwei Apps nicht), erzeugt aus derselben App; Speicher und Bücher gemeinsam. Ergänzt „zwei Hälften einer App“ vom 29.12.
- **Bewegung ist das dritte Mittel neben Bild und Ton (2026-12-31, Holger: „architektonisch sehr sauber … die Krankheitsbewegungen auch zu lernen“):** Das Wissen über die Gänge stand in HumanMed, dort kann man es nicht lernen. Jetzt steht es im Regal, HumanMed übernimmt es und liefert die Filme. Verworfen: HumanMed in der Lern-App einbetten (Apps kennen einander nicht; ohne Netz und allein ginge es nicht). Keine neue Ebene: Eine Bewegung gehört zu einem Eintrag wie ein Bild.
- **Neues im Regal meldet sich selbst (2026-12-31, Holger: „man guckt ja nicht immer nach“):** Wie bei einer neuen App-Version steht oben eine Zeile mit neuen und verbesserten Büchern (Laden · Zeigen · ✕), auf jeder Seite, auch in der Bibliothek und in der Konsole; geprüft wird beim Öffnen und bei jedem Zurückkommen. Neu ist jedes noch nicht gesehene Buch, auch aus einem anderen Fach. ✕: neue Bücher nicht wieder anbieten, Verbesserungen beim nächsten Start wieder. Die beiden Kästen auf „Heute“ sind dafür entfallen.
- **Installieren ist in jeder App gleich (2026-12-31, Holger):** Die Lern-App zeigte als einzige einen eigenen Hinweisbalken und ein eigenes Anleitungsfenster, und der Knopf stand in jeder App an anderer Stelle. Beides entfällt; Platz und Verhalten bestimmt nur `menue.js`. Preis: Beim ersten Öffnen weist nichts mehr von selbst auf das Installieren hin.

- **Keine künstliche Klangverstärkung (2027-01-01, Holger):** Obertöne verfälschen das Geräusch. Aufnahmen, die am Handylautsprecher nicht hörbar sind (gemessen oberhalb 300 Hz unter etwa -25 dB), kommen nicht hinein. Ausnahme noch offen: Lungenentzündung (`crackles.mp3`, -26 dB).
