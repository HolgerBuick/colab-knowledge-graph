#!/usr/bin/env python3
"""Schreibt datasets/index.json: den Katalog aller Datensaetze (*.json in diesem Ordner ausser index.json).
Aufruf: python3 learning-app/datasets/build_catalog.py   (nach jedem Neubau eines Datensatzes)"""
import json, sys, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parent
# Kataloge anderer Apps im selben Format (Ordner mit index.json). Ihre Datensaetze stehen im Katalog unter den eigenen.
SOURCES = ['https://holgerbuick.github.io/chronoglobe/lernen/']
# Thema dieses Katalogs. Die App selbst kennt kein Fach und nimmt Namen und Zeichen von hier
ABOUT = {'icon': '🫀', 'name': 'Body and medicine', 'de': 'Körper und Medizin'}
def main():
    entries, errs = [], []
    # Biochemie steht bei der Zellbiologie und nicht vorn: das erste Thema öffnet sich bei neuen Nutzern
    for p in sorted(HERE.glob('*.json'), key=lambda p: 'cell-biology_' if p.name == 'biochemistry.json' else p.name):
        if p.name == 'index.json': continue
        try:
            d = json.loads(p.read_text(encoding='utf-8'))
            m = d['meta']; title = m['title'].strip()
            if not title or not isinstance(d['nodes'], list) or not isinstance(d['edges'], list): raise ValueError('meta/nodes/edges fehlen')
        except Exception as e:
            errs.append(f'{p.name}: {e}'); continue
        e = {'title': title, 'file': p.name, 'language': m.get('language', ''), 'description': m.get('description', ''),
                        'structures': len(d['nodes']), 'connections': len(d['edges']), 'bytes': p.stat().st_size,
                        'sha1': hashlib.sha1(p.read_bytes()).hexdigest()[:12]}
        if 'pattern' in m: e['pattern'] = m['pattern']
        entries.append(e); g = HERE / 'de' / p.name   # deutsche Fassung: gleicher Titel (Schluessel), gleiche ids, eigener Anzeigename
        if g.exists():
            x = json.loads(g.read_text(encoding='utf-8')); m = x['meta']
            if m['title'] != title or [n['id'] for n in x['nodes']] != [n['id'] for n in d['nodes']] or len(x['edges']) != len(d['edges']): errs.append(f'de/{p.name}: passt nicht zur englischen Fassung, build_dataset.py laufen lassen')
            e['de'] = {'file': 'de/' + p.name, 'label': m['label'], 'language': m['language'], 'description': m['description'], 'bytes': g.stat().st_size, 'sha1': hashlib.sha1(g.read_bytes()).hexdigest()[:12], **({'pattern': m['pattern']} if 'pattern' in m else {})}
    titles = [e['title'] for e in entries]
    errs += [f'doppelter Titel: {t}' for t in set(titles) if titles.count(t) > 1]
    if errs:
        print('\n'.join('ERROR ' + e for e in errs)); sys.exit(1)
    out = {'version': 1, 'about': ABOUT, 'datasets': entries, 'sources': [{'url': u} for u in SOURCES]}
    cp = HERE / 'cases/cases.json'   # Fallbeispiele (build_cases.py); aeltere App-Fassungen ueberlesen den Eintrag
    if cp.exists(): out['cases'] = {'file': 'cases/cases.json', 'count': len(json.loads(cp.read_text(encoding='utf-8'))['cases']), 'sha1': hashlib.sha1(cp.read_bytes()).hexdigest()[:12]}
    cp = HERE / 'de/cases.json'
    if cp.exists() and 'cases' in out: out['cases']['de'] = {'file': 'de/cases.json', 'count': len(json.loads(cp.read_text(encoding='utf-8'))['cases']), 'sha1': hashlib.sha1(cp.read_bytes()).hexdigest()[:12]}
    for c, f in ((out.get('cases'), 'cases/cases.json'), (out.get('cases', {}).get('de'), 'de/cases.json')):   # Titel und Zeichen der Kachel, bevor die Faelle geladen sind
        if c: c['words'] = json.loads((HERE / f).read_text(encoding='utf-8'))['words']
    for lang, f in (('en', 'pictures/en.json'), ('de', 'pictures/de.json')):   # Bildersammlung der App (build_pictures.py)
        p = HERE / f
        if p.exists():
            x = {'file': f, 'count': sum(len(l) for o in json.loads(p.read_text(encoding='utf-8'))['pics'].values() for l in o.values()), 'sha1': hashlib.sha1(p.read_bytes()).hexdigest()[:12]}
            if lang == 'en': out['pictures'] = x
            elif 'pictures' in out: out['pictures']['de'] = x
    (HERE / 'index.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(f'ok: {len(entries)} Datensatz/Datensaetze -> index.json')
if __name__ == '__main__': main()
