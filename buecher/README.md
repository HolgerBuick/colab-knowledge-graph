# Das gemeinsame Regal: Regeln für alle Bücher

Hier liegen alle Lernbücher, ihre Verknüpfungen, Bilder, Töne, Bewegungen und Beispiele. **Das Regal gehört keiner App.** Apps lesen daraus, wie Leser in einer Bücherei: heute die Lern-App (lernen und nachschlagen, vorerst in einer App), ChronoGlobe, der Fernseher und der Baukasten. Es liegt nur deshalb neben der Lern-App, weil beide im selben Projekt gespeichert sind.

**Grundsatz (Holger, 28.12.2026):** Es werden viele Bücher und viele Apps. Darum gilt für jedes Buch dasselbe, keines bekommt eine Sonderbehandlung. „Buch“ heißt hier, was früher auch Datensatz oder Bibliothek genannt wurde.

## Regeln

1. **Gleicher Aufbau.** Ein Buch besteht aus Einträgen (was gehört wozu) und Verbindungen (was führt wohin). Wer will, ergänzt Muster (z. B. Krankheiten) und Beispiele (z. B. Fälle). Mehr Arten gibt es nicht.
2. **Jedes Buch steht für sich.** Man kann es allein lernen, und es nennt kein anderes Buch. Der Speichennerv darf deshalb im Muskelbuch und im Nervenbuch stehen, jeweils aus deren Sicht erklärt.
3. **Kennungen bleiben.** Jeder Eintrag hat eine feste Kennung (`Buch/Eintrag`). Namen und Texte darf man ändern; Kennungen und den englischen Titel (`titel`) nicht, denn daran hängen Lernstand und Notizen auf den Geräten. Muss eine Kennung doch weichen, werden die Verknüpfungen im selben Schritt angepasst.
4. **Was zwischen Büchern gilt, steht an einer Stelle,** in `verknuepfungen/`:

   | Datei | Bedeutung | Beispiel |
   |---|---|---|
   | `dasselbe.txt` | ist dasselbe | Speichennerv im Muskelbuch = Speichennerv im Nervenbuch |
   | `nicht_dasselbe.txt` | ist nicht dasselbe | Foramen ovale im Herzen ≠ Foramen ovale im Schädel |
   | `haengt_zusammen.txt` | hängt zusammen, mit Richtung und kurzer Erklärung | Grippevirus → Spanische Grippe |
   | `betrifft.txt` | was ein Muster betrifft | Bluthochdruck: kleine Arterien, linke Herzkammer |

5. **Gleiche Namen sind nur ein Vorschlag.** Claude sieht jeden durch und trägt ihn ein. Zweifelsfälle bekommt Holger.
   Ausnahme: Bücher, die jemand selbst in der App anlegt. Sie stehen in keiner Liste, dort verknüpft die App nach Namen.
6. **Alle nutzen dieselben Verknüpfungen:** Karte, Weg, Übungen („Weg ordnen“ geht auch durch mehrere Bücher), Muster und Beispiele.
7. **Kein Programm kennt ein Buch beim Namen.** Titel, Beschreibung und Platz stehen beim Buch. Ein neues Buch ist ein neuer Ordner in `quellen/`, sonst nichts. Apps suchen Bücher in `index.json`, zum Beispiel nach dem Fach.
8. **Ein Bauprogramm, eine Prüfung für alle:** `bauen.py`. Keine App baut eigene Bücher.

## Wann ist ein Buch fertig?

```
python3 buecher/bauen.py
```

Fertig ist es, wenn am Ende „Alles entschieden.“ steht. Die Prüfung findet neue Bücher von selbst und meldet:

- `FEHLER`: Der Aufbau stimmt nicht, Deutsch und Englisch passen nicht zusammen, eine Verknüpfung führt ins Leere, eine Lizenz ist nicht frei.
- `NOCH OFFEN`: Ein gleicher oder auffällig ähnlicher Name in zwei Büchern ist nicht entschieden. Verglichen werden beide Sprachen und die Zweitnamen.

