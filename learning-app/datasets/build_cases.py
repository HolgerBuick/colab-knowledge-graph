#!/usr/bin/env python3
"""Baut datasets/cases/cases.json (Fallbeispiele ueber mehrere Datensaetze) aus cases/cases_*.txt. Danach build_catalog.py.
Aufruf: python3 learning-app/datasets/build_cases.py
Format:  # id | Titel | Schwierigkeit 1-3     > Geschichte     ? Frage     + richtig | Erklaerung     - falsch | warum nicht
         @ sys:Name; sys:Name (Strukturen zur Frage)     ~ sys:Name | Schritt (Ablauf in der richtigen Reihenfolge, 4-6 Schritte)
Dazu cases/clues.txt: Untersuchungen, Verdacht und Diagnose, cases/why.txt: warum die anderen Verdachte nicht passen (Format im Kopf der Dateien).
Dazu cases/words.json: Name, Zeichen und die vier Schritte (beobachten, untersuchen, erklaeren, eingreifen) der Sammlung in beiden Sprachen.
Der Schritt 4 (Feld act) kommt aus dem Teil Treatment/Behandlung der Krankheit; ohne Krankheit aus der Zeile > in clues.txt.
Namen werden ueber Name oder Zweitnamen im Datensatz gefunden; unbekannte Namen brechen den Bau ab.
Deutsch: cases/de.txt (gleiche Reihenfolge, ohne @ und Schwierigkeit) -> datasets/de/cases.json; Strukturen und Zahl der Zeilen kommen aus dem Englischen."""
import json, re, sys, difflib
from pathlib import Path
HERE=Path(__file__).resolve().parent
SYS={'nerv':'nervous-system','card':'cardiovascular-system','cell':'cell-biology','skel':'skeletal-system','musc':'muscular-system','resp':'respiratory-system',
     'dige':'digestive-system','urin':'urinary-system','endo':'endocrine-system','immu':'immune-system','repr':'reproductive-system','skin':'skin-and-senses'}
norm=lambda s:re.sub(r'[^a-z0-9]+',' ',s.lower()).strip()
names={}
def index():
    out={}
    for k,f in SYS.items():
        d=json.loads((HERE/(f+'.json')).read_text(encoding='utf-8')); m={}
        for n in d['nodes']:
            for s in (n['name'],re.sub(r'\(.*?\)','',n['name'])): m.setdefault(norm(s),n['id'])
        for n in d['nodes']:
            for s in n.get('synonyms',[])+re.findall(r'\((.*?)\)',n['name']): m.setdefault(norm(s),n['id'])
        names[d['meta']['title']]={n['id']:re.sub(r' *\(.*?\)','',n['name']) for n in d['nodes']}
        out[k]=(d['meta']['title'],m)
    return out
