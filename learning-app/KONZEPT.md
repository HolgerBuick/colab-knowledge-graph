# Lern-App — Konzept und Stand (2026-12-08)

**Ziel:** Eine einzige HTML-Datei zum Lernen von Anatomie und Physiologie (Beispiel: Gehirn). Englische Oberfläche und Inhalte, gut auf dem Handy nutzbar, läuft ohne Internet und ohne Server.

**Abgrenzung:** Die Wissensdatenbank (Knowledge Graph 2.0 mit Quellen, Belegen und Bewertungen) ist eine **andere Anwendung**. Sie bleibt unverändert im Repository und wartet. Die Lern-App braucht davon nichts.

## Dateien

| Datei | Zweck |
|---|---|
| `index.html` | Arbeitsversion der Lern-App |
| `PhysioApp4_original.html` | unveränderter Ausgangsstand, nur zum Vergleich |

## Was die App schon konnte (aus PhysioApp 4)

Baum mit Auf- und Zuklappen, Pfadleiste, Detailseiten (Teil von, Besteht aus, Herkunft, Funktion, Verbindungen), Suche, Multiple-Choice-Quiz aus dem Graphen (Umfang: ganzer Graph, Zweig oder einzelner Knoten), Bildvorschläge von Wikimedia Commons, Bibliothek im Browser, JSON laden und exportieren, direktes Speichern in eine verknüpfte Datei (nur Chrome/Edge am Computer), Zurück-Knopf, Dunkelmodus.

## Neu seit 2026-12-08

- **Karteikarten** (🃏): eine Karte pro Struktur und pro Verbindung. Vorderseite: Name. Rückseite: Funktion, Herkunft, Bestandteile, Verbindungen. Umfang wie beim Quiz wählbar.
- **Wiederholung nach Boxen** (Leitner): „Didn't know" setzt eine Karte in Box 1 und fragt sie in derselben Sitzung nochmal. „Knew it" schiebt sie eine Box weiter. Wiederholt wird nach 0, 1, 3, 7 und 21 Tagen (Box 1 bis 5). Eine Sitzung hat höchstens 20 Karten, fällige Wiederholungen vor neuen.
- **Gespeicherter Fortschritt** (📈 im Menü): pro Graph im Browser gespeichert. Anzeige der Karten je Box und der Quiz-Trefferquote. Zurücksetzen möglich. Seit Phase 1 exportier- und importierbar.

- **Offline-Bilder** (🖼 im Menü): Wikimedia-Bilder werden nach dem ersten Öffnen auf dem Gerät gespeichert. Mit simulierten Antworten getestet, echter Abruf noch offen.
- **Eigene Rückfragen** statt Browser-Dialoge und **Copy JSON** im Menü.

Getestet im Browser (Chromium, Handygröße): Karten durchspielen, Fortschritt nach Neuladen, Quiz-Ergebnis speichern, Umfangsauswahl, Zurücksetzen.

## Chat-Vorschau (Artefakt)

Die App ist auch als Seite in Claude veröffentlicht, damit man sie während der Testphase ohne GitHub-Download öffnen kann. Dafür gelten Einschränkungen der Vorschau: Rückfragen laufen über einen eigenen Dialog (nicht über `confirm`), Export läuft über die Download-Funktion von Claude oder „Copy JSON", Bilder von Wikimedia und die Bildvorschläge laden dort nicht (Fremdzugriffe sind gesperrt), und das Speichern in eine verknüpfte Datei ist dort nicht verfügbar. Der Fortschritt liegt im Browser-Speicher der Vorschau und kann fehlen. Jede Änderung muss neu veröffentlicht werden.

## Bekannte Grenzen

- Der Fortschritt liegt im Browser dieses Geräts (IndexedDB). Er steht nicht in der Graph-Datei, wandert aber über „Export progress“ / „Import“ auf ein anderes Gerät.
- Karten werden aus dem Graphen erzeugt. Eine Struktur ohne Funktion, Herkunft, Bestandteile und Verbindungen bekommt keine Karte.
- Die Bildvorschläge brauchen Internet.

## Review

Siehe `REVIEW.md` (Befunde, Redesign-Vorschlag, Reihenfolge).

## Nächste Schritte (Vorschlag)

1. Echte Datensätze erstellen und prüfen (statt Beispielgraph): zuerst das Nervensystem, aufgeteilt in mehrere Dateien.
2. Phase 2: einheitliche Lernsitzung, Startseite „Heute“, untere Navigation.
3. Kleine Schemaentscheidungen: optionales `type`, `synonyms` für die Suche.
4. Phase 3: mehrere Dateien eines großen Themas gemeinsam laden (offene Verweise werden dann aufgelöst).