Ob ein Text oder eine Verknüpfung fachlich stimmt, kann die Prüfung nicht wissen. Auch ein fehlender Zusammenhang zwischen verschieden benannten Dingen fällt ihr nicht auf. **Darum liest Claude jedes neue Buch einmal gegen die anderen** und trägt Zusammenhänge ein. Danach laufen die Tests der Lern-App (`learning-app/tests/`) und im Baukasten `python3 tests/bezuege.py`.

## Der Baukasten ist davon getrennt

Er verbindet Apps, nicht Wissen. Er merkt sich nur, welche Kennungen zusammengehören, damit die Apps einander folgen (`VERTRAG.md` im Projekt „baukasten“). Apps können dort zusammenkommen, müssen aber nicht. Eine eigene App nur zum Nachschlagen läse dasselbe Regal, ohne dass sich hier etwas ändert.

## Was wo liegt

| Ort | Inhalt |
|---|---|
| `quellen/<buch>/` | die Texte, **nur hier ändern** |
| `verknuepfungen/` | was zwischen Büchern gilt |
| `beispiele/<sammlung>/` | Beispiele über mehrere Bücher |
| `faecher.json` | die Fächer: Zeichen, Name, freiwillig eigene Wörter und ein Knopf in eine andere App |
| `sounds/` | Aufnahmen; Herkunft und Lizenz in `sources.txt` (Pflicht) |
| `moves/` | Bewegungen als kurze Filme ohne Ton (WebM); in `moves.txt` Name, Merkmale, „kommt vor bei“ und wie sie entstanden sind. `stand.json` schreibt HumanMed beim Drehen, `index.json` ist erzeugt |
| `etym_de.py`, `de_words.txt` | übersetzen die Herkunftsangaben; neue Wörter in `de_words.txt` |
| `index.json`, `*.json`, `de/`, `zugaben/` | **erzeugt**, nie von Hand ändern; das lesen die Apps |

`index.json`: `subjects` (Fächer), `datasets` (je Buch Titel, Fach, oberster Eintrag, Datei, Größe, Prüfsumme, deutsche Fassung), `links`, `pictures`, `examples` (Dateien in `zugaben/`; `titles` sagt, welche Bücher sie betreffen).

## Dateien eines Buchs

Eine Angabe je Zeile, Teile mit `|` getrennt, `#` am Anfang = Bemerkung. Pflicht sind `buch.json`, mindestens eine Baumdatei, `edges.txt` und `de.txt`.

