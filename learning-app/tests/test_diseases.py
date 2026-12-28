"""Dataset "Common Diseases": content, links to the other datasets, page "Diseases & cases", the way between disease, structure and case.
Run: python3 tests/test_diseases.py"""
import functools, http.server, json, re, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
load=lambda f:json.loads((APP.parent/'buecher'/f).read_text(encoding='utf-8'))
EN,DE=load('common-diseases.json'),load('de/common-diseases.json'); N={n['id']:n for n in EN['nodes']}; ill=[n for n in EN['nodes'] if 'refs' in n]
ids={}
for f in (APP.parent/'buecher').glob('*.json'):
    d=load(f.name)
    if 'nodes' in d: ids[d['meta']['title']]={n['id'] for n in d['nodes']}
check('size, single root',len(ill)>=275 and len(EN['edges'])>=180 and sum(not n['parent'] for n in EN['nodes'])==1,(len(ill),len(EN['edges'])))
check('every disease: what happens, signs, treatment (both languages)',all(re.fullmatch(r'.{40,} Typical: .+ Treatment: .+\.',n['function']) for n in ill) and all(re.fullmatch(r'.{40,} Typisch: .+ Behandlung: .+\.',n['function']) for n in DE['nodes'] if 'refs' in n))
check('every disease names existing structures of other datasets',all(n['refs'] and all(r[1] in ids[r[0]] for r in n['refs']) for n in ill)); check('all 12 other datasets are used',len({r[0] for n in ill for r in n['refs']})==12)
D2={n['id']:n for n in DE['nodes']}; wa=[n['id'] for n in ill if ' Danger signs: ' in n['function']]
check('danger signs stand last and in both languages',len(wa)>=70 and all((' Warnzeichen: ' in D2[n['id']]['function'])==(n['id'] in wa) for n in ill) and all(N[i]['function'].index(' Danger signs: ')>N[i]['function'].index(' Treatment: ') for i in wa),len(wa))
check('etymology for every disease',all(n['etymology'] for n in ill))
check('cases point to existing diseases',all(c['dis'][1] in N for f in ('zugaben/beispiele-patientenfaelle-en.json','zugaben/beispiele-patientenfaelle-de.json') for c in load(f)['cases'] if 'dis' in c) and sum('dis' in c for c in load('zugaben/beispiele-patientenfaelle-en.json')['cases'])>=28)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
BASE='http://127.0.0.1:%d/learning-app/'%srv.server_address[1]
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for page,w in (('index.html',('Diseases & cases','Typical:','Heart attack')),('de.html',('Krankheiten & Fälle','Typisch:','Herzinfarkt'))):
        pg=b.new_context(viewport={'width':390,'height':800},service_workers='block').new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate; txt=lambda:pg.inner_text('#detail')
        pg.goto(BASE+page); pg.wait_for_selector('html[data-ready]'); ev("extraQ=true"); pg.wait_for_function("catItems.length>0")
        ev("(async()=>{const e=catItems.find(x=>x.title==='Human Cardiovascular System'),j=parseDataset(await fetchDataset(e));j.meta.title=e.title;await addDataset(j,e.sha1);load(clone(lib[e.title].data),true);await loadCases()})()")
        pg.click('[data-tab=l]'); pg.click('#detail [data-m=cases]'); check(page+': page with both parts',w[0] in txt() and pg.locator('[data-act=patget]').count()==1 and pg.locator('.cgo[data-case]').count()==len(load('zugaben/beispiele-patientenfaelle-en.json')['cases']))
        ev("selectNode('left_ventricle')"); check('no list of diseases without the dataset',pg.locator('.npat').count()==0); ev("showCases()")
        pg.click('[data-act=patget]'); pg.wait_for_selector('.patbox .chips'); check('one tap fetches the dataset, then the parts of the body',pg.locator('.patbox [data-xgo]').count()==12)
        pg.locator('.patbox [data-xgo]').first.click(); pg.locator('#detail [data-go=heart_attack]').first.click(); check('disease with signs and affected structures',w[1] in txt() and pg.locator('.fnp').count()==2 and pg.locator('#nrefs [data-xgo]').count()>=2)
        check('and its case',pg.locator('#ncases [data-case=infarct]').count()==1)
        pg.locator('#nrefs [data-xgo=myocardium]').click(); check('structure opens in its dataset and names its diseases',ev("curTitle")=='Human Cardiovascular System' and w[2] in pg.locator('.npat').text_content())
        pg.click('.npat summary'); pg.click('.npat [data-xgo=heart_attack]'); check('and back to the disease',ev("curTitle")=='Common Diseases' and ev("curView.id")=='heart_attack')
        ev("(()=>{showCase('infarct',true);const c=caseOf('infarct');caseSus(0);for(const q of c.qs){casePick(0);caseNext()}for(let i=0;i<c.chain.length-1;i++)caseOrder(i)})()"); check('a solved case leads to its disease',pg.locator('#cdx [data-xgo=heart_attack]').count()==1)
        ev("switchTo('Common Diseases')"); bad=ev("()=>{const bad=[];for(const n of data.nodes){try{selectNode(n.id);if(!document.querySelector('#detail').innerText.includes(n.name))bad.push(n.id)}catch(e){bad.push(n.id)}}return bad}"); check('every disease renders',not bad,bad[:5])
        q=ev("()=>{let broken=0,noQ=0;for(const n of data.nodes){const q=questions(n.id);if(!q.length)noQ++;for(const x of q)if(!x.correct||new Set([x.correct,...x.w]).size!==(x.kind==='tf'?2:4))broken++}return[broken,noQ]}"); check('questions for every disease',q==[0,0],q)
        ev("selectNode('cystitis')"); ps=pg.locator('#detail .fnp').all_inner_texts(); check('danger signs are a paragraph of their own',len(ps)==3 and ps[2].startswith(('Danger signs:','Warnzeichen:')),ps[2:])
        check('no script errors',not je,je)
    x=ev("()=>{const d={nodes:[{id:'a',name:'A',refs:'x'},{id:'b',name:'B',refs:[[1]]}],edges:[]};validate(d);return d.nodes.some(n=>'refs' in n)}"); check('damaged links in a foreign file are dropped',x is False)
    b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
