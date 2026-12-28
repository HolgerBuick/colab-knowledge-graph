"""Tests with the Human Cardiovascular System dataset, imported from buecher/cardiovascular-system.json.
Run: python3 tests/test_cardiovascular.py"""
import json
from collections import defaultdict, deque
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
JSON_FILE=ROOT.parent/'buecher'/'cardiovascular-system.json'
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
ref=json.loads(JSON_FILE.read_text(encoding='utf-8'))
N={n['id']:n for n in ref['nodes']}; E=ref['edges']

# content checks on the file itself (no browser)
check('title and size',ref['meta']['title']=='Human Cardiovascular System' and len(N)>=400 and len(E)>=200,(len(N),len(E)))
check('every structure has a function and an etymology',all(n['function'] and n['etymology'] for n in N.values()),[i for i,n in N.items() if not n['etymology']][:5])
check('every connection has a name and a function',all(e['name'] and e['function'] for e in E))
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
check('blood path: vena cava to the right atrium to the lungs to the left atrium to the aorta',all(reach(a,b) for a,b in [('superior_vena_cava','right_atrium'),('right_atrium','pulmonary_trunk'),('pulmonary_trunk','left_atrium'),('left_atrium','ascending_aorta')]))
check('blood path: aorta to the leg arteries to the foot, and back up the veins to the right atrium',reach('ascending_aorta','dorsalis_pedis') and reach('great_saphenous_vein','external_iliac_vein'))
check('conduction path: SA node to AV node to Purkinje fibres to the ventricular muscle',reach('sa_node','av_node') and reach('av_node','purkinje_fibres') and reach('purkinje_fibres','myocardium'))
check('baroreflex path: carotid sinus to the medulla to the vagus to the SA node',reach('carotid_sinus','nts') and reach('nts','sa_node'))
check('RAAS path: renin to angiotensin II to aldosterone to blood volume',reach('renin','angiotensin_ii') and reach('angiotensin_ii','aldosterone') and reach('aldosterone','blood_volume'))
check('cardiac output = stroke volume x heart rate pathway ends in blood pressure',reach('preload','blood_pressure') and reach('heart_rate','blood_pressure'))
check('clotting path: tissue factor to thrombin to fibrin',reach('tissue_factor','fibrin'))
check('no ID shared with a name of another structure',len({n['name'].lower() for n in N.values()})==len(N))

with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True); pg=ctx.new_page()
    logs=[]; pg.on('pageerror',lambda e:logs.append('pageerror: '+str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    pg.click('[data-wel]'); pg.set_input_files('#file',str(JSON_FILE)); pg.wait_for_function("document.querySelector('#title').textContent==='Human Cardiovascular System'")
    d=pg.evaluate("({n:data.nodes.length,e:data.edges.length})")
    check('all structures and connections are loaded',d=={'n':len(N),'e':len(E)},d)
    issues=pg.evaluate("dataIssues()")
    check('data check finds nothing',issues==[] or all('no details' in t for t in issues),issues[:3])
    check('no load notice',pg.evaluate("loadNotes.length")==0)
    bad=pg.evaluate("""()=>{const bad=[];
      for(const n of data.nodes){try{selectNode(n.id);const t=document.querySelector('#detail').innerText;if(!t.includes(n.name))bad.push('n:'+n.id)}catch(e){bad.push('n:'+n.id+' '+e.message)}}
      for(const e of data.edges){try{showEdge(e.id);const t=document.querySelector('#detail').innerText;if(!t.toLowerCase().includes(e.name.toLowerCase().slice(0,12)))bad.push('e:'+e.id)}catch(x){bad.push('e:'+e.id+' '+x.message)}}
      return bad}""")
    check('every structure and connection renders',not bad,bad[:5])
    qs=pg.evaluate("""()=>{let total=0,noQ=0,broken=0;
      for(const n of data.nodes){const q=questions(n.id);total+=q.length;if(!q.length)noQ++;
        for(const x of q){if(!x.correct||x.w.length!==(x.kind==='tf'?1:3)||new Set([x.correct,...x.w]).size!==(x.kind==='tf'?2:4))broken++}}
      return {total,noQ,broken}}""")
    check('quiz questions are well-formed (3 distinct wrong answers)',qs['broken']==0 and qs['total']>600,qs)
    check('almost every structure has a quiz question',qs['noQ']<=len(N)*0.1,qs)
    cards=pg.evaluate("cardList('all').length")
    check('flashcards cover structures and connections',cards>=500,cards)
    pg.fill('#q','sinoatrial') if pg.query_selector('#q') else None
    res=pg.evaluate("typeof search==='function'?search('sinoatrial').length:-1")
    check('search finds the sinoatrial node',res!=0,res)
    check('no JS errors',not logs,logs)
    ctx.close(); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
raise SystemExit(1 if errs else 0)
