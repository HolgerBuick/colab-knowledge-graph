#!/usr/bin/env python3
"""Baut und prüft das gemeinsame Regal: alle Bücher, ihre Verknüpfungen, Bilder und Beispiele.
Aufruf:  python3 buecher/bauen.py      Danach steht am Ende entweder "Alles entschieden" oder was noch offen ist.
Regeln und Aufbau der Quelldateien: README.md. Kein Buch wird hier beim Namen genannt; ein neues Buch ist ein neuer Ordner in quellen/."""
import hashlib, itertools, json, re, sys, unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote
sys.dont_write_bytecode = True
from etym_de import etym
HIER = Path(__file__).resolve().parent
RADIO = range(1900, 1991)          # Jahre, die es in der Radio-Zeitmaschine gibt
SPRACHE = {'en': 'English', 'de': 'Deutsch'}
ENTHAELT = re.compile(r'^(contains?|consists? of|part of|includes?|is part of|comprises?|has part|enth[aä]lt|besteht aus|teil von)\b', re.I)
FREI = re.compile(r'^(CC0|CC BY(-SA)? \d\.\d( JP| fr| igo)?|Public domain)$')
fehler, offen, hinweise = [], [], []

def zeilen(p):
    """(Nummer, Zeile) ohne Leerzeilen und Kommentare"""
    if not p.exists(): return []
    return [(n, z) for n, z in enumerate(p.read_text(encoding='utf-8').splitlines(), 1) if z.strip() and z.lstrip()[0] not in '#%']
def teile(z): return [x.strip() for x in z.split('|')]
def lies(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p): return hashlib.sha1(p.read_bytes()).hexdigest()[:12]
def kurz(s): return re.sub(r' *\(.*?\)', '', s)
def zahlen(s):
    """Zahlen eines Textes, in beiden Sprachen gleich geschrieben (1,500 = 1.500, 2.5 = 2,5)"""
    s = re.sub(r'(?<=\d)[.,](?=\d{3}(?!\d))', '', s); return Counter(re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d),(?=\d)', '.', s)))
def schreibe(p, x, dicht=False):
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(x, ensure_ascii=False, **({'separators': (',', ':')} if dicht else {'indent': 1})) + '\n', encoding='utf-8'); geschrieben.add(p)
geschrieben = set()

