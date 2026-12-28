# Regelblatt: Bücher und ihre Verknüpfungen

**Stand: Entwurf vom 28.12.2026, noch nicht umgesetzt.** Bis Holger zustimmt, gilt das bisherige Vorgehen (`CLAUDE.md`, Abschnitt 5).

**Grundsatz (Holger):** Es werden viele Bücher. Darum gilt für jedes dasselbe, keines bekommt eine Sonderbehandlung.
„Buch“ heißt hier, was in den Dateien auch Datensatz oder Bibliothek genannt wird.

## Regeln

1. **Gleicher Aufbau.** Ein Buch besteht aus Einträgen (was gehört wozu) und Verbindungen (was führt wohin). Wer will, ergänzt Muster (z. B. Krankheiten) und Beispiele (z. B. Fälle). Mehr Arten gibt es nicht.
2. **Jedes Buch steht für sich.** Man kann es allein lernen, und es nennt kein anderes Buch. Der Speichennerv darf deshalb im Muskelbuch und im Nervenbuch stehen, jeweils aus deren Sicht erklärt.
3. **Kennungen bleiben.** Jeder Eintrag hat eine feste Kennung (`Buch/Eintrag`). Namen und Texte darf man ändern, Kennungen nicht. Muss es doch sein, werden die Verknüpfungen im selben Schritt angepasst.
4. **Was zwischen Büchern gilt, steht an einer Stelle,** in einer gemeinsamen Liste neben den Büchern. Es gibt drei Arten:

   | Art | Beispiel |
   |---|---|
   | ist dasselbe | Speichennerv im Muskelbuch = Speichennerv im Nervenbuch |
   | ist nicht dasselbe | Foramen ovale im Herzen ≠ Foramen ovale im Schädel |
   | hängt zusammen, mit Richtung und kurzer Erklärung | Bluthochdruck → linke Herzkammer |

5. **Gleiche Namen sind nur ein Vorschlag.** Claude sieht jeden durch und trägt „dasselbe“ oder „nicht dasselbe“ ein. Zweifelsfälle bekommt Holger.
   Ausnahme: Bücher, die jemand selbst in der App anlegt. Sie stehen in keiner Liste, dort verknüpft die App weiter nach Namen.
6. **Alle nutzen dieselben Verknüpfungen:** Karte, Weg, Quiz, Muster und Beispiele. So kann „Weg ordnen“ auch über mehrere Bücher gehen.
7. **Das Programm kennt kein Buch.** Titel, Beschreibung und Platz im Regal stehen beim Buch, nicht im Programm. Ein neues Buch ist ein neuer Ordner, sonst nichts. Das gilt auch für Bücher, die bei einer anderen App liegen (z. B. Weltgeschichte bei ChronoGlobe).

## Wann ist ein Buch fertig?

Eine Prüfung für alle Bücher findet neue von selbst. Ein neues oder geändertes Buch ist fertig, wenn sie nichts mehr meldet:

- Der Aufbau stimmt, Deutsch und Englisch passen zusammen.
- Jede Verknüpfung führt zu einem Eintrag, den es gibt.
- Kein gleicher Name ist unentschieden.
- Kein auffällig ähnlicher Name ist unentschieden (z. B. „Dorsale Äste der Spinalnerven“ im Muskelbuch und „Hinterer Spinalnervenast“ im Nervenbuch: Das fällt erst am englischen Namen auf, darum werden beide Sprachen verglichen).

Ob ein Text oder eine Verknüpfung fachlich stimmt, kann die Prüfung nicht wissen. Auch ein fehlender Zusammenhang zwischen verschieden benannten Dingen fällt ihr nicht auf. Dafür liest Claude ein neues Buch einmal gegen die anderen.

## Der Baukasten ist davon getrennt

Er verbindet Apps, nicht Wissen. Er merkt sich nur, welche Kennungen zusammengehören, damit die Apps einander folgen (`VERTRAG.md` im Projekt „baukasten“). Die Liste aus Regel 4 gehört zu den Büchern; der Baukasten baut nicht darauf auf.

## Was heute noch davon abweicht

| Heute | Künftig |
|---|---|
| Nur das Krankheitsbuch hat feste Verweise auf andere Bücher (`links.txt`) | gemeinsame Liste |
| Die Fälle kennen zwölf fest eingetragene Bücher (`SYS` in `build_cases.py`) | alle Bücher |
| Ausnahmen bei gleichen Namen stehen im Programm (`HOMONYMS` in `build_dataset.py`) | „ist nicht dasselbe“ in der Liste |
| Titel und Beschreibung stehen im Programm (`DATASETS` in `build_dataset.py`) | beim Buch |
| Die Biochemie wird eigens einsortiert (`build_catalog.py`) | Platz steht beim Buch |
| Gleiche Namen gelten sofort als dasselbe | erst nach Durchsicht |
| „Weg ordnen“ bleibt in einem Buch | auch über Bücher hinweg |

## Reihenfolge des Umbaus

Nach jedem Schritt läuft die App weiter, Lernstand und Notizen bleiben.

1. Gemeinsame Liste anlegen, aus dem heutigen Stand gefüllt, dazu die Prüfung.
2. Alle vorhandenen Bücher einmal durchsehen.
3. Karte, Weg, Muster und Beispiele auf die Liste umstellen, die Sonderfälle entfernen.
4. „Weg ordnen“ über mehrere Bücher.
5. Dieses Blatt als feste Regel in `CLAUDE.md` eintragen.
