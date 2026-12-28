"""Urinary system dataset: structure, content checks, loads and renders in the app.
Run: python3 tests/test_urinary.py"""
import json
from collections import defaultdict, deque
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
JSON_FILE=ROOT.parent/'buecher'/'urinary-system.json'
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
ref=json.loads(JSON_FILE.read_text(encoding='utf-8'))
N={n['id']:n for n in ref['nodes']}; E=ref['edges']
check('title and size',ref['meta']['title']=='Human Urinary System' and len(N)>=320 and len(E)>=115,(len(N),len(E)))
check('every structure has function and etymology',all(n['function'] and n['etymology'] for n in N.values()))
check('functions are real sentences (at least 40 characters)',all(len(n['function'])>=40 for n in N.values()),[n['id'] for n in N.values() if len(n['function'])<40][:5])
check('single root',sum(1 for n in N.values() if not n['parent'])==1)
check('all parents exist',all((not n['parent']) or n['parent'] in N for n in N.values()))
check('no duplicate names',len({n['name'] for n in N.values()})==len(N))
for k in ['kidney','glomerulus','podocytes','loop_of_henle','collecting_duct','juxtaglomerular_cells','sglt2','aquaporin_2','aldosterone','ureter','detrusor','acute_kidney_injury']:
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
check('way of the filtrate: Bowman space to urethra',reach('glomerulus','urethra') and reach('proximal_convoluted','minor_calyx'))
check('way of the blood: aorta through both capillary beds to the vena cava',reach('abdominal_aorta','peritubular_capillaries') and reach('vasa_recta','inferior_vena_cava'))
check('water: osmoreceptors to water saving',reach('osmoreceptors','aquaporin_2') and reach('osmoreceptors','antidiuresis'))
check('salt: low volume to aldosterone and sodium channel, and back to the volume',reach('volume_control','renin') and reach('renin','aldosterone') and reach('aldosterone','enac') and reach('aldosterone','volume_control'))
check('filtration: too much salt at the macula densa narrows the inflow',reach('macula_densa','adenosine_renal') and reach('adenosine_renal','afferent_arteriole'))
check('oxygen shortage to red cells',reach('hif_renal','red_bone_marrow'))
check('bladder: full store to emptying',reach('bladder_stretch_receptors','bladder_emptying'))
check('no "contains/part of" edge names',not any(e['name'].lower().startswith(('contains','part of','consists')) for e in E))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=true')
    pg.click('[data-wel]'); pg.set_input_files('#file',str(JSON_FILE)); pg.wait_for_function("document.querySelector('#title').textContent==='Human Urinary System'"); pg.wait_for_timeout(800)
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