# ---------- ein Buch lesen ----------
class Buch:
    def __init__(s, ordner):
        s.id, s.q = ordner.name, ordner; s.schild = lies(ordner / 'buch.json'); s.titel = s.schild['titel']
        s.nodes, s.kanten, s.zeit = [], [], {}
        s.baum(); s.ids = {n['id']: n for n in s.nodes}; s.folge(); s.zweitnamen(); s.zeit_ort(); s.deutsch(); s.pruefe()
    def f(s, datei, nr, t): fehler.append(f'{s.id}/{datei}' + (f':{nr}' if nr else '') + ' ' + t)
    def baum(s):
        ids = set()
        for p in sorted(s.q.glob('[0-9][0-9]_*.txt')):
            basis, stapel = None, []
            for nr, z in zeilen(p):
                if z.startswith('@'): basis = z[1:].strip(); basis = None if basis == '-' else basis; stapel = []; continue
                ein = len(z) - len(z.lstrip(' ')); t = teile(z.strip())
                if ein % 2: s.f(p.name, nr, 'ungerade Einrückung'); continue
                if len(t) != 4: s.f(p.name, nr, f'4 Teile erwartet, {len(t)} gefunden: {z.strip()[:60]}'); continue
                if not re.fullmatch(r'[\w-]+', t[0]) or t[0] != t[0].lower(): s.f(p.name, nr, f'ungültige Kennung {t[0]!r}')
                if t[0] in ids: s.f(p.name, nr, f'Kennung doppelt: {t[0]}')
                if ein // 2 > len(stapel): s.f(p.name, nr, 'Einrückung springt'); continue
                if not t[1] or not t[3]: s.f(p.name, nr, f'{t[0]} ohne Name oder Text')
                del stapel[ein // 2:]; ober = stapel[-1] if stapel else basis; stapel.append(t[0]); ids.add(t[0])
                s.nodes.append({'id': t[0], 'name': t[1], 'parent': ober, 'etymology': t[2], 'function': t[3], 'images': []})
    def folge(s):
        ober = {n['id']: n['parent'] for n in s.nodes}; s.ueber = {}
        for i in ober:
            m, p = set(), ober[i]
            while p and p not in m: m.add(p); p = ober.get(p)
            s.ueber[i] = m
            if i in m: s.f('Baum', 0, f'{i} liegt in sich selbst')
            if ober[i] and ober[i] not in ober: s.f('Baum', 0, f'{i}: unbekannter Oberbegriff {ober[i]}')
        da = set(); paare = set(); alt = s.schild.get('verbindungsnummern')
        for nr, z in zeilen(s.q / 'edges.txt'):
            t = teile(z)
            if len(t) != 4 or '>' not in t[0]: s.f('edges.txt', nr, 'nicht verstanden: ' + z[:60]); continue
            a, b = [x.strip() for x in t[0].split('>')]
            if a not in ober or b not in ober: s.f('edges.txt', nr, f'unbekannt: {a if a not in ober else b}'); continue
            if a == b or a in s.ueber[b] or b in s.ueber[a]: s.f('edges.txt', nr, f'{a} > {b} verbindet etwas mit sich, seinem Ganzen oder seinem Teil; das gehört in den Baum')
            if ENTHAELT.match(t[1]): s.f('edges.txt', nr, f'"{t[1]}" bedeutet Enthalten; das gehört in den Baum')
            if (a, b, t[1]) in da or (not alt and (a, b) in paare): s.f('edges.txt', nr, 'Verbindung doppelt')
            da.add((a, b, t[1])); paare.add((a, b))
            s.kanten.append({'id': f'e{len(s.kanten)+1}' if alt else f'{a}--{b}', 'from': a, 'to': b, 'name': t[1], 'etymology': t[2], 'function': t[3], 'images': []})
    def zweitnamen(s):
        for nr, z in zeilen(s.q / 'synonyms.txt'):
            t = teile(z); n = s.ids.get(t[0])
            if len(t) != 2 or not t[1] or not n or 'synonyms' in n: s.f('synonyms.txt', nr, 'falsche Zeile, unbekannt oder doppelt: ' + z[:60]); continue
            l = [x.strip() for x in t[1].split(';') if x.strip() and x.strip().lower() != n['name'].lower()]
            if l: n['synonyms'] = l
    def zeit_ort(s):
        """zeit_ort.txt (freiwillig): id | Jahr | Breite Länge | Ort (en) | Ort (de) | kat=…; q=…; wiki_en=…; wiki_de=…; radio=…"""
        for nr, z in zeilen(s.q / 'zeit_ort.txt'):
            t = teile(z); n = s.ids.get(t[0])
            if len(t) not in (5, 6) or not n or t[0] in s.zeit: s.f('zeit_ort.txt', nr, 'falsche Zeile, unbekannt oder doppelt: ' + z[:60]); continue
            x = dict(y.strip().split('=', 1) for y in (t[5].split(';') if len(t) > 5 else []) if '=' in y); e = {}
            if t[1] != '-': e['year'] = int(t[1])
            if t[3] != '-': e['place'] = {'en': t[3], 'de': t[4]}
            if t[2] != '-':
                e['geo'] = [float(y) for y in t[2].split()]
                if len(e['geo']) != 2 or abs(e['geo'][0]) > 90 or abs(e['geo'][1]) > 180: s.f('zeit_ort.txt', nr, 'Ort ungültig')
            if 'radio' in x or e.get('year') in RADIO: e['radio'] = x.get('radio') or str(e['year'])
            for k in ('q', 'kat'):
                if k in x: e[k] = x[k]
            if 'wiki_en' in x or 'wiki_de' in x: e['wiki'] = {l: x.get('wiki_' + l) for l in SPRACHE}
            if set(x) - {'q', 'kat', 'radio', 'wiki_en', 'wiki_de'}: s.f('zeit_ort.txt', nr, 'unbekannte Angabe')
            s.zeit[t[0]] = e
        jahr = lambda n: s.zeit.get(n['id'], {}).get('year'); zeile = {i: nr for nr, i in enumerate(s.zeit)}
        s.nodes.sort(key=lambda n: (0, 0, 0) if jahr(n) is None else (1, jahr(n), zeile[n['id']]))      # Datiertes nach Jahr (bei gleichem Jahr wie in zeit_ort.txt), hinter allem anderen
    def deutsch(s):
        D, V = {}, []
        for nr, z in zeilen(s.q / 'de.txt'):
            t = teile(z)
            if len(t) not in (3, 4) or not t[1] or not t[2]: s.f('de.txt', nr, 'erwartet: id | Name | Text: ' + z[:60])
            elif '>' in t[0]: V.append((nr, t))
            elif t[0] in D: s.f('de.txt', nr, f'{t[0]} doppelt')
            else: D[t[0]] = (nr, t)
        def text(x, t, nr, kopf):
            e, fehlt = etym(x['etymology'])
            for m in fehlt: fehler.append(f'de_words.txt: "{m}" fehlt ({s.id}: {x["name"]})')
            if zahlen(x['function']) != zahlen(t[2]): s.f('de.txt', nr, f'andere Zahlen: "{x["function"]}" / "{t[2]}"')
            return {**kopf, 'name': t[1], 'etymology': e, 'function': t[2], 'images': [], 'en': x['name']}
        s.nodes_de, s.kanten_de = [], []
        for x in s.nodes:
            if x['id'] not in D: s.f('de.txt', 0, f'{x["id"]} ({x["name"]}) fehlt'); continue
            nr, t = D.pop(x['id']); n = text(x, t, nr, {'id': x['id'], 'name': '', 'parent': x['parent']}); s.nodes_de.append(n)
            l = [y.strip() for y in (t[3] if len(t) > 3 else '').split(';') if y.strip() and y.strip().lower() != t[1].lower()]
            if l: n['synonyms'] = l
        for k, v in D.items(): s.f('de.txt', v[0], f'unbekannter Eintrag {k}')
        if len(V) != len(s.kanten): s.f('de.txt', 0, f'{len(V)} Verbindungen, {len(s.kanten)} erwartet')
        for x, (nr, t) in zip(s.kanten, V):
            if [y.strip() for y in t[0].split('>')] != [x['from'], x['to']]: s.f('de.txt', nr, f'erwartet {x["from"]} > {x["to"]}, gefunden {t[0]}'); break
            if ENTHAELT.match(t[1]): s.f('de.txt', nr, f'"{t[1]}" bedeutet Enthalten; das gehört in den Baum')
            s.kanten_de.append(text(x, t, nr, {'id': x['id'], 'from': x['from'], 'to': x['to'], 'name': ''}))
        s.ids_de = {n['id']: n for n in s.nodes_de}
    def pruefe(s):
        jahr = {i: e['year'] for i, e in s.zeit.items() if 'year' in e}
        for l, nodes, kanten in (('en', s.nodes, s.kanten), ('de', s.nodes_de, s.kanten_de)):
            for art, liste in (('Name', nodes), ('Name der Verbindung', [k for k in kanten if k['from'] in jahr])):
                c = Counter(x['name'].lower() for x in liste)
                for k, v in c.items():
                    if v > 1: s.f('', 0, f'{art} doppelt ({l}): {k}')
            for x in nodes:
                if x['id'] in jahr and str(abs(jahr[x['id']])) in x['name'] + x['function']: s.f('', 0, f'{x["id"]}: das Jahr steht im Text ({l}) und verrät die Antwort')
        an = {i for k in s.kanten for i in (k['from'], k['to'])}
        for i in jahr:
            if i not in an: s.f('', 0, f'{i}: ohne Ursache und Folge')
        for k in s.kanten:
            if k['from'] in jahr and k['to'] in jahr and jahr[k['from']] > jahr[k['to']]: s.f('edges.txt', 0, f'{k["from"]} > {k["to"]}: die Ursache liegt nach der Wirkung')
        kz = [x['name'] for x in s.nodes + s.kanten if len(x['function']) < 40]
        if kz: hinweise.append(f'{s.id}: {len(kz)} Texte unter 40 Zeichen, z. B. ' + '; '.join(kz[:3]))

# ---------- Verknüpfungen ----------
class Netz:
    def __init__(s, B):
        s.B = B; s.gruppe, s.gruppen, s.ungleich, s.zusammen, s.betrifft = {}, [], set(), [], {}
        V = HIER / 'verknuepfungen'
        for nr, z in zeilen(V / 'dasselbe.txt'):
            l = [s.ziel(x, 'dasselbe.txt', nr) for x in z.split('   #')[0].split('=')]
            if None in l or len(l) < 2: s.f('dasselbe.txt', nr, 'falsche Zeile') if len(l) < 2 else None; continue
            if len({x.split('/')[0] for x in l}) < len(l): s.f('dasselbe.txt', nr, 'ein Buch steht zweimal in der Zeile')
            for x in l:
                if x in s.gruppe: s.f('dasselbe.txt', nr, f'{x} steht schon in einer anderen Zeile')
                s.gruppe[x] = len(s.gruppen)
            s.gruppen.append(sorted(l))
        for nr, z in zeilen(V / 'nicht_dasselbe.txt'):
            a, _, grund = z.partition('|'); l = [s.ziel(x, 'nicht_dasselbe.txt', nr) for x in a.split('≠')]
            if len(l) < 2 or not grund.strip(): s.f('nicht_dasselbe.txt', nr, 'erwartet: a ≠ b | Grund'); continue
            for x, y in itertools.combinations([x for x in l if x], 2):
                if s.g(x) == s.g(y): s.f('nicht_dasselbe.txt', nr, f'{x} und {y} stehen auch unter "dasselbe"')
                s.ungleich.add(frozenset((s.g(x), s.g(y))))
        for nr, z in zeilen(V / 'haengt_zusammen.txt'):
            t = teile(z); l = [s.ziel(x, 'haengt_zusammen.txt', nr) for x in t[0].split('>')]
            if len(t) != 5 or len(l) != 2 or not all(t): s.f('haengt_zusammen.txt', nr, 'erwartet: von > nach | Name | Text | Name (de) | Text (de)'); continue
            if None in l: continue
            if l[0].split('/')[0] == l[1].split('/')[0]: s.f('haengt_zusammen.txt', nr, 'gleiches Buch: Das gehört in dessen edges.txt')
            if s.g(l[0]) == s.g(l[1]): s.f('haengt_zusammen.txt', nr, 'steht auch unter "dasselbe"')
            if ENTHAELT.match(t[1]) or ENTHAELT.match(t[3]): hinweise.append(f'haengt_zusammen.txt:{nr} {t[1]}')
            if zahlen(t[2]) != zahlen(t[4]): s.f('haengt_zusammen.txt', nr, 'andere Zahlen')
            if any(x[0] == l for x in s.zusammen): s.f('haengt_zusammen.txt', nr, 'doppelt')
            s.zusammen.append((l, {'en': t[1:3], 'de': t[3:5]})); s.ungleich.add(frozenset(map(s.g, l)))
        for nr, z in zeilen(V / 'betrifft.txt'):
            a, _, r = z.partition('>'); a = s.ziel(a, 'betrifft.txt', nr); l = [s.ziel(x, 'betrifft.txt', nr) for x in r.split(';') if x.strip()]
            if not a or not l or a in s.betrifft: s.f('betrifft.txt', nr, 'falsche Zeile oder doppelt'); continue
            b = B[a.split('/')[0]]
            if 'muster' not in b.schild: s.f('betrifft.txt', nr, f'{b.id} hat kein "muster" in buch.json')
            s.betrifft[a] = [x for x in l if x]; [s.ungleich.add(frozenset((s.g(a), s.g(x)))) for x in l if x and s.g(x) != s.g(a)]
    def f(s, datei, nr, t): fehler.append(f'verknuepfungen/{datei}:{nr} {t}')
    def ziel(s, x, datei, nr):
        x = x.strip(); b, _, i = x.partition('/')
        if b in s.B and i in s.B[b].ids: return x
        s.f(datei, nr, f'gibt es nicht: {x}')
    def g(s, x): return s.gruppe.get(x, x)
    def verweis(s, x, l):
        b, _, i = x.partition('/'); b = s.B[b]; return [b.titel, i, kurz((b.ids if l == 'en' else b.ids_de)[i]['name'])]

def norm(s):
    """wie normTxt/usTxt in der Lern-App: klein, ohne Akzente, britisch = amerikanisch"""
    s = unicodedata.normalize('NFD', s.lower().replace('ß', 'ss')); s = re.sub('[\u0300-\u036f]', '', s); s = re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9 ]+', ' ', s)).strip()
    for a, b in ((r'ae|oe', 'e'), (r'our\b', 'or'), (r'([bt])re\b', r'\1er'), (r'([bt])res\b', r'\1ers'), ('grey', 'gray'), ('sulph', 'sulf'), (r'([iy])s(e|ed|es|ing|ation)\b', r'\1z\2'), (r'll(ing|ed)\b', r'l\1')): s = re.sub(a, b, s)
    return s
