#!/usr/bin/env python3
"""Builds the dataset JSON files from the text sources in the dataset folders next to this script.
Run: python3 learning-app/datasets/build_dataset.py [name ...]   (no name = build all; names: nervous_system, cardiovascular)
The JSON files are imported into the app (or served through the catalog); nothing is embedded in index.html

Text format (one structure per line, two spaces of indentation per level):
  @ parent_id            following unindented lines become children of parent_id ('@ -' = top level)
  id | Name | etymology | function
Connections (edges.txt):  from_id > to_id | Name | etymology | function
Other names (synonyms.txt, optional):  id | name; name
German version (de.txt):  id | Name | Funktion | Zweitname; Zweitname   and   from > to | Name | Funktion   (connections in the order of edges.txt).
  Same ids and same title as the English dataset, so progress, notes and pictures stay when the user switches the language. Written to de/<file>.json;
  the origins of the names are translated by etym_de.py (words: de_words.txt). Change an English text -> change its line in de.txt too.
Pattern words (pattern.json, optional): makes the entries with links patterns (see ARCHITEKTUR.md, four levels)
Links to other datasets (links.txt, optional; used by 'diseases'):  id | sys:Name; sys:Name   (sys = SYS in build_cases.py) -> field refs [[title, id, name], ...]
Containment ("is part of") belongs in the tree, never in edges.
"""
import json, re, sys
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
DATASETS={
 'nervous_system':('nervous-system.json','Human Nervous System','Structures of the human central and peripheral nervous system with etymology, function and the main pathways.'),
 'cardiovascular':('cardiovascular-system.json','Human Cardiovascular System','Heart, blood vessels, blood and their regulation: anatomy, blood flow, electrical conduction, cardiac cycle, haemodynamics, clotting and control of blood pressure, with etymology and function.'),
  'skeletal':('skeletal-system.json','Human Skeletal System','Bones, joints and bone tissue: skull, spine, thorax, limbs and pelvis, joint types and ligaments, bone structure, development, repair and calcium balance, with etymology and function.'),
 'muscular':('muscular-system.json','Human Muscular System','Skeletal muscles from head to foot with action, attachments and nerve supply, plus muscle tissue, contraction, energy supply, fibre types and reflexes, with etymology and function.'),
 'respiratory':('respiratory-system.json','Human Respiratory System','Airways, lungs, pleura and alveoli, mechanics of breathing, lung function, transport of oxygen and carbon dioxide, control of breathing, defence, development and common disorders, with etymology and function.'),
 'digestive':('digestive-system.json','Human Digestive System','Mouth, oesophagus, stomach, intestines, liver, bile and pancreas, gut wall, enzymes, absorption, hormones and movement, blood supply and common disorders, with etymology and function.'),
 'urinary':('urinary-system.json','Human Urinary System','Kidneys, nephron and urinary tract: filtration, tubular transport, water, salt and blood pressure control, acid-base balance, hormones, bladder control, development and common disorders, with etymology and function.'),
 'endocrine':('endocrine-system.json','Human Endocrine System','Hormones and glands: how messengers work, feedback, hypothalamus and pituitary, thyroid, calcium balance, adrenal gland, pancreas, sex hormones, pregnancy, appetite, stress and common disorders, with etymology and function.'),
 'immune':('immune-system.json','Human Immune System','Barriers, defence cells, lymphoid organs and lymph vessels, inflammation, complement, messengers, T and B cells, antibodies, memory and vaccination, pathogens, allergy, autoimmunity and treatment, with etymology and function.'),
 'reproductive':('reproductive-system.json','Human Reproductive System','Male and female organs, egg and sperm cells, hormones and cycle, fertilisation, early development, placenta, fetal circulation, pregnancy, birth, breastfeeding, life stages, contraception and disorders, with etymology and function.'),
 'skin_senses':('skin-and-senses.json','Human Skin and Senses','Skin with hair, nails and glands, touch and pain, eye and vision, ear, hearing and balance, smell, taste and their common disorders, with etymology and function.'),
 'cell_biology':('cell-biology.json','Cell Biology','Structure and function of the cell: membrane and transport, organelles, cytoskeleton, junctions, biomolecules, gene expression, signalling, cell cycle, cell death and cell types, with etymology and function.'),
 'biochemistry':('biochemistry.json','Biochemistry','Chemistry of life: water and bonds, amino acids and proteins, enzymes, sugars, lipids, vitamins, DNA and protein synthesis, energy, fat and nitrogen metabolism and their regulation, with etymology and function.'),
 'diseases':('common-diseases.json','Common Diseases','Frequent and important diseases of all organ systems: how they arise, typical signs and treatment, what leads to what, linked to the affected structures in the other datasets.'),   # last: links.txt needs the others
}
GERMAN={   # name shown in the app, description
 'nervous_system':('Nervensystem des Menschen','Aufbau des zentralen und peripheren Nervensystems mit Wortherkunft, Funktion und den wichtigsten Bahnen.'),
 'cardiovascular':('Herz-Kreislauf-System des Menschen','Herz, Blutgefäße, Blut und ihre Steuerung: Anatomie, Blutfluss, Erregungsleitung, Herzzyklus, Hämodynamik, Gerinnung und Blutdruckregelung, mit Wortherkunft und Funktion.'),
 'skeletal':('Skelettsystem des Menschen','Knochen, Gelenke und Knochengewebe: Schädel, Wirbelsäule, Brustkorb, Gliedmaßen und Becken, Gelenktypen und Bänder, Knochenaufbau, Entwicklung, Heilung und Kalziumhaushalt, mit Wortherkunft und Funktion.'),
 'muscular':('Muskelsystem des Menschen','Skelettmuskeln von Kopf bis Fuß mit Wirkung, Ansätzen und Nervenversorgung, dazu Muskelgewebe, Kontraktion, Energieversorgung, Fasertypen und Reflexe, mit Wortherkunft und Funktion.'),
 'respiratory':('Atmungssystem des Menschen','Atemwege, Lunge, Pleura und Alveolen, Atemmechanik, Lungenfunktion, Transport von Sauerstoff und Kohlendioxid, Atemsteuerung, Abwehr, Entwicklung und häufige Krankheiten, mit Wortherkunft und Funktion.'),
 'digestive':('Verdauungssystem des Menschen','Mund, Speiseröhre, Magen, Darm, Leber, Galle und Bauchspeicheldrüse, Darmwand, Enzyme, Aufnahme, Hormone und Bewegung, Blutversorgung und häufige Krankheiten, mit Wortherkunft und Funktion.'),
 'urinary':('Harnsystem des Menschen','Nieren, Nephron und Harnwege: Filtration, Transport im Tubulus, Regelung von Wasser, Salz und Blutdruck, Säure-Basen-Haushalt, Hormone, Blasensteuerung, Entwicklung und häufige Krankheiten, mit Wortherkunft und Funktion.'),
 'endocrine':('Hormonsystem des Menschen','Hormone und Drüsen: Wirkweise der Botenstoffe, Rückkopplung, Hypothalamus und Hypophyse, Schilddrüse, Kalziumhaushalt, Nebenniere, Bauchspeicheldrüse, Geschlechtshormone, Schwangerschaft, Appetit, Stress und häufige Krankheiten, mit Wortherkunft und Funktion.'),
 'immune':('Immunsystem des Menschen','Barrieren, Abwehrzellen, lymphatische Organe und Lymphgefäße, Entzündung, Komplement, Botenstoffe, T- und B-Zellen, Antikörper, Gedächtnis und Impfung, Erreger, Allergie, Autoimmunität und Behandlung, mit Wortherkunft und Funktion.'),
 'reproductive':('Fortpflanzungssystem des Menschen','Männliche und weibliche Organe, Ei- und Samenzellen, Hormone und Zyklus, Befruchtung, frühe Entwicklung, Plazenta, Kreislauf vor der Geburt, Schwangerschaft, Geburt, Stillen, Lebensphasen, Verhütung und Krankheiten, mit Wortherkunft und Funktion.'),
 'skin_senses':('Haut und Sinne des Menschen','Haut mit Haaren, Nägeln und Drüsen, Berührung und Schmerz, Auge und Sehen, Ohr, Hören und Gleichgewicht, Riechen, Schmecken und häufige Krankheiten, mit Wortherkunft und Funktion.'),
 'cell_biology':('Zellbiologie','Aufbau und Funktion der Zelle: Membran und Transport, Organellen, Zytoskelett, Zellkontakte, Biomoleküle, Genexpression, Signalübertragung, Zellzyklus, Zelltod und Zelltypen, mit Wortherkunft und Funktion.'),
 'biochemistry':('Biochemie','Chemie des Lebens: Wasser und Bindungen, Aminosäuren und Proteine, Enzyme, Zucker, Lipide, Vitamine, DNA und Proteinbildung, Energie-, Fett- und Stickstoffstoffwechsel und ihre Steuerung, mit Wortherkunft und Funktion.'),
 'diseases':('Häufige Krankheiten','Häufige und wichtige Krankheiten aller Organsysteme: wie sie entstehen, typische Zeichen und Behandlung, was wozu führt, verknüpft mit den betroffenen Strukturen der anderen Bibliotheken.'),
}
# same name, different thing: in this dataset these names (small letters, English and German) are never joined with entries of other datasets -> meta.homonyms
HOMONYMS={
 'diseases':['tetanus'],
 'skeletal':['foramen ovale','central canal','epiphyse','unterkieferast'],
 'digestive':['chief cells','hauptzellen'],
 'urinary':['hauptzellen'],
 'reproductive':['corona radiata','wechseljahre'],
 'skin_senses':['granular layer','vasodilatation'],
 'cardiovascular':['infundibulum','dehnbarkeit'],
}
SRC=OUT=TITLE=DESC=None
def select(name):
    global SRC,OUT,TITLE,DESC
    f,TITLE,DESC=DATASETS[name]; SRC=HERE/name; OUT=HERE/f