- **`buch.json`:** `titel` (englisch, bleibt für immer), `fach`, `platz` (Reihenfolge im Fach), `en`/`de` mit `beschreibung` (`{n}` = Zahl der datierten Einträge) und deutschem `name`, freiwillig `kurz` (kurzer deutscher Name, z. B. für den Sender im Fernseher). Freiwillig `muster` (Wörter für Muster: `name`, `about`, `affects`, `parts`, `warn`, `note`), `woerter`, `oeffnen` (sonst gelten die des Fachs). `verbindungsnummern` steht nur bei älteren Büchern, damit ihre Verbindungen die alten Kennungen behalten; bei neuen weglassen.
- **`NN_thema.txt`:** der Baum. `id | Name | Herkunft des Namens | Text`, Einrückung = gehört zu, `@ id` = weiter unter diesem Eintrag.
- **`edges.txt`:** `von > nach | Name | Herkunft | Text`. Nur echte Verbindungen zwischen getrennten Dingen; „enthält“ und „Teil von“ gehören in den Baum.
- **`de.txt`:** `id | Name | Text | Zweitnamen`, Verbindungen `von > nach | Name | Text` in der Reihenfolge von `edges.txt`.
- **`synonyms.txt`:** `id | Name; Name` (englische Zweitnamen, für Suche und getippte Antworten).
- **`zeit_ort.txt`:** `id | Jahr | Breite Länge | Ort (en) | Ort (de) | kat=…; q=…; wiki_en=…; wiki_de=…; radio=…`. Vor Christus negativ, `-` = keine Angabe. Bei gleichem Jahr zählt die Reihenfolge der Zeilen. `kat` ist die Farbgruppe auf dem Globus; steht sie beim Thema, gilt sie für alles darunter. Was Jahr und Ort hat, erscheint nach dem nächsten Bau von ChronoGlobe dort von selbst.
- **`sounds.txt`:** `id | Datei in sounds/ | Beschriftung en | de`. Der erste Ton eines Eintrags ist der typische. „For comparison:“ = nie eine Antwort. Geänderte Aufnahme = neuer Dateiname, weil Geräte die alte behalten.
- **`moves.txt`:** `id | Bewegung; Bewegung` (Kennungen aus `moves/moves.txt`). Die erste ist die typische, weitere stehen zum Vergleich daneben und sind nie eine Antwort. Eine Bewegung darf zu mehreren Einträgen gehören. Ähnliche tragen in `moves/moves.txt` dieselbe Gruppe und stehen in Fragen nie gegeneinander.
- **`bilder.txt`:** `id | Datei auf Wikimedia Commons | Beschriftung en | de | Urheber | Lizenz | Angaben`. Regeln: nur freie Lizenzen; **jedes Bild vorher ansehen**, keine erkennbaren Patienten; die Reihenfolge zählt, das beste zuerst. Angaben (freiwillig): `many` = beschriftet oder mehrere Dinge, wird nicht abgefragt; `orig` = Original ist höchstens 500 Punkte breit; `w500` = Original ist 501 bis 960 Punkte breit (nicht bei SVG). Wikimedia drosselt stark: wenige Abrufe, `Retry-After` einhalten.

## Verknüpfungen

- `dasselbe.txt`: `buch/eintrag = buch/eintrag [= …]`, je Buch höchstens ein Eintrag je Zeile. Kommt ein Buch dazu, wird die vorhandene Zeile verlängert.
- `nicht_dasselbe.txt`: `buch/eintrag ≠ buch/eintrag [≠ …] | Grund`
- `haengt_zusammen.txt`: Aufbau steht oben in der Datei. Richtung = was führt wohin.
- `betrifft.txt`: `buch/eintrag > buch/eintrag; …`, das Wichtigste zuerst.

## Beispiele

Eine Sammlung ist ein Ordner in `beispiele/`: `sammlung.json` (Wörter beider Sprachen, `platz`, `eingriff` = welcher Teil des Mustertextes die Behandlung ist), `cases_*.txt` und `de.txt` (Geschichte, Fragen, Schritte in gleicher Reihenfolge), `clues.txt` (Untersuchung, Verdacht, Lösung), `why.txt` (warum die anderen Verdachte nicht passen).

In `cases_*.txt`: `# id | Titel | Schwierigkeit`, `>` Geschichte, `?` Frage, `+` richtige Antwort mit Erklärung (steht vorn), `-` falsche, `@ buch/eintrag; …` wovon die Frage handelt, `~ buch/eintrag | Schritt` (vier bis sechs). Der Aufbau der anderen steht oben in den Dateien. `%` = Bemerkung.

## Grenzen

- Texte, Herkunftsangaben und Zahlen stammen aus Fachwissen und sind **nicht gegen ein Lehrbuch geprüft**. Ausnahme: Zweifelhaftes in den Häufigen Krankheiten wurde mit Leitlinien abgeglichen (`quellen/common-diseases/QUELLEN.md`). Neue Texte dort im Muster „Entstehung. Typical: … Treatment: … Danger signs: …“ (deutsch Typisch, Behandlung, Warnzeichen).
- Manche Gliederungen sind Lehrbuchgewohnheit (z. B. Substantia nigra unter Mittelhirn, Hypophyse unter Zentralnervensystem). Faserbahnen stehen als Eintrag im Rückenmark und als Verbindung.
