"""Skin and senses dataset: structure, content checks, loads and renders in the app.
Run: python3 tests/test_skin_senses.py"""
import json
from collections import defaultdict, deque
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
JSON_FILE=ROOT.parent/'buecher'/'skin-and-senses.json'
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
ref=json.loads(JSON_FILE.read_text(encoding='utf-8'))
N={n['id']:n for n in ref['nodes']}; E=ref['edges']
check('title and size',ref['meta']['title']=='Human Skin and Senses' and len(N)>=380 and len(E)>=165,(len(N),len(E)))
check('every structure has function and etymology',all(n['function'] and n['etymology'] for n in N.values()))
check('functions are real sentences (at least 40 characters)',all(len(n['function'])>=40 for n in N.values()),[n['id'] for n in N.values() if len(n['function'])<40][:5])
check('single root',sum(1 for n in N.values() if not n['parent'])==1)
check('all parents exist',all((not n['parent']) or n['parent'] in N for n in N.values()))
check('no duplicate names',len({n['name'] for n in N.values()})==len(N))
for k in ['epidermis','dermis','melanocytes','hair','pacinian_corpuscle','nociceptors','cornea','retina','lens','fovea','cochlea','stapes','semicircular_canals','olfactory_bulb','taste_buds','melanoma','glaucoma','bppv']:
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
check('skin renewal: base to barrier',reach('stratum_basale','barrier_function_skin'))
check('hair cycle is a circle',reach('anagen','telogen') and reach('telogen','anagen'))
check('eye fluid: made, drained, pressure, glaucoma',reach('ciliary_processes','glaucoma'))
check('light to signal, and pigment renewed',reach('rhodopsin','ganglion_cells_retina') and reach('photoisomerisation','rhodopsin'))
check('visual pathway: retina to cortex',reach('ganglion_cells_retina','visual_cortex') and reach('optic_nerve','ventral_stream'))
check('pupil reflex: optic nerve to ring muscle',reach('optic_nerve','sphincter_pupillae'))
check('tears: gland to nose',reach('lacrimal_gland','nasolacrimal_duct'))
check('hearing: auricle to cortex, pressure relief',reach('auricle_ear','auditory_cortex') and reach('stapes','round_window'))
check('balance: crystals and rings to the eye muscles',reach('otoliths','vestibulo_ocular_reflex') and reach('semicircular_canals','lateral_rectus'))
check('smell and taste reach the cortex',reach('odorant_receptors','olfactory_cortex') and reach('taste_pore','gustatory_cortex'))
check('no "contains/part of" edge names',not any(e['name'].lower().startswith(('contains','part of','consists')) for e in E))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=true')
    pg.click('[data-wel]'); pg.set_input_files('#file',str(JSON_FILE)); pg.wait_for_function("document.querySelector('#title').textContent==='Human Skin and Senses'"); pg.wait_for_timeout(800)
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