LEER = set('the of and a der die das des und'.split())
def stamm(w, l):
    if len(w) < 5: return w
    return re.sub(r'(ies|es|s|al|ic|ous|ar|y|e|a|i|us|um|is)$', '', w) if l == 'en' else re.sub(r'(innen|en|er|es|em|e|n|s)$', '', w)
def namen_pruefen(B, N):
    """Gleiche und auffällig ähnliche Namen in verschiedenen Büchern müssen entschieden sein: dasselbe, nicht dasselbe oder hängt zusammen."""
    paare = {}
    def melde(a, b, wie):
        if a.split('/')[0] != b.split('/')[0] and N.g(a) != N.g(b) and frozenset((N.g(a), N.g(b))) not in N.ungleich: paare.setdefault(tuple(sorted((a, b))), wie)
    for l in SPRACHE:
        gleich, bau, nah = {}, {}, {}
        for b in B.values():
            for n in (b.nodes if l == 'en' else b.nodes_de):
                k = f'{b.id}/{n["id"]}'; alle = [n['name']] + n.get('synonyms', [])
                for x in {x for x in (norm(n['name']), norm(kurz(n['name']))) if len(x) > 2} | {x for x in map(norm, n.get('synonyms', [])) if len(x) > 3}: gleich.setdefault(x, []).append(k)
                for x in alle:
                    x = norm(kurz(x)); t = frozenset(stamm(w, l) for w in x.split() if w not in LEER)
                    if sum(map(len, t)) > 3: bau.setdefault(t, []).append(k)
                    if len(x) > 7: nah.setdefault(x[:4], []).append((x, k)); nah.setdefault('$' + x[-5:], []).append((x, k))
        for wie, m in (('gleich', gleich), ('ähnlich', bau)):
            for v in m.values():
                for a, b in itertools.combinations(set(v), 2): melde(a, b, wie)
        for v in nah.values():
            for (x, a), (y, b) in itertools.combinations(v, 2):
                if a.split('/')[0] == b.split('/')[0] or abs(len(x) - len(y)) > 3: continue
                if re.findall(r'\b(?:\d+|[ivx]+|[a-z])\b', x) != re.findall(r'\b(?:\d+|[ivx]+|[a-z])\b', y): continue      # nur Nummer oder Buchstabe verschieden: Typ 1 und Typ 2
                m = SequenceMatcher(None, x, y, False)
                if m.quick_ratio() > .9 and m.ratio() > .9: melde(a, b, 'ähnlich')
    nm = lambda k: ' / '.join((B[k.split('/')[0]].ids if l == 'en' else B[k.split('/')[0]].ids_de)[k.split('/')[1]]['name'] for l in SPRACHE)
    for (a, b), wie in sorted(paare.items()): offen.append(f'{wie}: {a} ≠ {b} | „{nm(a)}“ – „{nm(b)}“')

