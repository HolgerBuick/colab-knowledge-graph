#!/usr/bin/env python3
"""Traegt in sw.js einen Stempel (Hash der App-Dateien) ein. Aendert sich index.html, Manifest oder ein Symbol,
muss das einmal laufen, damit Geraete die "Neue Version" melden. Aufruf: python3 learning-app/stamp_sw.py [--check]"""
import hashlib, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
FILES = ['index.html', 'de.html', 'manifest.webmanifest', 'manifest-de.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/icon-maskable-512.png']
def stamp():
    h = hashlib.sha1()
    for f in FILES: h.update((HERE / f).read_bytes())
    return 'stamp:' + h.hexdigest()[:10]
def main():
    sw = HERE / 'sw.js'; t = sw.read_text(encoding='utf-8'); new = stamp()
    cur = re.search(r"const VERSION='([^']*)'", t).group(1)
    if '--check' in sys.argv:
        import build_library; lib = build_library.main(True)
        print('ok' if cur == new and lib else f'STALE: sw.js hat {cur}, richtig waere {new} (python3 learning-app/stamp_sw.py)'); sys.exit(0 if cur == new and lib else 1)
    sw.write_text(re.sub(r"const VERSION='[^']*'", f"const VERSION='{new}'", t), encoding='utf-8'); print('stamped', new)
    import build_library; build_library.main()
if __name__ == '__main__': main()
