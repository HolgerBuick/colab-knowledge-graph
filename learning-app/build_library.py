#!/usr/bin/env python3
"""Baut ../bibliothek/: die Bibliothek als eigene App zum Installieren (nur lesen, ohne Lernen).
Es ist dieselbe App wie hier (index.html, de.html) mit eigener Adresse, eigenem Namen und Symbol; Speicher und Buecher sind gemeinsam.
Ein eigener Ordner neben learning-app/, weil Android zwei Apps nur so getrennt installiert. Nie von Hand aendern; stamp_sw.py ruft das mit auf.
Die Symbole in bibliothek/icons/ sind nicht erzeugt."""
import hashlib, json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'bibliothek'
ICONS = ['icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png']
NAMES = {'manifest.webmanifest': ('Library', 'Look up and read, offline.'), 'manifest-de.webmanifest': ('Bibliothek', 'Nachschlagen und lesen, auch ohne Internet.')}

def page(name, title, long_name):
    t = (HERE / name).read_text(encoding='utf-8')
    for old, new in [('<meta charset="utf-8">', '<meta charset="utf-8">\n<script>window.hbBibliothek=1</script>'),
                     ('<title>' + long_name + '</title>', '<title>' + title + '</title>'),
                     (long_name, title), ("k.startsWith('wg-shell-')", "k.startsWith('bib-shell-')"), ("'instHint'", "'instHintBib'")]:
        if old not in t: sys.exit(f'build_library: "{old}" fehlt in {name}')
        t = t.replace(old, new)
    return t

def build():
    files = {'index.html': page('index.html', 'Library', 'Knowledge &amp; Study App'), 'de.html': page('de.html', 'Bibliothek', 'Lern-App')}
    for f, (name, text) in NAMES.items():
        m = json.loads((HERE / f).read_text(encoding='utf-8'))
        m.update(name=name, short_name=name, description=text)
        files[f] = json.dumps(m, ensure_ascii=False, indent=2) + '\n'
    h = hashlib.sha1()
    for t in files.values(): h.update(t.encode())
    for f in ICONS: h.update((OUT / f).read_bytes())
    sw = (HERE / 'sw.js').read_text(encoding='utf-8').replace("'wg-shell-", "'bib-shell-")
    files['sw.js'] = re.sub(r"const VERSION='[^']*'", "const VERSION='stamp:" + h.hexdigest()[:10] + "'", sw)
    return files

def main(check=False):
    stale = [f for f, t in build().items() if not (OUT / f).is_file() or (OUT / f).read_text(encoding='utf-8') != t]
    if check:
        if stale: print('STALE: bibliothek/', ', '.join(stale))
        return not stale
    for f, t in build().items(): (OUT / f).write_text(t, encoding='utf-8')
    print('bibliothek/ gebaut'); return True

if __name__ == '__main__': sys.exit(0 if main('--check' in sys.argv) else 1)