def clues(cases,errs):
    """cases/clues.txt: Untersuchen (ex), falsche Verdachte (sus) und Diagnose (dx) in beiden Sprachen; Ergebnis {id: {'en':…, 'de':…}}"""
    out={}; c=None; ids={c['id'] for c in cases}
    ACT={}; PART={'en':(' Treatment: ',' Danger signs: '),'de':(' Behandlung: ',' Warnzeichen: ')}
    for k,f in (('en','common-diseases.json'),('de','de/common-diseases.json')):
        for n in json.loads((HERE/f).read_text(encoding='utf-8'))['nodes']: ACT[k,n['id']]=n['function'].partition(PART[k][0])[2].partition(PART[k][1])[0]
    DIS={k:{n['id']:n['name'] for n in json.loads((HERE/f).read_text(encoding='utf-8'))['nodes']} for k,f in (('en','common-diseases.json'),('de','de/common-diseases.json'))}
    for no,l in enumerate((HERE/'cases/clues.txt').read_text(encoding='utf-8').splitlines(),1):
        if not l.strip() or l[0]=='%': continue
        t,p=l[0],[x.strip() for x in l[2:].split(' | ')]; w=f'clues.txt:{no}'
        if t=='#':
            if p[0] not in ids or p[0] in out: errs.append(w+': unknown or double case '+p[0])
            c=out[p[0]]={k:{'dx':['',''],'ex':[],'sus':[]} for k in ('en','de')}; continue
        if t=='&':
            if p[0] not in DIS['en']: errs.append(w+': unknown disease '+p[0])
            else:
                for k in ('en','de'): c[k]['dis']=['Common Diseases',p[0],DIS[k][p[0]]]; c[k]['act']=ACT[k,p[0]]
            continue
        snd=[p.pop()] if t=='!' and len(p)==5 else []   # freiwillig fuenfter Teil: Aufnahme sounds/name.mp3
        if snd and not (HERE/snd[0]).is_file(): errs.append(w+': no such sound '+snd[0])
        if len(p)!=(4 if t=='!' else 2) or not all(p): errs.append(w+': wrong number of parts'); continue
        for k,i in (('en',0),('de',1)):
            if t=='=': c[k]['dx'][0]=p[i]
            elif t==':': c[k]['dx'][1]=p[i]
            elif t=='>': c[k]['act']=p[i]
            elif t=='!': c[k]['ex'].append(p[2*i:2*i+2]+snd)
            elif t=='x': c[k]['sus'].append(p[i])
            else: errs.append(w+': unknown line')
    # cases/why.txt: warum die falschen Verdachte nicht passen (why: [[Text, Krankheit oder null], ...], Reihenfolge wie sus)
    c=None
    for no,l in enumerate((HERE/'cases/why.txt').read_text(encoding='utf-8').splitlines(),1):
        if not l.strip() or l[0]=='%': continue
        p=[x.strip() for x in l[2:].split(' | ')]; w=f'why.txt:{no}'
        if l[0]=='#': c=out.get(p[0]); c or errs.append(w+': unknown case '+p[0]); [c[k].update(why=[]) for k in ('en','de') if c]; continue
        if len(p)!=3 or not c or p[2]!='-' and p[2] not in DIS['en']: errs.append(w+': wrong line or unknown disease'); continue
        if re.findall(r'\d+',p[0])!=re.findall(r'\d+',p[1]): errs.append(w+': numbers differ')
        for k,i in (('en',0),('de',1)): c[k]['why'].append([p[i],None if p[2]=='-' else ['Common Diseases',p[2],DIS[k][p[2]]]])
    for i in ids:
        for k in ('en','de'):
            x=out.get(i,{}).get(k)
            if not x or not all(x['dx']) or len(x['ex'])!=3 or len(set(x['sus'])|{x['dx'][0]})!=4 or len(x.get('why',[]))!=3 or not x.get('act'): errs.append(f'clues.txt: {i} incomplete')
    return out
