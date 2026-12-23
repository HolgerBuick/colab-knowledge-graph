#!/usr/bin/env python3
"""Builds the dataset JSON files from the text sources in the dataset folders next to this script.
Run: python3 learning-app/datasets/build_dataset.py [name ...]   (no name = build all; names: nervous_system, cardiovascular)
The JSON files are imported into the app (or served through the catalog); nothing is embedded in index.html

Text format (one structure per line, two spaces of indentation per level):
  @ parent_id            following unindented lines become children of parent_id ('@ -' = top level)
  id | Name | etymology | function
Connections (edges.txt):  from_id > to_id | Name | etymology | function
Other names (synonyms.txt, optional):  id | name; name
Containment ("is part of") belongs in the tree, never in edges.
"""
import json, re, sys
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

def run():
    nodes,errs=parse_tree()
    errs+=parse_synonyms(nodes)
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
    data={'meta':{'title':TITLE,'language':'English','description':DESC},'nodes':nodes,'edges':edges}
    OUT.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf-8')
    top=sum(1 for n in nodes if not n['parent'])
    print(f'ok: {len(nodes)} structures ({top} top level), {len(edges)} connections -> {OUT.name} ({OUT.stat().st_size//1024} KB)')
    # hint only (does not stop the build): very short texts teach little and make weak quiz questions
    short=[n['name'] for n in nodes if len(n['function'])<40]+[e['from']+' > '+e['to'] for e in edges if len(e['function'])<40]
    if short: print(f'   hint: {len(short)} function texts under 40 characters, e.g. '+'; '.join(short[:3]))
def main():
    names=sys.argv[1:] or list(DATASETS)
    for n in names:
        if n not in DATASETS: print('unknown dataset',n,'- choose from',', '.join(DATASETS)); sys.exit(2)
    for n in names:
        select(n); print(n+': ',end=''); run()
if __name__=='__main__': main()