# ---------- Zugaben: Töne, Bewegungen, Bilder, Beispiele ----------
def toene(B):
    q = {t[0]: t for t in (teile(z) for _, z in zeilen(HIER / 'sounds/sources.txt')) if len(t) in (6, 7)}
    puppe = {'en': 'Recorded on a training manikin (edited)', 'de': 'An einer Übungspuppe aufgenommen (bearbeitet)'}; sonst = {'en': 'Recording (edited)', 'de': 'Aufnahme (bearbeitet)'}
    for b in B.values():
        for nr, z in zeilen(b.q / 'sounds.txt'):      # id | Datei in sounds/ | caption | Beschriftung
            t = teile(z)
            if len(t) != 4 or t[0] not in b.ids or t[1] not in q or not (HIER / 'sounds' / t[1]).is_file(): b.f('sounds.txt', nr, 'falsche Zeile, unbekannter Eintrag, Datei oder Quelle fehlt'); continue
            s = q[t[1]]
            for l, i, m in (('en', 2, b.ids), ('de', 3, b.ids_de)):
                m[t[0]].setdefault('sounds', []).append({**({'grp': s[6]} if len(s) > 6 else {}), **({'cmp': 1} if t[2].startswith('For comparison:') else {}), 'url': 'sounds/' + t[1], 'caption': t[i], 'credit': f'{(puppe if s[4].startswith("doi.org") else sonst)[l]}: {s[2]}, {s[3]}, {s[4]}'})