BAD_EDGE_NAME=re.compile(r'^(contains?|consists? of|part of|includes?|is part of|comprises?|has part|enth[aä]lt|besteht aus|teil von)\b',re.I)

def parse_tree():
    nodes=[];ids=set();errs=[]
    for f in sorted(SRC.glob('[0-9][0-9]_*.txt')):
        base=None;stack=[]
        for ln,raw in enumerate(f.read_text(encoding='utf-8').splitlines(),1):
            if not raw.strip() or raw.lstrip().startswith('#'): continue
            if raw.startswith('@'):
                base=raw[1:].strip(); base=None if base=='-' else base; stack=[]; continue
            ind=len(raw)-len(raw.lstrip(' '))
            if ind%2: errs.append(f'{f.name}:{ln} odd indentation'); continue
            lvl=ind//2
            parts=[p.strip() for p in raw.strip().split('|')]
            if len(parts)!=4: errs.append(f'{f.name}:{ln} expected 4 fields separated by |, got {len(parts)}: {raw.strip()[:60]}'); continue
            nid,name,ety,fn=parts
            if not re.fullmatch(r'[a-z0-9_]+',nid): errs.append(f'{f.name}:{ln} bad id {nid!r}')
            if nid in ids: errs.append(f'{f.name}:{ln} duplicate id {nid}')
            if lvl>len(stack): errs.append(f'{f.name}:{ln} indentation jumps'); continue
            del stack[lvl:]
            parent=stack[-1] if stack else base
            stack.append(nid); ids.add(nid)
            if not fn: errs.append(f'{f.name}:{ln} {nid} has no function')
            nodes.append({'id':nid,'name':name,'parent':parent,'etymology':ety,'function':fn,'images':[]})
    return nodes,errs

