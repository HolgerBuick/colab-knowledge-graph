# Downloads, die noch ausstehen

Für Dateien, die wegen einer Sperre noch nicht geladen werden konnten. Nach dem Einbauen die Zeile nach „Erledigt“ verschieben.

## Offen

| Datei (commons.wikimedia.org/wiki/File:…) | Wofür | Stand | Gesperrt seit | Wieder versuchen |
|---|---|---|---|---|
| `Child_coughing_and_whooping.wav` (CC BY-SA 4.0) | Keuchhusten, Kind | von Holger angehört und ausgewählt | 2027-01-01, 16:21 UTC | an einem anderen Tag; 16:35 UTC noch gesperrt, obwohl Wikimedia nur 10 Minuten nannte |
| `Whooping_cough_adult.wav` (CC BY-SA 4.0) | Keuchhusten, Erwachsener | von Holger angehört und ausgewählt | 2027-01-01, 16:21 UTC | wie oben |

Zum Anhören vorgeschlagen, noch nicht ausgewählt: `IPF_Lung_Sound.ogg` (Lungenfibrose), `Hiccupsound.ogg` (Schluckauf).

Noch nicht gefunden: Darmgeräusche. Wegen der Bremse fielen auf Commons viele Suchen aus (Herzgeräusche, Niesen, Aufstoßen, Schlucken, Herzschlag des Ungeborenen, Doppler, Stottern, Stridor), also dort später noch einmal suchen.

## So einbauen

1. Einzeln laden, mit Pausen; bei „429“ die genannte Wartezeit (`retry-after`) einhalten, nicht drängeln. Adresse: `https://commons.wikimedia.org/wiki/Special:FilePath/<Datei>`.
2. Als MP3 (eine Spur, 44,1 kHz, 64 kbit/s, 30–300 kB) nach `buecher/sounds/`; nur Lautstärke angleichen, **nicht** den Klang verändern.
3. Handytest: oberhalb 300 Hz sollte es etwa -17 dB laut sein, unter -25 dB nicht nehmen.
4. Urheber und Lizenz von der Commons-Seite in `buecher/sounds/sources.txt`, Zuordnung in `buecher/quellen/common-diseases/sounds.txt` (Eintrag `whooping_cough`).
5. `python3 buecher/bauen.py`, `python3 learning-app/stamp_sw.py`, `python3 learning-app/tests/test_sounds.py`.

## Erledigt

(noch nichts)