def german(cases,CL):
    """deutsche Fassung: Texte aus cases/de.txt, alles andere aus den englischen Faellen"""
    f=HERE/'cases/de.txt'; errs=[]; G=[]; c=None
    if not f.exists(): return
    nm={}
    for x in SYS.values():
        d=json.loads((HERE/'de'/(x+'.json')).read_text(encoding='utf-8')); nm[d['meta']['title']]={n['id']:re.sub(r' *\(.*?\)','',n['name']) for n in d['nodes']}
    for no,l in enumerate(f.read_text(encoding='utf-8').splitlines(),1):
        if not l.strip() or l[0]=='%': continue
        t,b=l[0],l[2:].strip()
        if t=='#': i,_,title=b.partition(' | '); c={'id':i.strip(),'title':title.strip(),'story':'','qs':[],'chain':[]}; G.append(c)
        elif t=='>': c['story']=(c['story']+' '+b).strip()
        elif t=='?': c['qs'].append({'q':b,'o':[]})
        elif t in '+-':
            x,_,y=b.partition(' | '); o=c['qs'][-1]['o']
            if not y.strip() or (t=='+')!=(not o): errs.append(f'de.txt:{no}: explanation or order wrong')
            o.append([x.strip(),y.strip()])
        elif t=='~': c['chain'].append(b)
        else: errs.append(f'de.txt:{no}: unknown line')
    if [c['id'] for c in G]!=[c['id'] for c in cases]: errs.append('de.txt: other cases than in cases_*.txt')
    out=[]
    for e,g in zip(cases,G):
        if len(e['qs'])!=len(g['qs']) or len(e['chain'])!=len(g['chain']) or any(len(q['o'])!=4 or len({norm(o[0]) for o in q['o']})!=4 for q in g['qs']): errs.append(g['id']+': number of questions, options or steps differs'); continue
        R=lambda r:[r[0],r[1],nm[r[0]][r[1]]]
        out.append({**e,**CL[e['id']]['de'],'title':g['title'],'story':g['story'],'qs':[{'q':b['q'],'o':b['o'],'refs':[R(r) for r in a['refs']]} for a,b in zip(e['qs'],g['qs'])],'chain':[[R(a[0]),b] for a,b in zip(e['chain'],g['chain'])]})
    if errs: print('\n'.join('ERROR '+e for e in errs)); sys.exit(1)
    long=sum(len(q['o'][0][0])==max(len(o[0]) for o in q['o']) for c in out for q in c['qs']); tot=sum(len(c['qs']) for c in out)
    (HERE/'de/cases.json').write_text(json.dumps({'type':'wg-cases','version':1,'words':WORDS['de'],'cases':out},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print(f'   German: {len(out)} cases (right answer is the longest one in {long} of {tot})')
WORDS=json.loads((HERE/'cases/words.json').read_text(encoding='utf-8'))
def main():
    IDX,errs,cases,c=index(),[],[],None
    def ref(s,where):
        k,_,name=s.strip().partition(':')
        if k not in IDX: errs.append(f'{where}: unknown system "{s}"'); return None
        t,m=IDX[k]; i=m.get(norm(name))
        if not i: errs.append(f'{where}: "{name}" not in {t}; near: '+', '.join(difflib.get_close_matches(norm(name),m,4,.5))); return None
        return [t,i,names[t][i]]
    for f in sorted((HERE/'cases').glob('cases_*.txt')):
        for no,l in enumerate(f.read_text(encoding='utf-8').splitlines(),1):
            if not l.strip(): continue
            w=f'{f.name}:{no}'; tag,body=l[0],l[2:].strip()
            if tag=='#':
                p=[x.strip() for x in body.split('|')]; c={'id':p[0],'title':p[1],'level':int(p[2]),'story':'','qs':[],'chain':[]}; cases.append(c)
            elif tag=='>': c['story']=(c['story']+' '+body).strip()
            elif tag=='?': c['qs'].append({'q':body,'o':[],'refs':[]})
            elif tag in '+-':
                a,_,b=body.partition(' | '); o=c['qs'][-1]['o']
                if not b: errs.append(w+': explanation missing')
                if (tag=='+')!=(not o): errs.append(w+': the right answer (+) comes first and once')
                o.append([a.strip(),b.strip()])
            elif tag=='@': c['qs'][-1]['refs']=[r for r in (ref(s,w) for s in body.split(';') if s.strip()) if r]
            elif tag=='~':
                a,_,b=body.partition(' | '); c['chain'].append([ref(a,w),b.strip()])
            else: errs.append(w+': unknown line')
    ids=[c['id'] for c in cases]; errs+=[f'duplicate id {i}' for i in set(ids) if ids.count(i)>1]
    longest=tot=0
    for c in cases:
        if len(c['qs'])<3 or not 4<=len(c['chain'])<=6 or len(c['story'])<60: errs.append(c['id']+': too few questions, steps or text')
        for q in c['qs']:
            if len(q['o'])!=4 or len({norm(o[0]) for o in q['o']})!=4: errs.append(c['id']+': four different options needed: '+q['q'])
            if not q['refs']: errs.append(c['id']+': no structures: '+q['q'])
            tot+=1; L=[len(o[0]) for o in q['o']]; longest+=L[0]==max(L)
        c['systems']=sorted({r[0] for q in c['qs'] for r in q['refs']}|{s[0][0] for s in c['chain'] if s[0]})
        if len(c['systems'])<2: errs.append(c['id']+': a case should connect at least two datasets')
    CL=clues(cases,errs)
    if errs: print('\n'.join('ERROR '+e for e in errs)); sys.exit(1)
    for c in cases: c.update(CL[c['id']]['en'])
    if longest>tot*.4: print(f'   hint: the right answer is the longest one in {longest} of {tot} questions')
    (HERE/'cases/cases.json').write_text(json.dumps({'type':'wg-cases','version':1,'words':WORDS['en'],'cases':cases},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print(f'ok: {len(cases)} cases, {tot} questions'); german(cases,CL)
if __name__=='__main__': main()