def parse_edges(ids,anc):
    edges=[];errs=[];seen=set()
    f=SRC/'edges.txt'
    for ln,raw in enumerate(f.read_text(encoding='utf-8').splitlines(),1):
        if not raw.strip() or raw.lstrip().startswith('#'): continue
        parts=[p.strip() for p in raw.split('|')]
        if len(parts)!=4 or '>' not in parts[0]: errs.append(f'edges.txt:{ln} bad line: {raw[:60]}'); continue
        a,b=[x.strip() for x in parts[0].split('>')]
        name,ety,fn=parts[1:]
        for x in (a,b):
            if x not in ids: errs.append(f'edges.txt:{ln} unknown node {x}')
        if a==b: errs.append(f'edges.txt:{ln} self connection {a}')
        if a in ids and b in ids and (a in anc[b] or b in anc[a]): errs.append(f'edges.txt:{ln} {a} > {b} links a structure with its own whole or part; use the tree')
        if BAD_EDGE_NAME.match(name): errs.append(f'edges.txt:{ln} edge name "{name}" expresses containment')
        if (a,b,name) in seen: errs.append(f'edges.txt:{ln} duplicate connection')
        seen.add((a,b,name))
        edges.append({'id':f'e{len(edges)+1}','from':a,'to':b,'name':name,'etymology':ety,'function':fn,'images':[]})
    return edges,errs

