"""Übersetzt die Herkunftsangaben (Etymologie) der Datensätze ins Deutsche. Quelle der Wörter: de_words.txt
Aufbau einer Angabe:  Greek haima 'blood' + philos 'loving'  ->  griechisch haima 'Blut' + philos 'liebend'
de_words.txt:  "EN = DE" Bedeutung in Anführungszeichen ("wort: EN = DE" gilt nur nach diesem Wort) | "EN => DE" ganze Angabe | "EN -> DE" Baustein außerhalb der Anführungszeichen
Bricht der Bau mit "no German ..." ab: die fehlende Zeile in de_words.txt ergänzen."""
import re
from pathlib import Path
HERE=Path(__file__).resolve().parent
LANG={'Greek':'griechisch','Latin':'lateinisch','English':'englisch','French':'französisch','Dutch':'niederländisch','German':'deutsch','Italian':'italienisch','Arabic':'arabisch',
 'Norse':'nordisch','Spanish':'spanisch','Persian':'persisch','Danish':'dänisch','Malay':'malaiisch','Czech':'tschechisch','Turkish':'türkisch','Portuguese':'portugiesisch','Hebrew':'hebräisch','Swedish':'schwedisch',
 'Scottish':'schottisch','American':'amerikanisch','Austrian':'österreichisch','Swiss':'schweizerisch','British':'britisch','Hungarian':'ungarisch','Finnish':'finnisch','Irish':'irisch','Canadian':'kanadisch','Japanese':'japanisch','Baltic German':'deutsch-baltisch',
 'High German':'hochdeutsch','Low German':'niederdeutsch','Provencal':'provenzalisch','Saxon':'sächsisch','Frankish':'fränkisch','Gaulish':'gallisch','Celtic':'keltisch','Egyptian':'ägyptisch','Sanskrit':'Sanskrit'}
AGE={'Old':'alt','Middle':'mittel','Late':'spät','New':'neu','Medieval':'mittel','Modern':'neu'}
JOB={'anatomist':'Anatom','physician':'Arzt','physiologist':'Physiologe','cardiologist':'Kardiologe','physicist':'Physiker','engineer':'Ingenieur','mathematician':'Mathematiker','neurosurgeon':'Neurochirurg','histologist':'Histologe',
 'biologist':'Biologe','neuroscientist':'Hirnforscher','neurologist':'Neurologe','psychiatrist':'Psychiater','neuroanatomist':'Neuroanatom','neuropathologist':'Neuropathologe','pathologist':'Pathologe','obstetrician':'Geburtshelfer','gynaecologist':'Frauenarzt',
 'scientist':'Forscher','paediatrician':'Kinderarzt','surgeon':'Chirurg','scholar':'Gelehrter','chemist':'Chemiker','natural philosopher':'Naturforscher','ear, nose and throat doctor':'Hals-Nasen-Ohren-Arzt'}
MEAN,WHOLE,PART={},{},{}
for no,l in enumerate((HERE/'de_words.txt').read_text(encoding='utf-8').splitlines(),1):
    if not l.strip() or l.startswith('#'): continue
    for sep,d in ((' => ',WHOLE),(' -> ',PART),(' = ',MEAN)):
        if sep in l:
            a,b=l.split(sep,1)
            if a in d: raise SystemExit(f'de_words.txt:{no} listed twice: {a}')
            d[a]=b.strip(); break
    else: raise SystemExit(f'de_words.txt:{no} not understood: {l}')
used=set()
QUOTE=r"((?<![A-Za-z])'(?:[^']|'(?=[a-z]))*'(?![a-z]))"
_L='|'.join(sorted(LANG,key=len,reverse=True)); _J='|'.join(sorted(JOB,key=len,reverse=True))
PART_RX=re.compile(r'(?<![\w-])(?:'+'|'.join(re.escape(k) for k in sorted(PART,key=len,reverse=True))+r')(?!\w)') if PART else None
def _dat(j): return {'Hals-Nasen-Ohren-Arzt':'Hals-Nasen-Ohren-Arzt','Gelehrter':'Gelehrten'}.get(j,j+('en' if j in('Anatom','Neuroanatom','Chirurg') else 'n' if j.endswith('e') else ''))
def _plain(s):
    """Text außerhalb der Anführungszeichen"""
    s=re.sub(rf'\bafter the ({_L}) ({_J})\b',lambda m:f'nach dem {LANG[m[1]]}en {_dat(JOB[m[2]])}',s)
    s=re.sub(rf', ({_L}) ({_J})\b',lambda m:f', {LANG[m[1]]}er {JOB[m[2]]}',s)
    s=re.sub(r'(\d{4})-(\d{4})',r'\1–\2',s)
    if PART_RX: s=PART_RX.sub(lambda m:(used.add(m[0]),PART[m[0]])[1],s)
    s=re.sub(rf'\b({"|".join(AGE)}) ({_L})\b',lambda m:AGE[m[1]]+LANG[m[2]],s)
    return re.sub(rf'\b({_L})\b',lambda m:LANG[m[1]],s)
def etym(s):
    """gibt (deutscher Text, Liste fehlender Wörter) zurück"""
    if not s: return '',[]
    m=re.match(r'(abbreviations?: |[Ss]hort for )([^;\']+)$',s)   # der ausgeschriebene Name bleibt englisch, daher kommt die Abkürzung
    if m: return ('Englische Abkürzung: ' if m[1][0]=='a' else 'Kurz für englisch ')+m[2],[]
    if s in WHOLE: used.add(s); return WHOLE[s],[]
    miss=[];before=['']
    def q(m):
        w=m[1]; k=f'{before[0]}: {w}'
        if k in MEAN: used.add(k); return f"'{MEAN[k]}'"
        if w in MEAN: used.add(w); return f"'{MEAN[w]}'"
        miss.append(w); return m[0]
    out=[]
    for i,t in enumerate(re.split(QUOTE,s)):
        if not i%2: before[0]=(re.findall(r"[^\W\d]+(?=[ (-]*$)",t) or [''])[-1]
        out.append(re.sub(r"^'(.*)'$",q,t) if i%2 else _plain(t))
    r=''.join(out)
    return r[:1].upper()+r[1:],miss
