#!/usr/bin/env python3
"""Setzt die gemeinsamen Dateien der Konsole (Ordner ../../baukasten) neu in index.html ein: Die Lern-App läuft auch als eine
einzige Datei, darum lädt sie sie nicht nach. Nach jeder Änderung dort: einsetzen.py, build_de.py, build_library.py, stamp_sw.py."""
import re
from pathlib import Path
HERE = Path(__file__).resolve().parent
KONSOLE = HERE.parent.parent / 'baukasten'
s = (HERE / 'index.html').read_text(encoding='utf-8')
for name, anfang in (('aussehen', r'<script id="aussehen">\n'), ('stand', r'<script id="stand" data-app="lernapp">\n'), ('menue', r'<script>(?=// Das Gemeinsame im Menü)')):
    js = (KONSOLE / f'{name}.js').read_text(encoding='utf-8')
    assert '</script' not in js.lower(), name
    s, n = re.subn(f'({anfang}).*?(</script>)', lambda m: m.group(1) + js + m.group(2), s, count=1, flags=re.S)
    assert n == 1, f'{name}: Stelle fehlt'
(HERE / 'index.html').write_text(s, encoding='utf-8')
print('eingesetzt')