def parse_synonyms(nodes):
    """synonyms.txt: other real names of a structure. The app searches them and accepts them as typed answers."""
    errs=[];by={n['id']:n for n in nodes};f=SRC/'synonyms.txt'
    if not f.exists(): return errs
    for ln,raw in enumerate(f.read_text(encoding='utf-8').splitlines(),1):
        if not raw.strip() or raw.lstrip().startswith('#'): continue
        parts=[p.strip() for p in raw.split('|')]
        if len(parts)!=2 or not parts[1]: errs.append(f'synonyms.txt:{ln} expected "id | name; name"'); continue
        n=by.get(parts[0])
        if not n: errs.append(f'synonyms.txt:{ln} unknown node {parts[0]}'); continue
        if 'synonyms' in n: errs.append(f'synonyms.txt:{ln} {parts[0]} is listed twice'); continue
        syn=[s.strip() for s in parts[1].split(';') if s.strip() and s.strip().lower()!=n['name'].lower()]
        if syn: n['synonyms']=syn
    return errs

def parse_links(nodes):
    """links.txt: affected structures in the other datasets, found by name or other name; needs their finished JSON files"""
    f=SRC/'links.txt'; errs=[]
    if not f.exists(): return errs
    import build_cases as B
    IDX=B.index(); by={n['id']:n for n in nodes}
    for ln,raw in enumerate(f.read_text(encoding='utf-8').splitlines(),1):
        if not raw.strip() or raw.startswith('#'): continue
        i,_,l=[x.strip() for x in raw.partition('|')]
        if i not in by or 'refs' in by[i]: errs.append(f'links.txt:{ln} unknown or double {i}'); continue
        by[i]['refs']=[]
        for r in l.split(';'):
            k,_,name=r.strip().partition(':'); t,m=IDX.get(k,('?',{})); j=m.get(B.norm(name))
            if j: by[i]['refs'].append([t,j,B.names[t][j]])
            else: errs.append(f'links.txt:{ln} {i}: "{r.strip()}" not found')
    return errs

