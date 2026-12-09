# Pokémon Garden

Spiel für Kinder, eine einzige Datei (`index.html`), läuft offline im Browser, für iPad-Touch gebaut.

- **Freunde:** laufen frei durch den Garten. Antippen = Name und Geräusch, ziehen = hochheben, auf den Boden tippen = alle kommen angelaufen.
- **Verschmelzen:** Treffen sich zwei erwachsene Freunde, entsteht ein Baby mit gemischten Farben, Ohren, Schwanz, Muster und Elementen (🔥💧🍃⚡✨) und einem gemischten Namen. Alle Entdeckungen stehen im 📖 Freundebuch (dort kann man sie wieder einladen).
- **Zug:** GO/STOP-Knopf oder den Zug antippen. Steht er, tippt man einen Freund an (oder zieht ihn auf einen Wagen), dann steigt er ein. Zum Aussteigen den Mitfahrer antippen. Zwei Freunde im selben Wagen bekommen unterwegs ein Baby.
- Gespeichert wird im Browser (`localStorage`): Garten und Freundebuch.

Die Figuren sind eigene, im Code gezeichnete Fantasiewesen (keine offiziellen Bilder).

**iPad:** Seite in Safari öffnen → Teilen → „Zum Home-Bildschirm“. Danach läuft sie ohne Netz (Service Worker `sw.js`; bei Dateiänderungen `VERSION` darin erhöhen).
Lokal testen: `python3 -m http.server` im Ordner `pokemon-garden/`. Symbole neu erzeugen: `python3 make_icons.py`.