def bewegungen(B):
    """moves/moves.txt: die Filme und was sie zeigen; quellen/<buch>/moves.txt: id | Bewegung[; zum Vergleich …]   (Bedeutung: README.md)"""
    M, art, ort = {}, {}, HIER / 'moves'; bei = {'en': 'Seen in: ', 'de': 'Kommt vor bei: '}; vgl = {'en': 'For comparison: ', 'de': 'Zum Vergleich: '}
    for nr, z in zeilen(ort / 'moves.txt'):
        t = teile(z.lstrip('= ')); f = lambda x: fehler.append(f'moves/moves.txt:{nr} {x}')
        if z[0] == '=': art[t[0]] = dict(zip(SPRACHE, t[1:])) if len(t) == 3 else f('falsche Zeile'); continue
        if len(t) not in (8, 9) or t[0] in M or t[7] not in art: f('falsche Zeile, Kennung doppelt oder Art unbekannt'); continue
        if not (ort / f'{t[0]}.webm').is_file(): f(f'Film fehlt: {t[0]}.webm (in humanmed: node build/filme.mjs {t[0]})'); continue
        M[t[0]] = {'v': hashlib.sha1((ort / f'{t[0]}.webm').read_bytes()).hexdigest()[:8], 'eintraege': [], **({'grp': t[8]} if len(t) > 8 else {}), **{l: {k: t[i + j] for k, i in (('name', 1), ('zeichen', 3), ('bei', 5)) if t[i + j] != '-'} | {'herkunft': art[t[7]][l]} for j, l in enumerate(SPRACHE)}}
    for b in B.values():
        for nr, z in zeilen(b.q / 'moves.txt'):
            t = teile(z); l_ = [x.strip() for x in t[1].split(';')] if len(t) == 2 else []
            if not l_ or t[0] not in b.ids or any(x not in M for x in l_): b.f('moves.txt', nr, 'falsche Zeile, unbekannter Eintrag oder unbekannte Bewegung'); continue
            M[l_[0]]['eintraege'].append(f'{b.id}/{t[0]}')
            for l, m in (('en', b.ids), ('de', b.ids_de)):
                m[t[0]]['moves'] = [{'url': f"moves/{x}.webm?v={M[x]['v']}", 'caption': vgl[l] + M[x][l]['name'] if i else M[x][l]['name'], **({'cmp': 1} if i else {'text': ' '.join(filter(None, [M[x][l].get('zeichen'), M[x][l].get('bei') and bei[l] + M[x][l]['bei'] + '.']))}),
                                     **({'grp': M[x]['grp']} if 'grp' in M[x] else {}), 'credit': M[x][l]['herkunft'] + ' ' + art['*'][l]} for i, x in enumerate(l_)]
    for p in ort.glob('*.webm'):
        if p.stem not in M: hinweise.append(f'Film ohne Zeile in moves.txt: {p.name}')
    if M: schreibe(ort / 'index.json', M)
