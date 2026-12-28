"""Muscular system dataset: structure, content checks, loads and renders in the app.
Run: python3 tests/test_muscular.py"""
import json
from collections import defaultdict, deque
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
JSON_FILE=ROOT.parent/'buecher'/'muscular-system.json'
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
ref=json.loads(JSON_FILE.read_text(encoding='utf-8'))
N={n['id']:n for n in ref['nodes']}; E=ref['edges']
check('title and size',ref['meta']['title']=='Human Muscular System' and len(N)>=400 and len(E)>=125,(len(N),len(E)))
check('every structure has function and etymology',all(n['function'] and n['etymology'] for n in N.values()))
check('functions are real sentences (at least 40 characters)',all(len(n['function'])>=40 for n in N.values()),[n['id'] for n in N.values() if len(n['function'])<40][:5])
check('single root',sum(1 for n in N.values() if not n['parent'])==1)
check('all parents exist',all((not n['parent']) or n['parent'] in N for n in N.values()))
check('no duplicate names',len({n['name'] for n in N.values()})==len(N))
for k in ['diaphragm','masseter','deltoid','supraspinatus','biceps_brachii','gluteus_maximus','quadriceps_femoris','soleus','sarcomere','type_1_fibres','radial_nerve']:
    check('contains '+k,k in N)
adj=defaultdict(set)
for e in E: adj[e['from']].add(e['to'])
def reach(a,b):
    seen={a};q=deque([a])
    while q:
        x=q.popleft()
        if x==b: return True
        for y in adj[x]:
            if y not in seen: seen.add(y);q.append(y)
    return False
check('nerve impulse to power stroke',reach('muscle_acetylcholine','power_stroke'))
check('cross-bridge cycle closes',reach('power_stroke','cross_bridge_binding') and reach('cross_bridge_binding','power_stroke'))
sup=[e for e in E if e['name'].startswith('Motor supply')]
check('motor supply starts at a nerve',len(sup)>=90 and all(N[e['from']]['name'].lower().split(' (')[0].find('nerve')>=0 or e['from'] in ('ansa_cervicalis','dorsal_rami') for e in sup),len(sup))
for a,b in [('axillary_nerve','deltoid'),('long_thoracic_nerve','serratus_anterior'),('phrenic_nerve','diaphragm'),('cn6','lateral_rectus'),('cn4','superior_oblique'),('deep_fibular_nerve','tibialis_anterior'),('femoral_nerve','quadriceps_femoris'),('recurrent_laryngeal_nerve','posterior_cricoarytenoid')]:
    check(a+' supplies '+b,b in adj[a])
import re
def leaks(e):
    ws=[w for w in re.findall('[a-z]{6,}',N[e['to']]['name'].lower()) if w not in ('muscles','superior','inferior','lateral','medial')]
    return any(w in e['name'].lower() for w in ws)
check('connection names do not give the muscle away',not [e['name'] for e in sup if leaks(e)],[e['name'] for e in sup if leaks(e)])
check('no "contains/part of" edge names',not any(e['name'].lower().startswith(('contains','part of','consists')) for e in E))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=true')
    pg.click('[data-wel]'); pg.set_input_files('#file',str(JSON_FILE)); pg.wait_for_function("document.querySelector('#title').textContent==='Human Muscular System'"); pg.wait_for_timeout(800)
    bad=pg.evaluate("""()=>{const bad=[];for(const n of data.nodes){try{selectNode(n.id);if(!document.querySelector('#detail').innerText.includes(n.name))bad.push(n.id)}catch(e){bad.push(n.id)}}return bad}""")
    check('every structure renders',not bad,bad[:5])
    qs=pg.evaluate("()=>{let broken=0,noQ=0;for(const n of data.nodes){const q=questions(n.id);if(!q.length)noQ++;for(const x of q)if(!x.correct||x.w.length!==(x.kind==='tf'?1:3)||new Set([x.correct,...x.w]).size!==(x.kind==='tf'?2:4))broken++}return{broken,noQ}}")
    check('questions well-formed and every structure has at least one',qs['broken']==0 and qs['noQ']==0,qs)
    gaps=pg.evaluate("(()=>{let g=0;for(const n of data.nodes)questions(n.id).forEach(q=>{if(q.kind==='gap')g++});return g})()")
    check('fill-the-gap questions are possible for many structures',gaps>=150,gaps)
    path=pg.evaluate("(()=>{showPractice('path');return pg_.g==='path'&&pg_.ch.length>=3})()")
    check('order-the-path game finds chains',path)
    pg.evaluate("showPractice('match')"); check('match game starts',pg.evaluate("pg_.g")=='match')
    check('no script errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
