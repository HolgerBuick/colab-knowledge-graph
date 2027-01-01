#!/usr/bin/env python3
"""Sucht freie Bilder auf Wikimedia Commons für Einträge ohne Bild. Zwei Schritte, dazwischen ansehen (Pflicht):

python3 buecher/suche_bilder.py suchen BUCH …      Vorschläge holen, Übersichtsblätter nach .cache/bilder/BUCH/blatt*.jpg
python3 buecher/suche_bilder.py eintragen BUCH [weg=id,id,…]   alles außer „weg“ in quellen/BUCH/bilder.txt anhängen

Genommen wird das Titelbild des englischen Wikipedia-Artikels (bei Geschichte der Artikel aus zeit_ort.txt), nur mit freier Lizenz.
Wikimedia drosselt stark: Das Werkzeug wartet, wie verlangt, und macht beim nächsten Aufruf dort weiter. Das Blatt braucht Pillow."""
import html, json, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request

ORT = pathlib.Path(__file__).resolve().parent; CACHE = ORT.parent / '.cache' / 'bilder'
FREI = re.compile(r'^(CC0|CC BY(-SA)? \d\.\d( JP)?|Public domain)$')
UA = {'User-Agent': 'bildsuche/1.0 (generic; low volume)'}

def holen(url, roh=False):
    for versuch in range(30):
        try:
            d = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
            return d if roh else json.loads(d)
        except urllib.error.HTTPError as e:
            if e.code == 404: raise
            warte = int(e.headers.get('Retry-After') or 10)
        except OSError:
            warte = 10
        time.sleep(min(warte, 900) + versuch)
    raise OSError('gibt auf: ' + url)

def api(host, **p):
    return holen(f'https://{host}/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', 'formatversion': 2, **p}))

def teile(z): return [t.strip() for t in z.split('|')]
def zeilen(p): return [z for z in p.read_text(encoding='utf-8').splitlines() if z.strip() and not z.lstrip().startswith('#')] if p.exists() else []

def eintraege(buch):
    """Einträge ohne Bild: id, Name en, Name de, gesuchter Artikel."""
    d = json.loads((ORT / f'{buch}.json').read_text(encoding='utf-8')); de = {n['id']: n['name'] for n in json.loads((ORT / 'de' / f'{buch}.json').read_text(encoding='utf-8'))['nodes']}
    schon = {teile(z)[0] for z in zeilen(ORT / 'quellen' / buch / 'bilder.txt')}
    wiki = {}
    for z in zeilen(ORT / 'quellen' / buch / 'zeit_ort.txt'):
        m = re.search(r'wiki_en=([^;|]+)', z)
        if m: wiki[teile(z)[0]] = urllib.parse.unquote(m[1].strip()).replace('_', ' ')
    geschichte = bool(wiki)
    return [{'id': n['id'], 'en': n['name'], 'de': de.get(n['id'], n['name']), 'titel': wiki.get(n['id']) or re.sub(r'\s*\(.*?\)', '', n['name'])}
            for n in d['nodes'] if n['id'] not in schon and n['id'] != d['meta'].get('root') and (not geschichte or n['id'] in wiki)]

def titelbilder(titel):
    """Artikelname -> Dateiname des Titelbilds."""
    aus = {}
    for i in range(0, len(titel), 50):
        teil = titel[i:i + 50]
        q = api('en.wikipedia.org', titles='|'.join(teil), redirects=1, prop='pageimages|pageprops', piprop='name', pilimit=50)['query']
        weiter = {x['from']: x['to'] for k in ('normalized', 'redirects') for x in q.get(k, [])}
        seiten = {p['title']: p for p in q['pages']}
        for t in teil:
            z = t
            for _ in range(3): z = weiter.get(z, z)
            p = seiten.get(z, {})
            if p.get('pageimage') and 'disambiguation' not in p.get('pageprops', {}): aus[t] = p['pageimage'].replace('_', ' ')
        time.sleep(1)
    return aus

def angaben(dateien):
    aus = {}
    for i in range(0, len(dateien), 40):
        q = api('commons.wikimedia.org', titles='|'.join('File:' + f for f in dateien[i:i + 40]), prop='imageinfo', iiprop='url|size|extmetadata', iiurlwidth=330)['query']
        for p in q['pages']:
            if 'imageinfo' not in p: continue
            ii = p['imageinfo'][0]; m = ii.get('extmetadata', {}); lizenz = m.get('LicenseShortName', {}).get('value', '')
            von = html.unescape(re.sub(r'<[^>]+>', ' ', m.get('Artist', {}).get('value', ''))).replace('|', '/')
            von = ' '.join(re.sub(r'\(talk\).*|\(Diskussion\).*', '', von).split())[:60].strip() or 'siehe Dateiseite'
            if von.lower().startswith('unknown'): von = 'Unbekannt'
            if FREI.match(lizenz) and ii['width'] >= 200:
                aus[p['title'][5:]] = {'lizenz': lizenz, 'von': von, 'breit': ii['width'], 'klein': ii['thumburl']}
        time.sleep(1)
    return aus

