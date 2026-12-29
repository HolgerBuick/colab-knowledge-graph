"""Dataset updates that keep own work, undo, search (other names, US spelling, other datasets), automatic folder backup,
practice counting for the daily goal. Run: python3 tests/test_update_search.py"""
import hashlib, json, threading, http.server, functools, copy
from finder import find, FIELD, LIST, HIT
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def N_(i,name,parent,fn,**k): return dict(id=i,name=name,parent=parent,etymology='',function=fn,images=[],**k)
V1={'meta':{'title':'Mini','language':'English'},'nodes':[N_('a','Alpha','','Old text of alpha.'),N_('b','Beta','a','Old text of beta.'),N_('c','Gamma','a','Old text of gamma.'),N_('d','Delta','a','Old text of delta.'),N_('g','Gone','a','Dropped in the new version.')],
 'edges':[{'id':'e1','from':'b','to':'c','name':'Beta to gamma','etymology':'','function':'Old way.'},{'id':'e2','from':'c','to':'d','name':'Gamma to delta','etymology':'','function':'Second.'}]}
V2=copy.deepcopy(V1); V2['nodes']=[n for n in V2['nodes'] if n['id']!='g']
for n in V2['nodes']: n['function']=n['function'].replace('Old','New')
V2['nodes'].append(N_('n','Newcomer','a','Only in the new version.'))
V2['edges']=[{'id':'e1','from':'n','to':'b','name':'Newcomer to beta','etymology':'','function':'Inserted first.'},{'id':'e2','from':'b','to':'c','name':'Beta to gamma','etymology':'','function':'New way.'},{'id':'e3','from':'c','to':'d','name':'Gamma to delta','etymology':'','function':'Second.'}]
SHA={i:hashlib.sha1(json.dumps(v).encode()).hexdigest()[:12] for i,v in ((1,V1),(2,V2))}
state={'v':1}
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=str(APP.parent),**k)
    def log_message(s,*a): pass
    def do_GET(s):
        path=s.path.split('?')[0]; body=None
        if path=='/buecher/index.json': body={'version':1,'datasets':[{'title':'Mini','file':'mini.json','structures':5,'connections':2,'sha1':SHA[state['v']]}]}
        if path=='/buecher/mini.json': body=V1 if state['v']==1 else V2
        if body is None: return super().do_GET()
        b=json.dumps(body).encode(); s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/learning-app/index.html'%srv.server_address[1]
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    ev=pg.evaluate
    def boot(): pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    pg.goto(URL); boot(); ev("localStorage.setItem('wg_autoupd','0');autoUpd=false")   # here the updates by button; by themselves: test_get_all.py
    ev("openCatalog()"); pg.click('[data-cadd="0"]'); pg.wait_for_function("curTitle==='Mini'"); pg.wait_for_timeout(400)
    check('catalog dataset remembers its version',ev("lib.Mini.src.sha==='"+SHA[1]+"'&&Object.keys(lib.Mini.src.base).length===7"))
    # own work: edited text, note + picture, own structure, deleted structure, progress on both connections
    ev("""N.b.function='My own beta text.';N.c.note='remember me';N.c.images=[{url:'https://x.test/c.png',caption:'mine'}];
      data.nodes.push({id:'mine',name:'My node',parent:'a',etymology:'',function:'own',note:'',images:[]});data.nodes=data.nodes.filter(n=>n.id!=='d');data.edges=data.edges.filter(e=>e.id!=='e2');
      index();persist();P().cards['e:e1']={st:'review',ivl:9,ease:2.5,step:0,due:1,lapses:0,seen:3};saveProg()""")
    ev("kvGet('last')")
    check('version survives own edits',ev("lib.Mini.src.sha")==SHA[1])
    pg.reload(); boot(); pg.wait_for_timeout(300)
    check('same version: no update notice',pg.inner_text('#updn').strip()=='')
    state['v']=2; pg.reload(); boot(); pg.wait_for_function("document.querySelector('#updn').textContent.includes('1 dataset update')")
    check('Today announces the update',True)
    pg.click('#updn [data-m=cat]'); pg.wait_for_selector('[data-cupd="0"]'); pg.click('[data-cupd="0"]'); pg.wait_for_selector('#catList .fdb.ok')
    msg=pg.inner_text('#catList .fdb.ok'); print(msg)
    check('update: new texts arrive',ev("N.a.function")=='New text of alpha.' and ev("N.c.function")=='New text of gamma.')
    check('update: own text, note and picture stay',ev("N.b.function")=='My own beta text.' and ev("N.c.note")=='remember me' and ev("N.c.images.length")==1)
    check('update: own structure stays, deleted one stays away, dropped one goes, new one comes',ev("[!!N.mine,!!N.d,!!N.g,!!N.n]")==[True,False,False,True])
    check('update: connection keeps its id, so its card progress still belongs to it',ev("E.e1.name")=='Beta to gamma' and ev("E.e1.function")=='New way.' and ev("new Set(data.edges.map(e=>e.id)).size===data.edges.length"))
    check('update: no backup copy clutters the library, notice is gone',ev("Object.keys(lib)")==['Mini'] and pg.inner_text('#updn').strip()=='' and pg.locator('[data-cupd]').count()==0)
    ev("dlg.cat.close()"); pg.wait_for_timeout(500); pg.reload(); boot()
    check('update is saved',ev("N.a.function")=='New text of alpha.' and ev("lib.Mini.src.sha")==SHA[2])
    ev("openCatalog()"); pg.click('[data-lundo]'); pg.wait_for_timeout(200); pg.click('dialog[open] >> text="Go back"'); pg.wait_for_function("N.a.function==='Old text of alpha.'")
    check('undo brings the earlier version back',ev("!!N.g&&N.b.function==='My own beta text.'") and ev("!lib.Mini.old"))
    pg.wait_for_timeout(300); ev("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(500)
    # a copy from before this feature has no version: texts are renewed, own entries stay
    r=ev("([o,n])=>{const r=mergeUpdate(o,null,n);return [r.data.nodes.map(x=>x.id).sort(),r.data.nodes.find(x=>x.id==='c').note,r.data.nodes.find(x=>x.id==='a').function]}",[dict(V1,nodes=[dict(n,note='note' if n['id']=='c' else '') for n in V1['nodes']]+[N_('mine','Own','a','x')]),V2])
    check('older copy without version: own entry and note kept, texts new',r==[['a','b','c','d','g','mine','n'],'note','New text of alpha.'],r)
    # --- search with the real datasets
    for f in ('skeletal-system','cardiovascular-system'):
        ev("async f=>{const d=await (await fetch('../buecher/'+f+'.json')).json();await addDataset(d)}",f)
    ev("load(clone(lib['Human Cardiovascular System'].data),true,true)")
    top=lambda s:ev("s=>{const h=searchAll(s)[0];return h?(h.n||h.e).name:null}",s)
    check('search: everyday and other names',top('red blood cells')=='Erythrocytes (red blood cells)' and top('LAD')=='Left anterior descending artery' and top('vasopressin')=='Antidiuretic hormone (vasopressin)' and top('sinus node')=='Sinoatrial (SA) node',[top('LAD'),top('sinus node')])
    check('search: US spelling',top('hemoglobin')=='Haemoglobin' and top('celiac trunk')=='Coeliac trunk' and top('purkinje fibers')=='Purkinje fibres' and top('hemog')=='Haemoglobin',[top('hemoglobin'),top('celiac trunk'),top('purkinje fibers')])
    check('search: prefix while typing',top('purkinje fibr')=='Purkinje fibres' and top('left ventr')=='Left ventricle')
    find(pg,'heart attack'); pg.wait_for_function("document.querySelector('.hb-funde').innerText.includes('Similar')"); t=pg.inner_text(LIST)
    check('search: no full match offers similar names','Nothing found. Similar:' in t and 'Heart' in t,t[:80])
    find(pg,'shin bone'); hit=pg.locator(HIT,has_text='Tibia').first; check('search: other datasets','Human Skeletal System' in hit.inner_text(),hit.inner_text())
    hit.click(); pg.wait_for_function("selId==='tibia'"); check('search: opens the other dataset at the structure',ev("curTitle")=='Human Skeletal System' and pg.inner_text('#detail h2').startswith('Tibia') and 'Also called: shin bone' in pg.inner_text('#detail'))
    ms=ev("(()=>{const t=performance.now();for(const s of ['hae','ven','bone','nerve'])for(let i=0;i<5;i++)searchAll(s);return (performance.now()-t)/20})()"); check('search stays fast',ms<60,round(ms,1))
    ty=lambda a,i:ev("([a,i])=>typedOk(a,N[i].name,synOf(N[i]))",[a,i])
    check('typed answers accept other names',ty('shin bone','tibia') and ty('Kneecap','patella') and ty('growth plate','epiphyseal_plate') and not ty('kneecap','tibia') and not ty('acl','pcl'))
    check('typed answers accept US spelling',ev("typedOk('hemostasis','Haemostasis')&&typedOk('purkinje fibers','Purkinje fibres')&&!typedOk('vein','Vena')"))
    # edit form keeps and changes other names
    ev("editNode(N.tibia)"); check('edit form shows other names',pg.input_value('#f_syn')=='shin bone; shinbone'); pg.fill('#f_syn','shank bone ; '); pg.click('[data-act=save-n]'); check('edit form saves other names',ev("N.tibia.synonyms")==['shank bone'])
    # --- learn tab, connection card, daily goal
    ev("showQuiz()"); check('quiz belongs to the Learn tab',ev("document.querySelector('.tabs button.on').dataset.tab")=='l')
    c0=ev("todayCount()"); pg.click('.qo'); check('a quiz answer counts for today',ev("todayCount()")==c0+1)
    ev("showPractice('match')"); ev("pg_.ids.slice(0,2).forEach(i=>{document.querySelector(`[data-side=l][data-id=\"${i}\"]`).click();document.querySelector(`[data-side=r][data-id=\"${i}\"]`).click()})"); check('matched pairs count for today',ev("todayCount()")==c0+3)
    check('connection card asks where it leads','where does it lead' in ev("cardFront({kind:'e',id:data.edges[0].id})"))
    # --- automatic backup into the chosen folder
    ls="(async()=>{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('sd',{create:true}),o={};for await(const [n,h] of d.entries())o[n]=(await h.getFile()).size;return o})()"
    check('no folder: no automatic backup',ev("autoBackup()")==False)
    ev("(async()=>{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('sd',{create:true});for(const [n,s] of [['study-backup-auto-2020-01-01.json',9000000],['study-backup-auto-2020-01-02.json',5],['study-backup-auto-2020-01-03.json',5],['study-backup-auto-2020-01-04.json',5],['holiday.txt',5]]){const w=await (await d.getFileHandle(n,{create:true})).createWritable();await w.write('x'.repeat(s));await w.close()}IMG.dir=d;IMG.mode='dir';IMG.need=false})()")
    check('automatic backup runs',ev("autoBackup()")==True); f=ev(ls); today=ev("todayStr()")
    check('automatic backup: newest three, the largest and foreign files stay',sorted(f)==sorted(['holiday.txt','study-backup-auto-2020-01-01.json','study-backup-auto-2020-01-03.json','study-backup-auto-2020-01-04.json','study-backup-auto-%s.json'%today]),f)
    ok=ev("(async()=>{const d=IMG.dir,j=JSON.parse(await (await (await d.getFileHandle('study-backup-auto-'+todayStr()+'.json')).getFile()).text());return j.type==='wg-backup'&&!!j.own&&j.have.length+Object.keys(j.own).filter(k=>k.startsWith('d|')).length===3})()")
    check('automatic backup is a complete backup file',ok)
    check('no JS errors',not je,je); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
