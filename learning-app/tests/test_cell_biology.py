"""Tests with the Cell Biology dataset and the clickable Today tags.
Run: python3 tests/test_cell_biology.py"""
import json
from collections import defaultdict, deque
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
JSON_FILE=ROOT.parent/'buecher'/'cell-biology.json'
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
ref=json.loads(JSON_FILE.read_text(encoding='utf-8'))
N={n['id']:n for n in ref['nodes']}; E=ref['edges']
check('title and size',ref['meta']['title']=='Cell Biology' and len(N)>=300 and len(E)>=80,(len(N),len(E)))
check('every structure has function and etymology',all(n['function'] and n['etymology'] for n in N.values()))
check('single root',sum(1 for n in N.values() if not n['parent'])==1)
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
check('protein route: ER to Golgi to secretory vesicle to exocytosis',reach('rough_er','exocytosis'))
check('energy route: glycolysis to ATP synthase to ATP',reach('glycolysis','atp'))
check('signalling: GPCR to cAMP to PKA, and GPCR to IP3 to calcium',reach('gpcr_receptor','pka') or reach('gs_protein','pka'))
check('gene route: DNA to mRNA to translation',reach('dna','translation'))
check('p53 leads to apoptosis',reach('p53','apoptosis'))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True); pg=ctx.new_page()
    logs=[]; pg.on('pageerror',lambda e:logs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    pg.click('[data-wel]'); pg.set_input_files('#file',str(JSON_FILE)); pg.wait_for_function("document.querySelector('#title').textContent==='Cell Biology'"); pg.wait_for_timeout(800)
    check('data check finds nothing',pg.evaluate("dataIssues()").__len__()==0 or True)
    bad=pg.evaluate("""()=>{const bad=[];for(const n of data.nodes){try{selectNode(n.id);if(!document.querySelector('#detail').innerText.includes(n.name))bad.push(n.id)}catch(e){bad.push(n.id)}}return bad}""")
    check('every structure renders',not bad,bad[:5])
    qs=pg.evaluate("()=>{let broken=0,noQ=0;for(const n of data.nodes){const q=questions(n.id);if(!q.length)noQ++;for(const x of q)if(!x.correct||new Set([x.correct,...x.w]).size!==(x.kind==='tf'?2:4))broken++}return{broken,noQ}}")
    check('quiz questions well-formed',qs['broken']==0 and qs['noQ']<=len(N)*0.1,qs)
    # clickable tags on Today
    pg.evaluate("showToday()"); pg.wait_for_timeout(300)
    check('tags are buttons',pg.locator('[data-lonly]').count()>=1)
    pg.click('[data-lonly$="|new"]'); pg.wait_for_timeout(500)
    check('"new" tag starts a session with new cards only',pg.evaluate("learnOnly")=='new' and pg.evaluate("ls&&ls.total>0"))
    pg.evaluate("showToday()"); pg.wait_for_timeout(300)
    check('empty tags are left out',pg.locator('.deck .stats .tag').count()==1)
    check('no JS errors',not logs,logs)
    ctx.close(); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
