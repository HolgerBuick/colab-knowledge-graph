#!/usr/bin/env python3
"""Builds datasets/nervous-system.json from the text sources in datasets/nervous_system/
and (optionally) embeds it into index.html. Run: python3 learning-app/datasets/build_dataset.py [--embed]

Text format (one structure per line, two spaces of indentation per level):
  @ parent_id            following unindented lines become children of parent_id ('@ -' = top level)
  id | Name | etymology | function
Connections (edges.txt):  from_id > to_id | Name | etymology | function
Containment ("is part of") belongs in the tree, never in edges.
"""
import json, re, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SRC=HERE/'nervous_system'
OUT=HERE/'nervous-system.json'
TITLE='Human Nervous System'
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

def main():
    nodes,errs=parse_tree()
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
    data={'meta':{'title':TITLE,'language':'English','description':'Structures of the human central and peripheral nervous system with etymology, function and the main pathways.'},'nodes':nodes,'edges':edges}
    OUT.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf-8')
    top=sum(1 for n in nodes if not n['parent'])
    print(f'ok: {len(nodes)} structures ({top} top level), {len(edges)} connections -> {OUT.name} ({OUT.stat().st_size//1024} KB)')
    if '--embed' in sys.argv:
        html=HERE.parent/'index.html'; s=html.read_text(encoding='utf-8')
        a,b='/*DATASET-START*/','/*DATASET-END*/'
        i,j=s.index(a),s.index(b)
        # the closing script tag must not appear inside the data
        payload=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
        s=s[:i+len(a)]+'\nconst BUILTIN='+payload+';\n'+s[j:]
        html.write_text(s,encoding='utf-8'); print('embedded into index.html')
if __name__=='__main__': main()