def bilder(B):
    """bilder.txt: id | Datei auf Wikimedia Commons | caption | Beschriftung | Urheber | Lizenz [| many orig w500]   (Bedeutung: README.md)"""
    out = {l: {} for l in SPRACHE}
    for b in B.values():
        for nr, z in zeilen(b.q / 'bilder.txt'):
            t = teile(z); an = t[6].split() if len(t) == 7 else []
            if len(t) not in (6, 7) or not all(t[:6]) or not set(an) <= {'many', 'orig', 'w500'}: b.f('bilder.txt', nr, 'falsche Zeile'); continue
            if t[0] not in b.ids: b.f('bilder.txt', nr, f'unbekannter Eintrag {t[0]}')
            if not FREI.match(t[5]): b.f('bilder.txt', nr, f'Lizenz nicht frei oder unbekannt: {t[5]}')
            f = t[1].replace(' ', '_'); q = quote(f, safe=''); m = hashlib.md5(f.encode()).hexdigest(); h = f'{m[0]}/{m[:2]}/{q}'
            u = 'https://upload.wikimedia.org/wikipedia/commons/' + (h if 'orig' in an else f'thumb/{h}/{500 if "w500" in an else 960}px-{q}' + ('.png' if f.lower().endswith('.svg') else ''))
            for l, c in (('en', t[2]), ('de', t[3])):
                o = out[l].setdefault(b.titel, {}).setdefault('n:' + t[0], [])
                if any(i['url'] == u for i in o): b.f('bilder.txt', nr, 'doppelt')
                o.append({'url': u, 'caption': c, 'credit': f'Wikimedia Commons, {t[4]}, {t[5]}', **({'many': 1} if 'many' in an else {})})
    return out
def beispiele(p, B, N):
    """eine Sammlung von Beispielen (Fälle): Aufbau der Dateien in README.md. Ergebnis {'en': …, 'de': …} und die Titel der Bücher darin"""
    S = lies(p / 'sammlung.json'); wo = p.name; faelle, c = [], None
    def f(t): fehler.append(f'beispiele/{wo}/{t}')
    def ref(x, w):
        x = x.strip(); b, _, i = x.partition('/')
        if b in B and i in B[b].ids: return x
        f(f'{w} gibt es nicht: {x}')
    def lese(q, deutsch):
        out, c = [], None
        for nr, z in zeilen_fall(q):
            t, r = z[0], z[2:].strip(); w = f'{q.name}:{nr}'
            if t == '#':
                a = teile(r); c = {'id': a[0], 'title': a[1], **({} if deutsch else {'level': int(a[2])}), 'story': '', 'qs': [], 'chain': []}; out.append(c)
            elif t == '>': c['story'] = (c['story'] + ' ' + r).strip()
            elif t == '?': c['qs'].append({'q': r, 'o': [], **({} if deutsch else {'refs': []})})
            elif t in '+-':
                a, _, b = r.partition(' | '); o = c['qs'][-1]['o']
                if not b.strip() or (t == '+') != (not o): f(w + ' Erklärung fehlt oder die richtige Antwort (+) steht nicht vorn')
                o.append([a.strip(), b.strip()])
            elif t == '@' and not deutsch: c['qs'][-1]['refs'] = [x for x in (ref(x, w) for x in r.split(';') if x.strip()) if x]
            elif t == '~':
                a, _, b = r.partition(' | '); c['chain'].append(r if deutsch else [ref(a, w), b.strip()])
            else: f(w + ' nicht verstanden')
        return out
    def zeilen_fall(q): return [(n, z) for n, z in enumerate(q.read_text(encoding='utf-8').splitlines(), 1) if z.strip() and z[0] != '%']
    for q in sorted(p.glob('cases_*.txt')): faelle += lese(q, False)
    de = lese(p / 'de.txt', True); ids = [c['id'] for c in faelle]
    if len(set(ids)) < len(ids): f('Kennung doppelt')
    if [c['id'] for c in de] != ids: f('de.txt andere Fälle als in cases_*.txt'); return None
    zu = {i: {l: {'dx': ['', ''], 'ex': [], 'sus': [], 'why': []} for l in SPRACHE} for i in ids}; c = None
    def muster(x, l):
        """Behandlung aus dem Text des Musters: der Teil Nummer 'eingriff' aus muster.parts seines Buchs"""
        b, _, i = x.partition('/'); b = B[b]; t = b.schild['muster'][l]['parts']; n = S['eingriff']; s = (b.ids if l == 'en' else b.ids_de)[i]['function']
        return s.partition(f' {t[n]}: ')[2].partition(f' {t[n+1]}: ' if len(t) > n + 1 else '\0')[0]
    for nr, z in zeilen_fall(p / 'clues.txt'):
        t, a = z[0], [x.strip() for x in z[2:].split(' | ')]; w = f'clues.txt:{nr}'
        if t == '#':
            c = zu.get(a[0]); c or f(w + ' unbekannter Fall ' + a[0]); continue
        if t == '&':
            x = ref(a[0], w)
            for l in SPRACHE if x else (): c[l]['dis'] = N.verweis(x, l)[:2] + [(B[x.split('/')[0]].ids if l == 'en' else B[x.split('/')[0]].ids_de)[x.split('/')[1]]['name']]; c[l]['act'] = muster(x, l)
            continue
        ton = [a.pop()] if t == '!' and len(a) == 5 else []
        if ton and not (HIER / ton[0]).is_file(): f(w + ' Aufnahme fehlt: ' + ton[0])
        if len(a) != (4 if t == '!' else 2) or not all(a): f(w + ' falsche Zahl von Teilen'); continue
        for l, i in (('en', 0), ('de', 1)):
            if t == '=': c[l]['dx'][0] = a[i]
            elif t == ':': c[l]['dx'][1] = a[i]
            elif t == '>': c[l]['act'] = a[i]
            elif t == '!': c[l]['ex'].append(a[2*i:2*i+2] + ton)
            elif t == 'x': c[l]['sus'].append(a[i])
            else: f(w + ' nicht verstanden')
    for nr, z in zeilen_fall(p / 'why.txt'):
        a = [x.strip() for x in z[2:].split(' | ')]; w = f'why.txt:{nr}'
        if z[0] == '#': c = zu.get(a[0]); c or f(w + ' unbekannter Fall ' + a[0]); continue
        x = None if a[-1] == '-' else ref(a[-1], w)
        if len(a) != 3 or not c: f(w + ' falsche Zeile'); continue
        if re.findall(r'\d+', a[0]) != re.findall(r'\d+', a[1]): f(w + ' andere Zahlen')
        for l, i in (('en', 0), ('de', 1)): c[l]['why'].append([a[i], N.verweis(x, l) if x else None])
    out, buecher, lang, alle = {l: [] for l in SPRACHE}, set(), 0, 0
    for e, d in zip(faelle, de):
        i = e['id']; z = zu[i]
        if len(e['qs']) < 3 or not 4 <= len(e['chain']) <= 6 or len(e['story']) < 60: f(i + ': zu wenig Fragen, Schritte oder Text')
        if [len(q['o']) for q in e['qs']] != [len(q['o']) for q in d['qs']] or len(e['chain']) != len(d['chain']): f(i + ': Deutsch und Englisch haben verschieden viele Fragen, Antworten oder Schritte'); continue
        for q in e['qs'] + d['qs']:
            if len({norm(o[0]) for o in q['o']}) != 4: f(f'{i}: vier verschiedene Antworten nötig: {q["q"]}')
        for q in e['qs']:
            if not q['refs']: f(f'{i}: ohne Einträge (@): {q["q"]}')
            alle += 1; lang += len(q['o'][0][0]) == max(len(o[0]) for o in q['o'])
        for l in SPRACHE:
            x = z[l]
            if not all(x['dx']) or len(x['ex']) != 3 or len(set(x['sus']) | {x['dx'][0]}) != 4 or len(x['why']) != 3 or not x.get('act'): f(f'clues.txt/why.txt: {i} unvollständig ({l})')
        b = sorted({B[r.split('/')[0]].titel for r in [r for q in e['qs'] for r in q['refs']] + [s[0] for s in e['chain']] if r}); buecher |= set(b)
        if len(b) < 2: f(i + ': ein Fall verbindet mindestens zwei Bücher')
        for l, t in (('en', e), ('de', d)):
            out[l].append({'id': i, 'title': t['title'], 'level': e['level'], 'story': t['story'], 'qs': [{'q': y['q'], 'o': y['o'], 'refs': [N.verweis(r, l) for r in q['refs']]} for q, y in zip(e['qs'], t['qs'])],
                           'chain': [[N.verweis(s[0], l), s[1] if l == 'en' else y] for s, y in zip(e['chain'], t['chain']) if s[0]], 'systems': b, **{k: v for k, v in z[l].items()}})
    if lang > alle * .4: hinweise.append(f'{wo}: die richtige Antwort ist bei {lang} von {alle} Fragen die längste')
    return {l: {'type': 'wg-cases', 'version': 1, 'id': wo, 'words': S[l], 'cases': out[l]} for l in SPRACHE}, sorted(buecher), S.get('platz', 0)

