"""One network over all datasets (map, way, same structures) and the essentials of a dataset.
Run: python3 tests/test_network_core.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
ALL=[json.loads(f.read_text(encoding='utf-8')) for f in sorted((ROOT.parent/'buecher').glob('*.json')) if f.name not in ('index.json','faecher.json')]
LINKS=json.loads((ROOT.parent/'buecher/zugaben/verbindungen-en.json').read_text(encoding='utf-8'))
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e)))
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    ev=pg.evaluate; op=lambda t:ev("t=>load(clone(lib[t].data),true)",t)
    pg.goto((ROOT/'index.html').as_uri()); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    ev("d=>addDataset(d)",ALL[0]); op(ALL[0]['meta']['title']); check('one dataset alone: no switch for all datasets',not ev("manyDs()"))
    ev("async l=>{for(const d of l)await addDataset(d)}",ALL[1:]); S='Human Skin and Senses'; op(S)
    check('without the link list the names decide',ev("netAll().N.retina.src.length")==2); ev("j=>{lkSet(j,'x')}",LINKS)
    # ---- network
    ms=ev("(()=>{netC.clear();const t=performance.now();netAll();return performance.now()-t})()"); G=ev("[Object.keys(netAll().N).length,netAll().edges.length,data.nodes.length]"); check('network is built quickly',ms<700,(round(ms),G))
    check('no point holds two structures of one dataset',ev("Object.values(netAll().N).every(c=>new Set(c.src.map(s=>s.t)).size===c.src.length)"))
    check('every connection has both ends',ev("netAll().edges.every(e=>netAll().N[e.from]&&netAll().N[e.to]&&e.from!==e.to)"))
    src=lambda t,i:(op(t),ev("i=>netAll().N[i].src.map(s=>s.t).sort()",i))[1]
    check('the same thing is joined: retina, renin',src(S,'retina')==['Human Nervous System',S] and len(src('Human Urinary System','renin'))==3)
    ovale=ev("lib['Human Cardiovascular System'].data.nodes.find(n=>n.name.startsWith('Foramen ovale')).id"); sk=ev("lib['Human Skeletal System'].data.nodes.find(n=>n.name.startsWith('Foramen ovale')).id")
    check('different things with the same name stay apart',src('Human Cardiovascular System',ovale)==['Human Cardiovascular System','Human Reproductive System'] and src('Human Skeletal System',sk)==['Human Skeletal System'])
    chief=ev("lib['Human Digestive System'].data.nodes.find(n=>n.name==='Chief cells').id"); check('chief cells of the stomach are not those of the parathyroid',src('Human Digestive System',chief)==['Human Digestive System'])
    # ---- map
    op(S); ev('initHist()'); M=ev("(()=>{const G=netAll();for(const n of data.nodes){const l=G.edges.filter(e=>e.t!==curTitle&&((e.from===n.id&&G.N[e.to].src[0].t!==curTitle)||(e.to===n.id&&G.N[e.from].src[0].t!==curTitle)));if(l.length)return n.id}})()"); ev("i=>showMap(i)",M); far=ev("[...document.querySelectorAll('.mb.far')].map(b=>b.dataset.xt)"); check('map shows points of other datasets',len(far)>0,far)
    check('boxes do not overlap and fit',ev("(()=>{const r=[...document.querySelectorAll('.mb')].map(b=>b.getBoundingClientRect());return r.every((a,i)=>a.left>=0&&a.right<=390&&r.every((c,j)=>i===j||a.right<=c.left+.5||c.right<=a.left+.5||a.bottom<=c.top+.5||c.bottom<=a.top+.5))})()"))
    pg.locator('.mb.far').first.click(); check('tapping one opens its dataset on the map',ev("curTitle")==far[0] and ev("curView.k")=='m'); pg.go_back(); pg.wait_for_timeout(300); check('back returns to the first dataset',ev("curTitle")==S and ev("mapId")==M)
    x=ev("netAll().edges.find(e=>e.t!==curTitle&&(e.from===mapId||e.to===mapId))"); 
    if x: ev("i=>{mapE=i;drawMap(true)}",x['id']); check('a connection of another dataset is explained',x['name'] in pg.inner_text('#mapinf') and x['t'] in pg.inner_text('#mapinf')); pg.click('#mapinf [data-xedge]'); check('and opens there',ev("curTitle")==x['t'] and ev("curView.k")=='e'); pg.go_back(); pg.wait_for_timeout(300)
    ev("i=>showMap(i)",M); pg.click('[data-act=mapx]'); check('can be limited to this dataset',pg.locator('.mb.far').count()==0 and 'This dataset only' in pg.inner_text('#detail')); pg.click('[data-act=mapx]')
    bad=[]
    for d in ALL: op(d['meta']['title']); bad+=ev("data.nodes.filter((n,i)=>i%9===0).filter(n=>{showMap(n.id);return !document.querySelector('.mb.mid')&&!/no connections/.test($('#mapbox').textContent)}).map(n=>n.id)")
    check('maps of all datasets can be drawn',not bad and not je,(bad[:3],je[:2]))
    # ---- way across datasets
    op(S)
    pair=ev("(()=>{for(const a of data.nodes)for(const c of Object.values(netAll().N)){if(c.src[0].t===curTitle)continue;const s=routeOf(a.id,c.id,false,netAll());if(s&&s.length>3&&new Set(s.map(x=>x.e.t)).size>1)return[a.id,c.id,c.name,c.src[0].t]}return null})()"); check('there are ways through several datasets',bool(pair),pair)
    ev("showRoute(%s)"%json.dumps(pair[0])); pg.fill('#r_b_t',pair[2]); pg.locator('#r_b_w button[data-v=%s]'%json.dumps(pair[1])).click()
    r=pg.inner_text('#route'); check('a target in another dataset can be chosen',pair[2] in r and 'datasets' in r and pg.locator('.rt0.far').count()>0,r[:120])
    pg.locator('.rt0.far').last.click(); check('its last station opens in its dataset',ev("curTitle")==pair[3]); pg.go_back(); pg.wait_for_timeout(300); check('back shows the way again',ev("curTitle")==S and pg.locator('#route').count()==1)
    check('a way inside the dataset is preferred',ev("(()=>{showRoute('optic_nerve','visual_cortex');return document.querySelectorAll('.rt0.far').length})()")==0)
    # ---- essentials
    for d in ALL:
        n=ev("t=>coreOf(lib[t].data).size",d['meta']['title']); 
        if not min(40,len(d['nodes'])//3)<=n<=80: check('size of the essentials '+d['meta']['title'],False,n)
    op('Human Cardiovascular System'); names=ev("coreIds().map(i=>N[i].name)"); check('essentials hold the central structures',all(any(x in y for y in names) for x in ('Heart','Left ventricle','Aortic valve','Blood pressure','Haemoglobin')))
    ev("learnMode='mix';cardScope='all';showToday()"); a=ev("deckInfo(curTitle).total"); pg.click('[data-act=corescope]'); c=ev("deckInfo(curTitle).total"); check('Today switches to the essentials',40<=c<a/2 and 'essentials' in pg.inner_text('.deck') and 'cards left' in pg.inner_text('#detail'),(a,c))
    check('Today counts what Learn offers',ev("cardList('core').length")==c)
    pg.locator('.deck [data-learn]').first.click(); check('Learn uses them',ev("ls.queue.length")==20 and ev("ls.queue.every(c=>c.kind==='n'?coreOf(data).has(c.id):coreOf(data).has(E[c.id].from)&&coreOf(data).has(E[c.id].to))") and pg.input_value('#lscope')=='core')
    ev("showPractice()"); ev("newTest(10)"); check('test uses them',ev("newTest(20).qs.every(x=>coreOf(data).has(x.id))"))
    pg.evaluate("showQuiz()"); pg.select_option('#qscope','core'); check('quiz offers them',ev("curScope()")=='core' and ev("Array.from({length:30},pickQ).every(q=>coreOf(data).has(q.id))"))
    ev("showProgress()"); check('progress says how long it takes','you will have seen everything in' in pg.inner_text('#detail') and 'essentials in' in pg.inner_text('#detail'))
    ev("showToday()"); pg.click('[data-act=corescope]'); check('and back to everything',ev("cardScope")=='all' and ev("deckInfo(curTitle).total")==a)
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390); check('no JS errors',not je,je[:3]); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
