# Datensätze der Lern-App

## nervous-system.json — Human Nervous System

Das Nervensystem des Menschen: 488 Strukturen und 159 Verbindungen, auf Englisch, mit Herkunft (Etymologie) und Funktion.

- **Gliederung:** Nervensystem → Zentrales (Gehirn, Rückenmark, Hirnhäute, Ventrikel, Hypophyse) und Peripheres Nervensystem (Hirnnerven, Spinalnerven und Plexus, vegetatives und enterisches System, Sinnesrezeptoren), dazu Nervengewebe (Neuron, Synapse, Glia, Faserarten).
- **Enthält / Teil von** steht nur im Feld `parent` (Baum). **Verbindungen** (`edges`) sind echte Bahnen zwischen getrennten Strukturen, zum Beispiel „Optic radiation" von LGN zu V1.
- **Keine Bilder.** Bilder kann man in der App über „Suggest images" ergänzen (Wikimedia Commons).
- Der Datensatz ist **nicht** in `index.html` eingebaut. Die App startet leer; die JSON-Datei wird über ☰ → „Import dataset" geladen (mehrere Dateien auf einmal möglich). Ist ein Titel schon in der Bibliothek, fragt die App: ersetzen (die alte Kopie bleibt als „… (backup Datum)" erhalten), beide behalten oder überspringen.

## So wird er gebaut

Quelle sind Textdateien in `nervous_system/` (eine Struktur pro Zeile, Einrückung = Unterstruktur, `edges.txt` für Verbindungen).

```
python3 learning-app/datasets/build_dataset.py            # prüft und schreibt nervous-system.json
```

Der Bauer **bricht ab**, wenn etwas nicht stimmt: doppelte Namen oder IDs, unbekannte Eltern oder Endpunkte, Verbindungen zwischen einer Struktur und ihrem eigenen Teil oder Ganzen, Verbindungen, deren Name nach „enthält / Teil von" klingt, Strukturen ohne Funktion. Sehr kurze Funktionstexte (unter 40 Zeichen) meldet er nur als Hinweis („hint“), ohne abzubrechen.

## Bekannte Grenzen

- Etymologien und Funktionen sind aus meinem Fachwissen geschrieben und **nicht gegen ein Lehrbuch geprüft**. Bitte beim Lernen auf Fehler achten; Korrekturen sind in der App über „Edit" oder in den Textquellen möglich.
- Manche Gliederungen sind Lehrbuchkonventionen (z. B. Substantia nigra unter Mittelhirn, nicht unter Basalganglien; Hypophyse unter ZNS). Überschneidende Zuordnungen stehen im Funktionstext.
- Faserbahnen stehen doppelt: als Struktur im Rückenmark-Baum (z. B. Lateral corticospinal tract) und als Verbindung zwischen Ursprung und Ziel.

## cardiovascular-system.json — Human Cardiovascular System

445 Strukturen und 246 Verbindungen, auf Englisch, mit Herkunft der Namen (Etymologie) und Funktion. Quellen in `cardiovascular/`.

- **Gliederung:** Herz (Hülle, Wand, Kammern, Klappen, Herzkranzgefäße, Reizleitungssystem), Blutgefäße (Wandschichten, Typen, Arterien, Venen, Pfortader, Gehirnvenen), Blut (Plasma, Zellen, Hämoglobin, Gastransport, Blutbildung, Gerinnung, Blutgruppen), Kreislaufwege (auch fetal), Lymphe, Herzphysiologie (Zelltypen, Aktionspotenziale, Kalziumkopplung, Herzzyklus, Herztöne), EKG, Hämodynamik, Regulation (Nerven, Hormone, lokal).
- **Verbindungen:** Blutfluss, Reizleitung, Phasen des Herzzyklus, Reflexbögen, RAAS, Gerinnung, Ursache-Wirkung-Beziehungen zwischen Größen wie Vorlast, Schlagvolumen, Herzzeitvolumen und Blutdruck.
- Gebaut mit `python3 learning-app/datasets/build_dataset.py cardiovascular`, danach `python3 learning-app/datasets/build_catalog.py`.
- **Nicht gegen ein Lehrbuch geprüft.** Zahlenwerte und Herkunftsangaben sind aus Fachwissen; bitte beim Lernen auf Fehler achten.