# ---------- schreiben ----------
def buch_schreiben(b, l, F, N):
    s, fach = b.schild, F[b.schild['fach']]; n = sum('year' in e for e in b.zeit.values())
    meta = {'title': b.titel, **({'label': s['de']['name']} if l == 'de' else {}), 'language': SPRACHE[l], 'description': s[l]['beschreibung'].replace('{n}', str(n))}
    if 'muster' in s: meta['pattern'] = s['muster'][l]
    w = s.get('woerter', fach.get('woerter')); o = s.get('oeffnen', fach.get('oeffnen'))
    if w: meta['words'] = w[l]
    if o: meta['open'] = {'name': o[l], 'url': o['url'].replace('{lang}', l)}
    nodes = []
    for x in (b.nodes if l == 'en' else b.nodes_de):
        x = dict(x); z = b.zeit.get(x['id'], {}); r = N.betrifft.get(f'{b.id}/{x["id"]}')
        for k in ('year', 'place', 'geo', 'radio', 'q', 'wiki', 'kat'):
            if k in z and (v := z[k][l] if k in ('place', 'wiki') else z[k]): x[k] = v
        if r: x['refs'] = [N.verweis(y, l) for y in r]
        nodes.append(x)
    p = HIER / ('de' if l == 'de' else '.') / (b.id + '.json'); schreibe(p, {'meta': meta, 'nodes': nodes, 'edges': b.kanten if l == 'en' else b.kanten_de})
    return {'file': str(p.relative_to(HIER)), **({'label': meta['label'], 'short': s['de'].get('kurz', meta['label'])} if l == 'de' else {}), 'language': meta['language'], 'description': meta['description'], 'bytes': p.stat().st_size, 'sha1': sha(p), **({'pattern': meta['pattern']} if 'pattern' in meta else {})}