def blaetter(ordner, liste):
    from PIL import Image, ImageDraw
    for alt in ordner.glob('blatt*.jpg'): alt.unlink()
    da = [e for e in liste if (ordner / f"{e['id']}.img").exists()]
    for n in range(0, len(da), 30):
        blatt = Image.new('RGB', (6 * 250, 5 * 215), 'white'); mal = ImageDraw.Draw(blatt)
        for i, e in enumerate(da[n:n + 30]):
            x, y = i % 6 * 250, i // 6 * 215
            try:
                bild = Image.open(ordner / f"{e['id']}.img"); bild.thumbnail((246, 190))
                bild = bild.convert('RGBA'); grund = Image.new('RGBA', bild.size, 'white'); grund.alpha_composite(bild); blatt.paste(grund.convert('RGB'), (x + 2, y + 20))
            except OSError: pass
            mal.rectangle((x, y, x + 249, y + 214), outline='gray'); mal.text((x + 4, y + 5), e['id'][:40], fill='black')
        blatt.save(ordner / f'blatt{n // 30}.jpg', quality=80)

def suchen(buch):
    ordner = CACHE / buch; ordner.mkdir(parents=True, exist_ok=True); merk = ordner / 'vorschlaege.json'
    if merk.exists():
        liste = json.loads(merk.read_text(encoding='utf-8'))
    else:
        liste = eintraege(buch); t = titelbilder(sorted({e['titel'] for e in liste})); a = angaben(sorted(set(t.values())))
        liste = [dict(e, datei=t[e['titel']], **a[t[e['titel']]]) for e in liste if t.get(e['titel']) in a]
        merk.write_text(json.dumps(liste, ensure_ascii=False, indent=1), encoding='utf-8')
    geholt = {}
    for nr, e in enumerate(liste):
        ziel = ordner / f"{e['id']}.img"
        if 'thumbnail_unscaled' in e['klein'] and e['datei'] not in geholt: continue  # ganz kleine Originale: Wikimedia sperrt sie lange, und viel zu sehen ist ohnehin nicht
        if not ziel.exists() or not ziel.stat().st_size:
            if e['datei'] in geholt: ziel.write_bytes(geholt[e['datei']].read_bytes())
            else:
                try: ziel.write_bytes(holen(e['klein'], roh=True))
                except OSError as x: print(e['id'], x); ziel.unlink(missing_ok=True); continue
                time.sleep(2)
        geholt[e['datei']] = ziel
        if nr % 30 == 29: blaetter(ordner, liste[:nr + 1]); print(buch, nr + 1, 'von', len(liste), flush=True)
    blaetter(ordner, liste); print(buch, 'fertig:', len(liste), 'Vorschläge', flush=True)

def eintragen(buch, weg):
    ordner = CACHE / buch; liste = json.loads((ordner / 'vorschlaege.json').read_text(encoding='utf-8'))
    datei = ORT / 'quellen' / buch / 'bilder.txt'; schon = {teile(z)[0] for z in zeilen(datei)}
    neu = []
    for e in liste:
        if e['id'] in weg or e['id'] in schon or not (ordner / f"{e['id']}.img").exists(): continue
        klein = ['orig'] if e['breit'] <= 500 else ['w500'] if e['breit'] <= 960 and not e['datei'].lower().endswith('.svg') else []
        formel = buch == 'biochemistry' and e['datei'].lower().endswith('.svg')
        neu.append(' | '.join([e['id'], e['datei'], ('Structure: ' if formel else '') + e['en'], ('Aufbau: ' if formel else '') + e['de'], e['von'], e['lizenz']] + klein))
    kopf = '' if datei.exists() else '# Format: siehe buecher/README.md\n'
    with datei.open('a', encoding='utf-8') as f: f.write(kopf + ''.join(z + '\n' for z in neu))
    print(buch, len(neu), 'Bilder eingetragen. Jetzt: python3 buecher/bauen.py')

if __name__ == '__main__':
    was, rest = sys.argv[1], sys.argv[2:]
    if was == 'suchen':
        for b in rest: suchen(b)
    else:
        eintragen(rest[0], set(','.join(a[4:] for a in rest[1:] if a.startswith('weg=')).split(',')))
