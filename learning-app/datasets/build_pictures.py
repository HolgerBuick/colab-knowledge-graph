#!/usr/bin/env python3
"""Bildersammlung der App: datasets/pictures/<ordner>.txt -> pictures/en.json und pictures/de.json. Danach build_catalog.py und stamp_sw.py.
Zeile: id | Datei auf Wikimedia Commons | caption | Beschriftung | Urheber | Lizenz [| many orig w500]
many = beschriftet oder mehrere Strukturen im Bild: gut zum Ansehen, wird aber nie abgefragt. w500 = Original ist 501 bis 960 Punkte breit (kein svg): Fassung mit 500 Punkten. orig = hoechstens 500 Punkte breit: Original.
Wo es geht, nie das Original: dafuer sperrt Wikimedia zehn Minuten lang (Retry-After 600), fuer die ueblichen Breiten 500 und 960 nicht.
Die Adresse geht direkt zur Datei: eine Anfrage statt drei bis vier ueber Special:FilePath, Wikimedia bremst sonst.
Mehrere Zeilen je id: Reihenfolge zaehlt.
Regeln: nur freie Lizenzen; jedes Bild vorher ansehen; nie in die Datensaetze schreiben (dort stehen nur Bilder des Nutzers)."""
import hashlib, json, re, sys
from pathlib import Path
from urllib.parse import quote
HERE = Path(__file__).resolve().parent
FREE = re.compile(r'^(CC0|CC BY(-SA)? \d\.\d( JP)?|Public domain)$')
def main():
    from build_dataset import DATASETS
    out, errs, n = {'en': {}, 'de': {}}, [], 0
    for p in sorted((HERE / 'pictures').glob('*.txt')):
        if p.stem not in DATASETS: errs.append(f'{p.name}: kein Datensatz'); continue
        d = json.loads((HERE / DATASETS[p.stem][0]).read_text(encoding='utf-8')); ids = {x['id'] for x in d['nodes']}; t = d['meta']['title']
        for no, l in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
            if not l.strip() or l[0] == '#': continue
            r = [x.strip() for x in l.split('|')]
            if len(r) not in (6, 7) or not all(r[:6]) or (len(r) == 7 and not set(r[6].split()) <= {'many', 'orig', 'w500'}): errs.append(f'{p.name}:{no} falsche Zeile'); continue
            if r[0] not in ids: errs.append(f'{p.name}:{no} unbekannte id {r[0]}')
            if not FREE.match(r[5]): errs.append(f'{p.name}:{no} Lizenz nicht frei oder unbekannt: {r[5]}')
            fl = r[6].split() if len(r) == 7 else []; f = r[1].replace(' ', '_'); q = quote(f, safe=''); m = hashlib.md5(f.encode()).hexdigest(); h = f'{m[0]}/{m[:2]}/{q}'
            u = 'https://upload.wikimedia.org/wikipedia/commons/' + (h if 'orig' in fl else f'thumb/{h}/{500 if "w500" in fl else 960}px-{q}' + ('.png' if f.lower().endswith('.svg') else ''))
            for k, c in (('en', r[2]), ('de', r[3])):
                o = out[k].setdefault(t, {}).setdefault('n:' + r[0], [])
                if any(i['url'] == u for i in o): errs.append(f'{p.name}:{no} doppelt')
                o.append({'url': u, 'caption': c, 'credit': f'Wikimedia Commons, {r[4]}, {r[5]}', **({'many': 1} if 'many' in fl else {})})
            n += 1
    if errs: print('\n'.join('ERROR ' + e for e in errs)); sys.exit(1)
    for k in out: (HERE / f'pictures/{k}.json').write_text(json.dumps({'type': 'wg-pics', 'pics': out[k]}, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'ok: {n} Bilder -> pictures/en.json, pictures/de.json')
if __name__ == '__main__': main()