def abbruch():
    if fehler: print('\n'.join('FEHLER ' + e for e in fehler)); sys.exit(1)
def main():
    F = lies(HIER / 'faecher.json'); B = {}
    for p in sorted((HIER / 'quellen').iterdir()):
        if (p / 'buch.json').exists(): B[p.name] = Buch(p)
        elif p.is_dir(): fehler.append(f'{p.name}: buch.json fehlt')
    for b in B.values():
        if b.schild.get('fach') not in F: fehler.append(f'{b.id}: unbekanntes Fach')
    c = Counter(b.titel for b in B.values()); fehler.extend(f'Titel doppelt: {t}' for t, k in c.items() if k > 1); abbruch()
    N = Netz(B); toene(B); bewegungen(B); abbruch(); pics = bilder(B); samml = [x for x in (beispiele(p, B, N) for p in sorted((HIER / 'beispiele').iterdir()) if (p / 'sammlung.json').exists()) if x]; abbruch()
    namen_pruefen(B, N)
    reihe = sorted(B.values(), key=lambda b: (list(F).index(b.schild['fach']), b.schild.get('platz', 999), b.id)); index = []
    for b in reihe:
        oben = [n['id'] for n in b.nodes if not n['parent']]      # root: der oberste Eintrag, wenn es genau einen gibt
        e = buch_schreiben(b, 'en', F, N); index.append({'title': b.titel, 'subject': b.schild['fach'], **({'root': oben[0]} if len(oben) == 1 else {}), **e, 'structures': len(b.nodes), 'connections': len(b.kanten), 'de': buch_schreiben(b, 'de', F, N)})
    nr = {b.id: i for i, b in enumerate(reihe)}; ort = lambda x: [nr[x.split('/')[0]], x.split('/')[1]]
    def zugabe(name, je):
        x = None
        for l in SPRACHE:
            p = HIER / 'zugaben' / f'{name}-{l}.json'; d, info = je(l); schreibe(p, d, True); e = {'file': f'zugaben/{p.name}', **info, 'sha1': sha(p)}
            if l == 'en': x = e
            else: x['de'] = e
        return x
    faecher = {k: {'icon': v['icon'], 'name': v['name'], 'de': v['de']} for k, v in F.items()}
    out = {'version': 2, 'about': next(iter(faecher.values())), 'subjects': faecher, 'datasets': index}
    alle = [b.titel for b in reihe]
    out['links'] = zugabe('verbindungen', lambda l: ({'type': 'wg-links', 'titles': alle, 'same': [[ort(x) for x in g] for g in N.gruppen], 'links': [{'from': ort(a), 'to': ort(b), 'name': t[l][0], 'function': t[l][1]} for (a, b), t in N.zusammen]}, {'titles': alle, 'count': len(N.gruppen) + len(N.zusammen)}))
    out['pictures'] = zugabe('bilder', lambda l: ({'type': 'wg-pics', 'pics': pics[l]}, {'titles': [t for t in alle if t in pics[l]], 'count': sum(len(v) for o in pics[l].values() for v in o.values())}))
    out['examples'] = [{'id': d['en']['id'], 'titles': t, **zugabe('beispiele-' + d['en']['id'], lambda l: (d[l], {'count': len(d[l]['cases']), 'words': d[l]['words']}))} for d, t, _ in sorted(samml, key=lambda x: x[2])]
    schreibe(HIER / 'index.json', out)
    for p in [*HIER.glob('*.json'), *(HIER / 'de').glob('*.json'), *(HIER / 'zugaben').glob('*.json')]:
        if p not in geschrieben and p.name != 'faecher.json': hinweise.append(f'gehört zu keinem Buch mehr: {p.relative_to(HIER)}')
    print(f'{len(B)} Bücher, {sum(len(b.nodes) for b in reihe)} Einträge, {sum(len(b.kanten) for b in reihe)} Verbindungen in den Büchern')
    print(f'Zwischen den Büchern: {len(N.gruppen)} mal dasselbe, {len(N.zusammen)} mal hängt zusammen, {len(N.betrifft)} mal betrifft')
    print(f'{out["pictures"]["count"]} Bilder, {sum(e["count"] for e in out["examples"])} Beispiele')
    for h in hinweise: print('Hinweis:', h)
    if offen:
        print(f'\nNOCH OFFEN: {len(offen)} Namen sind nicht entschieden. Jede Zeile in verknuepfungen/dasselbe.txt oder nicht_dasselbe.txt eintragen:'); print('\n'.join(offen)); sys.exit(1)
    print('Alles entschieden.')
if __name__ == '__main__': main()
