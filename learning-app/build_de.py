#!/usr/bin/env python3
"""Baut de.html, die deutsche Fassung der App, aus index.html und i18n/de.txt.
Aufruf: python3 learning-app/build_de.py [--list]   (ruft stamp_sw.py nicht auf; danach stamp_sw.py laufen lassen)

i18n/de.txt:
  == ganze Codestelle ==> deutsche Codestelle        wird zuerst und wörtlich ersetzt (Mehrzahl, Satzbau); muss vorkommen
  englischer Textbaustein => deutscher Textbaustein  gilt überall, wo dieser Baustein in einem Text der App steht
  ! Baustein                                         bleibt, wie er ist (Codewort, Name); mit … am Ende: alles, was so anfängt
Fehlt ein Baustein, bricht der Bau ab und nennt ihn (--list: nur alle fehlenden ausgeben). So kann kein englischer Rest durchrutschen."""
import re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ATTR = re.compile(r'((?:aria-label|title|placeholder|platz|alt|content)=")([^"<>]*)(")?')

def tokens(js):
    """Liefert (start, ende) aller Textstücke in Zeichenketten und Vorlagen, dazu ob es eine Vorlage ist."""
    out = []; i = 0; n = len(js); prev = ''
    def tpl(i):                      # i steht hinter dem `
        s = i; me = i
        while True:
            c = js[i]
            if c == '\\': i += 2; continue
            if c == '`': out.append((s, i, me)); return i + 1
            if c == '$' and js[i+1] == '{':
                out.append((s, i, me)); i = code(i + 2, True); s = i; continue
            i += 1
    def code(i, inner):
        nonlocal prev
        depth = 0
        while i < n:
            c = js[i]
            if c in ' \t\r\n': i += 1; continue
            if js.startswith('/*', i): i = js.index('*/', i) + 2; continue
            if js.startswith('//', i): i = js.find('\n', i); i = n if i < 0 else i; continue
            if c in '\'"':
                s = i + 1; i = s
                while js[i] != c: i += 2 if js[i] == '\\' else 1
                out.append((s, i, 0)); i += 1; prev = '"'; continue
            if c == '`': i = tpl(i + 1); prev = '"'; continue
            if c == '/':
                w = re.search(r'(\w+|[^\w\s])\s*$', js[max(0, i-30):i]); w = w.group(1) if w else ''
                if not (prev == '"' or re.fullmatch(r'\w+', w) and w not in ('return', 'typeof', 'case', 'in', 'of') or w in (')', ']', '}')):
                    i += 1; cl = False
                    while cl or js[i] != '/':
                        if js[i] == '\\': i += 1
                        elif js[i] == '[': cl = True
                        elif js[i] == ']': cl = False
                        i += 1
                    i += 1
                    while js[i].isalpha(): i += 1
                    prev = '"'; continue
            if inner:
                if c == '{': depth += 1
                elif c == '}':
                    if not depth: return i + 1
                    depth -= 1
            prev = c; i += 1
        return i
    code(0, False); return out

LET = re.compile(r'[A-Za-z]{2}')
def pieces(s, st=None):
    """zerlegt einen Text in sichtbare Bausteine: Text zwischen den Tags und beschriftende Attribute -> (start, ende).
    st = {'tag': mitten in einem Tag, 'attr': mitten im Wert eines beschriftenden Attributs}; wird für das nächste Stück der Vorlage fortgeschrieben"""
    st = st if st is not None else {'tag': bool(re.match(r'(?:[^<>"]*"[^<>]*|/?)>', s)), 'attr': False}
    res = []; spans = []; pos = 0
    if st['tag']:
        if st['attr']:
            q = s.find('"'); q = len(s) if q < 0 else q; res.append((0, q))
        e = s.find('>'); e = len(s) if e < 0 else e + 1
        spans.append((0, e)); pos = e
    while pos < len(s):
        k = re.search(r'<[a-zA-Z/!]', s[pos:])
        if not k: res.append((pos, len(s))); break
        a = pos + k.start(); res.append((pos, a)); e = s.find('>', a); e = len(s) if e < 0 else e + 1
        spans.append((a, e)); pos = e
    was = st['attr'] and st['tag'] and '"' not in s
    if spans and spans[-1][1] == len(s) and not s.endswith('>'): st['tag'] = True
    else: st['tag'] = st['tag'] and not s
    st['attr'] = was
    for a, e in spans:
        for m in ATTR.finditer(s[a:e]):
            res.append((a + m.start(2), a + m.end(2)))
            if not m.group(3) and a + m.end(2) == len(s): st['attr'] = True
    out = []
    for a, e in res:
        t = s[a:e]; l = len(t) - len(t.lstrip()); r = len(t.rstrip())
        if l < r and LET.search(t): out.append((a + l, a + r))
    return out