def parse_sounds(nodes):
    """sounds.txt: id | file in datasets/sounds | caption | Beschriftung; origin and licence of every file: sounds/sources.txt. Result {lang: {id: [...]}}
    grp (7th part in sources.txt): sounds of one group are too similar to be told apart in a question; cmp: the caption begins with 'For comparison:'"""
    out={'en':{},'de':{}}; errs=[]; f=SRC/'sounds.txt'; ids={n['id'] for n in nodes}
    if not f.exists(): return out,errs
    rows=lambda p:[(no,[x.strip() for x in l.split('|')]) for no,l in enumerate(p.read_text(encoding='utf-8').splitlines(),1) if l.strip() and l[0]!='#']
    PUP={'en':'Recorded on a training manikin (edited)','de':'An einer Übungspuppe aufgenommen (bearbeitet)'}   # collection HLS-CMDS
    SRCS={p[0]:p for _,p in rows(HERE/'sounds/sources.txt') if len(p) in (6,7)}
    for no,p in rows(f):
        if len(p)!=4 or p[0] not in ids or p[1] not in SRCS or not (HERE/'sounds'/p[1]).is_file(): errs.append(f'sounds.txt:{no} wrong line, unknown id, missing file or no source'); continue
        for k,i,by in (('en',2,'Recording (edited)'),('de',3,'Aufnahme (bearbeitet)')): out[k].setdefault(p[0],[]).append({**({'grp':SRCS[p[1]][6]} if len(SRCS[p[1]])>6 else {}),**({'cmp':1} if p[2].startswith('For comparison:') else {}),'url':'sounds/'+p[1],'caption':p[i],'credit':f'{PUP[k] if SRCS[p[1]][4].startswith("doi.org") else by}: {SRCS[p[1]][2]}, {SRCS[p[1]][3]}, {SRCS[p[1]][4]}'})
    return out,errs
def extra_meta(name,lang):
    """homonyms, and pattern.json: the words of a dataset whose entries are patterns (name, about, affects, parts, warn, note)"""
    m={'homonyms':HOMONYMS[name]} if name in HOMONYMS else {}; f=SRC/'pattern.json'
    if f.exists(): m['pattern']=json.loads(f.read_text(encoding='utf-8'))[lang]
    return m
def nums(s):
    """numbers of a text, written the same way for both languages (1,500 = 1.500, 2.5 = 2,5)"""
    s=re.sub(r'(?<=\d)[.,](?=\d{3}(?!\d))','',s); return Counter(re.findall(r'\d+(?:\.\d+)?',re.sub(r'(?<=\d),(?=\d)','.',s)))
_DE={}
def de_names(title):
    if title not in _DE:
        f=next(v[0] for v in DATASETS.values() if v[1]==title)
        _DE[title]={n['id']:re.sub(r' *\(.*?\)','',n['name']) for n in json.loads((HERE/'de'/f).read_text(encoding='utf-8'))['nodes']}
    return _DE[title]
