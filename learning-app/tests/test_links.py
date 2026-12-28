"""Links between the books of the shelf: the link list decides, not the name; connected entries on the page, on the map, on the way
and in the game "Order the path"; the check of the shelf reports what nobody has decided yet.
Run: python3 tests/test_links.py"""
import json, re, shutil, subprocess, sys, tempfile, threading, http.server, functools
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; SHELF=APP.parent/'buecher'; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' and not cond else ''))
    if not cond: errs.append(name)
# ---- the check of the shelf, on a copy
def bauen(d): r=subprocess.run([sys.executable,'-B',str(d/'bauen.py')],capture_output=True,text=True); return r.returncode,r.stdout+r.stderr
with tempfile.TemporaryDirectory() as t:
    c=Path(t)/'buecher'; shutil.copytree(SHELF,c); st=lambda d:{str(p.relative_to(d)):p.read_bytes() for p in d.rglob('*.json')}
    was=st(c); code,out=bauen(c); check('shelf: everything is decided',code==0 and 'Alles entschieden' in out,out[-300:]); check('shelf: the files are built from their sources',st(c)==was)
    f=c/'verknuepfungen/dasselbe.txt'; L=f.read_text(encoding='utf-8').splitlines(); k=next(i for i,l in enumerate(L) if l and l[0]!='#' and 'retina' in l); gone=L.pop(k); f.write_text('\n'.join(L)+'\n',encoding='utf-8')
    code,out=bauen(c); check('shelf: a name in two books that nobody decided is reported',code==1 and 'NOCH OFFEN' in out and 'retina' in out,out[-300:])
    L.insert(k,gone.replace('retina','retinaa',1)); f.write_text('\n'.join(L)+'\n',encoding='utf-8'); code,out=bauen(c); check('shelf: a link to nowhere is an error',code==1 and 'FEHLER' in out and 'retinaa' in out,out[-300:])
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800},service_workers='block').new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    pg.route('https://**',lambda r:r.abort()); go=lambda p='index.html':(pg.goto('http://127.0.0.1:%d/learning-app/'%srv.server_address[1]+p),pg.wait_for_selector('html[data-ready]'),pg.wait_for_function('catItems.length>0'))
    go(); T={e['file'][:-5]:e['title'] for e in json.loads((SHELF/'index.json').read_text(encoding='utf-8'))['datasets']}
    get=lambda *l:ev("async l=>{for(const t of l){const e=catItems.find(e=>e.title===t),j=parseDataset(await fetchDataset(e));j.meta.title=t;await addDataset(j,e.sha1)}await loadExtras()}",[T[x] for x in l])
    W1,W2,DIS,MUS,NER,HE='weltgeschichte-1347-1789','weltgeschichte-1900-1991','common-diseases','muscular-system','nervous-system','cardiovascular-system'
    get(W2); ev("t=>switchTo(t)",T[W2]); ev("selectNode('spanische-grippe')"); check('one book: nothing about other books',pg.locator('#rel').count()==0)
    get(DIS,W1,MUS,NER,HE); ev("selectNode('spanische-grippe')"); check('history and medicine: the other end is on the page',pg.locator('#rel .cgo').count()==1 and 'Influenza' in pg.inner_text('#rel') and 'influenza virus' in pg.inner_text('#rel'),pg.locator('#rel').all_inner_texts())
    pg.click('#rel .cgo'); check('a tap opens it in its book',ev("[curTitle,selId]")==[T[DIS],'influenza']); check('and it points back',pg.locator('#rel .cgo').count()==1 and '←' in pg.inner_text('#rel'))
    ev("showMap('influenza')"); far=ev("[...document.querySelectorAll('.mb.far')].map(b=>b.textContent)"); check('on the map too',any('Spanish' in x for x in far),far)
    i=ev("netAll().edges.find(e=>e.t===null&&e.to==='influenza').id"); ev("i=>{mapE=i;drawMap(true)}",i); check('the line is explained, without a page of its own',pg.locator('#mapinf .lk').count()==0 and len(pg.inner_text('#mapinf'))>60,pg.inner_text('#mapinf'))
    # ---- the name decides nothing between two books, but it does for the user's own dataset
    n=ev("[...lkDoc.titles.keys()].length"); check('the list knows every book',n==len(T))
    ev("t=>switchTo(t)",T[DIS]); two=ev("""()=>{const at=(b,i)=>lkDoc.titles[b]+'|'+i,G=netAll(),bad=[];for(const c of Object.values(G.N)){const s=c.src;if(s.length>1&&new Set(s.map(x=>lkGrp.get(x.t+'|'+x.id))).size!==1)bad.push(c.name)}return bad}"""); check('joined is only what the list joins',not two,two[:4])
    ev("d=>addDataset(d)",{'meta':{'title':'My notes'},'nodes':[{'id':'x','name':'Influenza','parent':None,'function':'own words'}],'edges':[]}); check('an own dataset is recognised by its names',ev("netAll().N.influenza.src.map(s=>s.t).includes('My notes')"))
    # ---- way and game through several books
    ev("t=>switchTo(t)",T[NER]); r=ev("routeOf('neuromuscular_junction',Object.values(netAll().N).find(c=>c.src.some(s=>s.id==='motor_end_plate')).id,false,netAll()).length"); check('a way leads over a link between books',r==1,r)
    P=ev("""()=>{cardScope='all';const o=[];for(let i=0;i<400;i++){const p=newPath();o.push(p)}return {far:o.filter(p=>p.ch.some(i=>p.at[i].in)).length,ok:o.every(p=>p.ch.length>2&&N[p.ch[0]]&&p.ch.every(i=>p.at[i].name)&&new Set(p.ch.map(i=>p.at[i].name)).size===p.ch.length&&p.es.every((e,k)=>e.from===p.ch[k]&&e.to===p.ch[k+1]))}}"""); check('the path game leads through other books and starts in the open one',P['far']>5 and P['ok'],P)
    ev("(()=>{do{showPractice('path')}while(!pg_.ch.some(i=>pg_.at[i].in))})()")
    for i in ev("pg_.ch"): pg.locator('[data-pg=p][data-id="%s"]'%i).click()
    check('it can be played to the end and names the other book',pg.locator('#detail .fdb.ok').count()==1 and any(x in pg.inner_text('#detail .fdb.ok') for x in ev("Object.values(pg_.at).map(x=>x.in).filter(Boolean)")),pg.inner_text('#detail')[-200:])
    check('"This dataset only" also holds for the game',ev("(()=>{mapX=false;const r=Array.from({length:60},newPath).every(p=>p.ch.every(i=>N[i]));mapX=true;return r})()"))
    # ---- kept on the device, German text in the German app
    ev("kvGet('last')"); pg.route('**/buecher/**',lambda r:r.abort()); pg.goto('about:blank'); pg.goto('http://127.0.0.1:%d/learning-app/index.html'%srv.server_address[1]); pg.wait_for_selector('html[data-ready]'); check('the list stays on the device',ev("lkDoc&&lkGrp.size>500")); pg.unroute('**/buecher/**')
    go('de.html'); pg.wait_for_function("lkDoc&&lkDoc.links.some(l=>l.name.includes('Virus'))"); check('German links in the German app',True)
    check('no JS errors',not je,je[:3]); b.close()
srv.shutdown(); print('FAILED:',errs or 'none'); raise SystemExit(1 if errs else 0)