def load():
    raw, seg, keep = [], {}, set(); errs = []
    for ln, l in enumerate((HERE / 'i18n/de.txt').read_text(encoding='utf-8').splitlines(), 1):
        if not l.strip() or l.startswith('#'): continue
        if l.startswith('== '):
            a, s, b = l[3:].partition(' ==> ')
            if not s: errs.append(f'Zeile {ln}: ==> fehlt')
            raw.append((ln, a, b))
        elif l.startswith('! '): keep.add(l[2:].strip())
        else:
            a, s, b = l.partition(' => ')
            if not s: errs.append(f'Zeile {ln}: => fehlt'); continue
            if a.strip() in seg and seg[a.strip()] != b.strip(): errs.append(f'Zeile {ln}: doppelt {a}')
            seg[a.strip()] = b.strip()
    return raw, seg, keep, errs

CODE = re.compile(r'^(?:[#.\[]|data-|[a-z][\w-]*(?:[ ,:.][#.\[]?[a-z][\w-]*)*$|[\w-]+=|https?:|&\w+;$|[a-z]+[A-Z]\w*$|[A-Z]?[\w./-]*[_/\\][\w./\\-]*$)')
def build(listonly=False):
    src = (HERE / 'index.html').read_text(encoding='utf-8'); raw, seg, keep, errs = load(); used = set(); miss = {}
    # menue.js (aus der Konsole) bringt seine zwei Sprachen selbst mit und bleibt Zeichen für Zeichen gleich
    block = re.search(r'// Das Gemeinsame im Menü.*?(?=\n</script>)', src, re.S).group(0)
    src = src.replace(block, '/*MENUE*/')
    stand = re.search(r'(?<=<script id="stand" data-app="lernapp">\n).*?(?=</script>)', src, re.S).group(0)   # ebenso stand.js
    src = src.replace(stand, '/*STAND*/')
    for ln, a, b in raw:
        if a not in src: errs.append(f'Zeile {ln}: Codestelle kommt nicht vor: {a[:80]}')
        src = src.replace(a, b)
    done = {b for _, _, b in raw}
    m = re.search(r'<script>\n(.*)</script>', src, re.S); js = m.group(1); html = src[:m.start(1)]; tail = src[m.end(1):]
    def tr(t, where):
        if t in seg: used.add(t); return seg[t]
        if t in keep or t.startswith(pre): used.add(t); return t
        if re.search('[äöüßÄÖÜ„]', t) or t in dvals or any(t in b for b in done): return t
        miss.setdefault(t, where); return t
    dvals = set(seg.values()); pre = tuple(k[:-1] for k in keep if k.endswith('…')) or ('\0',)
    def conv(s, where, code, st=None):
        ps = sorted(pieces(s, st)); o = []; p = 0
        for a, e in ps:
            t = s[a:e]
            if code and a == 0 and e == len(s) and CODE.match(t) and ('"' in t or ' ' not in t): continue
            o.append(s[p:a]); d = tr(t, where)
            o.append(d.replace("'", "\\'") if code == "'" and d != t and "\\'" not in d else d); p = e
        return ''.join(o) + s[p:]
    o = []; p = 0; state = {}
    for a, e, t in sorted(tokens(js)):
        st = state.setdefault(t, {'tag': False, 'attr': False}) if t else None
        if t == a: st['tag'] = bool(re.match(r'(?:[^<>"]*"[^<>]*|/?)>', js[a:e]))
        o.append(js[p:a]); o.append(conv(js[a:e], js.count('\n', 0, a) + html.count('\n') + 1, '`' if t else js[a-1], st)); p = e
    js = ''.join(o) + js[p:]
    st = html.rfind('</style>'); head, body = html[:st], html[st:]
    ti = re.search(r'<title>.*?</title>', head)
    head = head[:ti.start()] + conv(ti.group(0), 1, '') + head[ti.end():] if ti else head
    out = head + conv(body, 0, '') + js + tail
    out = out.replace('<html lang="en"', '<html lang="de"').replace('/*MENUE*/', block).replace('/*STAND*/', stand)
    for t in sorted(set(seg) - used): errs.append(f'unbenutzter Baustein: {t[:80]}')
    if listonly:
        for t, w in sorted(miss.items(), key=lambda x: x[1]): print(f'{w}\t{t}')
        return
    errs += [f'nicht übersetzt (Zeile {w}): {t[:100]}' for t, w in miss.items()]
    if errs: print('\n'.join('ERROR ' + e for e in errs)); sys.exit(1)
    if '--check' in sys.argv:
        ok = (HERE / 'de.html').read_text(encoding='utf-8') == out; print('ok' if ok else 'STALE: python3 learning-app/build_de.py'); sys.exit(0 if ok else 1)
    (HERE / 'de.html').write_text(out, encoding='utf-8'); print(f'ok: de.html ({len(seg)} Bausteine)')
if __name__ == '__main__': sys.setrecursionlimit(5000); build('--list' in sys.argv)