def run_de(name,data,snd={}):
    """German text version of a dataset; stops when a structure, a connection or a word of an origin is missing"""
    from etym_de import etym
    f=SRC/'de.txt'
    if not f.exists(): print('   no German version'); return
    N,E,errs={},[],[]
    for ln,raw in enumerate(f.read_text(encoding='utf-8').splitlines(),1):
        if not raw.strip() or raw.startswith('#'): continue
        p=[x.strip() for x in raw.split('|')]
        if len(p)<3 or not p[1] or not p[2]: errs.append(f'de.txt:{ln} expected id | Name | Funktion: {raw[:60]}'); continue
        if '>' in p[0]: E.append((ln,p))
        elif p[0] in N: errs.append(f'de.txt:{ln} {p[0]} is listed twice')
        else: N[p[0]]=(ln,p)
    def text(x,p,ln,o):
        e,miss=etym(x['etymology']); errs.extend(f'de_words.txt: no German for "{m}" ({x["name"]})' for m in miss)
        if nums(x['function'])!=nums(p[2]): errs.append(f'de.txt:{ln} numbers differ: "{x["function"]}" / "{p[2]}"')
        return {**o,'name':p[1],'etymology':e,'function':p[2],'images':[],'en':x['name']}
    nodes,edges,names=[],[],{}
    for x in data['nodes']:
        if x['id'] not in N: errs.append(f'de.txt: {x["id"]} ({x["name"]}) is missing'); continue
        ln,p=N.pop(x['id']); n=text(x,p,ln,{'id':x['id'],'name':'','parent':x['parent']}); nodes.append(n)
        names.setdefault(p[1].lower(),[]).append(x['id'])
        syn=[s.strip() for s in (p[3] if len(p)>3 else '').split(';') if s.strip() and s.strip().lower()!=p[1].lower()]
        if syn: n['synonyms']=syn
        if x['id'] in snd: n['sounds']=snd[x['id']]
        if x.get('refs'): n['refs']=[[t,i,de_names(t)[i]] for t,i,_ in x['refs']]
    errs+=[f'de.txt:{v[0]} unknown structure {k}' for k,v in N.items()]+[f'de.txt: duplicate name "{k}": {v}' for k,v in names.items() if len(v)>1]
    if len(E)!=len(data['edges']): errs.append(f'de.txt: {len(E)} connections, {len(data["edges"])} expected')
    for x,(ln,p) in zip(data['edges'],E):
        if [s.strip() for s in p[0].split('>')]!=[x['from'],x['to']]: errs.append(f'de.txt:{ln} expected {x["from"]} > {x["to"]}, got {p[0]}'); break
        if BAD_EDGE_NAME.match(p[1]): errs.append(f'de.txt:{ln} edge name "{p[1]}" expresses containment')
        edges.append(text(x,p,ln,{'id':x['id'],'from':x['from'],'to':x['to'],'name':''}))
    if errs: print('\n'.join('ERROR '+e for e in errs)); sys.exit(1)
    label,desc=GERMAN[name]; out=HERE/'de'/OUT.name; out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({'meta':{'title':TITLE,'label':label,'language':'Deutsch','description':desc,**extra_meta(name,'de')},'nodes':nodes,'edges':edges},ensure_ascii=False,indent=1),encoding='utf-8')
    print(f'   German: {label} -> de/{out.name}')
def run(name):
    nodes,errs=parse_tree()
    errs+=parse_synonyms(nodes)+parse_links(nodes); snd,e3=parse_sounds(nodes); errs+=e3
    for n in nodes:
        if n['id'] in snd['en']: n['sounds']=snd['en'][n['id']]; n['_de']=snd['de'][n['id']]
    ids={n['id'] for n in nodes}; par={n['id']:n['parent'] for n in nodes}
    for n in nodes:
        if n['parent'] and n['parent'] not in ids: errs.append(f"{n['id']}: unknown parent {n['parent']}")
    anc={}
    for i in ids:
        s=set();p=par.get(i);k=0
        while p and k<500: s.add(p);p=par.get(p);k+=1
        anc[i]=s
    edges,e2=parse_edges(ids,anc); errs+=e2
    names={}
    for n in nodes: names.setdefault(n['name'].lower(),[]).append(n['id'])
    for k,v in names.items():
        if len(v)>1: errs.append(f'duplicate name "{k}": {v}')
    if errs:
        print('\n'.join('ERROR '+e for e in errs)); sys.exit(1)
    de_snd={n['id']:n.pop('_de') for n in nodes if '_de' in n}
    data={'meta':{'title':TITLE,'language':'English','description':DESC,**extra_meta(name,'en')},'nodes':nodes,'edges':edges}
    OUT.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf-8')
    top=sum(1 for n in nodes if not n['parent'])
    print(f'ok: {len(nodes)} structures ({top} top level), {len(edges)} connections -> {OUT.name} ({OUT.stat().st_size//1024} KB)')
    run_de(name,data,de_snd)
    # hint only (does not stop the build): very short texts teach little and make weak quiz questions
    short=[n['name'] for n in nodes if len(n['function'])<40]+[e['from']+' > '+e['to'] for e in edges if len(e['function'])<40]
    if short: print(f'   hint: {len(short)} function texts under 40 characters, e.g. '+'; '.join(short[:3]))
def main():
    names=sys.argv[1:] or list(DATASETS)
    for n in names:
        if n not in DATASETS: print('unknown dataset',n,'- choose from',', '.join(DATASETS)); sys.exit(2)
    for n in names:
        select(n); print(n+': ',end=''); run(n)
if __name__=='__main__': main()
