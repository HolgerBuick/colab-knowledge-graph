"""Phase 1 tests: open references, data check, storage (IndexedDB, migration, failure warning,
fallback), progress export/import, backup reminder. Run: python3 tests/test_phase1.py"""
import json
from playwright.sync_api import sync_playwright
from pathlib import Path
URL=(Path(__file__).resolve().parent.parent/'index.html').as_uri()
errs=[]
FIXTURE=(Path(__file__).resolve().parent/'fixtures'/'brain_example.json').read_text(encoding='utf-8')
def fixture(pg):
    """The small 11-card test graph (the app itself starts empty until a dataset is imported)."""
    pg.evaluate("load(JSON.parse(%s))"%json.dumps(FIXTURE))
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def kv(pg,key): return pg.evaluate('kvGet(%s)'%json.dumps(key))
def ready(pg): pg.wait_for_selector('html[data-ready]')
def fresh(b,**kw):
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True,**kw)
    pg=ctx.new_page(); logs=[]
    pg.on('pageerror',lambda e:logs.append('pageerror: '+str(e)))
    return ctx,pg,logs

# a dataset that points to structures outside the file (as a multi-file topic would)
PART={"meta":{"title":"Nerves – Part A"},
 "nodes":[{"id":"n1","name":"Vagus nerve","function":"Parasympathetic supply","parent":"outside_skull"},
          {"id":"n2","name":"Facial nerve","function":"Face muscles","parent":None}],
 "edges":[{"id":"e1","from":"n1","to":"heart_ext","name":"slows","label":"slows"},
          {"id":"e2","from":"n2","to":"n1","name":"near","label":"near"},
          {"id":"e3","from":"","to":"n1","name":"broken"}]}

with sync_playwright() as pw:
    b=pw.chromium.launch()

    # ---- 1. open references are kept, shown safely, reported
    ctx,pg,logs=fresh(b); pg.goto(URL); ready(pg)
    pg.evaluate("load(JSON.parse(%s))"%json.dumps(json.dumps(PART)))
    d=pg.evaluate("({n:data.nodes.length,e:data.edges.map(e=>e.id),p:N.n1.parent})")
    check('dangling edge to unknown node is kept',d['e']==['e1','e2'],d)
    check('unknown parent is kept',d['p']=='outside_skull',d)
    check('edge without an end is skipped and reported',any('without a start or an end' in t for t in pg.evaluate('dataIssues()')))
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=chk]')
    ct=pg.inner_text('#chkBody')
    check('data check lists the open parent',"outside_skull" in ct and 'not loaded' in ct,ct[:200])
    check('data check lists the open connection','heart_ext' in ct or 'point to structures' in ct,ct[:300])
    pg.click('#dChk [data-close]')
    pg.click('[data-tab=o]')
    check('tree shows nodes with unknown parent at top level',pg.evaluate("[...document.querySelectorAll('#tree .tr')].length")>=2)
    pg.click('#tree [data-go=n1]')
    dt=pg.inner_text('#detail')
    check('detail shows "not loaded" instead of crashing','not loaded' in dt,dt.replace('\n',' | ')[:200])
    pg.click('.dsec.ed>summary'); pg.click('[data-act=edit-n]')
    opts=[pg.input_value('#f_par_t')]
    check('edit form offers the open parent',any('outside_skull' in o and 'not loaded' in o for o in opts),opts)
    pg.click('[data-act=save-n]')
    check('saving a node keeps the open parent',pg.evaluate("N.n1.parent")=='outside_skull',pg.evaluate("N.n1.parent"))
    # flashcards must not crash with open references
    pg.evaluate('showCards()')
    n=0
    while pg.query_selector('[data-act=cflip]') and n<30:
        pg.click('[data-act=cflip]'); pg.click('[data-crate="3"]'); n+=1
    check('flashcards run through with open references',pg.query_selector('[data-act=crestart]') is not None,n)
    exported=pg.evaluate("JSON.stringify(data)")
    check('export keeps the open connection','heart_ext' in exported)
    check('no JS errors (open references)',not logs,logs); ctx.close()

    # ---- 2. storage failure is visible
    ctx,pg,logs=fresh(b); pg.goto(URL); ready(pg)
    check('no warning at start',not pg.is_visible('#warn'))
    check('fresh start shows the empty state',pg.inner_text('#title')=='Study app' and 'Welcome' in pg.inner_text('#tree'))
    fixture(pg)
    check('test graph starts without a notice toast',"Loaded with" not in pg.evaluate("document.body.innerText"))
    check('test graph has no data-check findings',pg.evaluate('dataIssues(false).length')==0,pg.evaluate('dataIssues(false)'))
    pg.evaluate("(()=>{IDBObjectStore.prototype.put=function(){throw new DOMException('quota','QuotaExceededError')}})()")
    pg.evaluate("persist()")
    pg.wait_for_selector('#warn:not([hidden])',timeout=3000)
    wt=pg.inner_text('#warnTx')
    check('failed save shows a warning with the way out','could not be saved' in wt and 'Export' in wt,wt)
    check('no JS errors (failed save)',not logs,logs); ctx.close()

    # ---- 3. migration from the earlier localStorage version
    legacy={"Old Graph":{"saved":1,"data":{"meta":{"title":"Old Graph"},"nodes":[{"id":"a","name":"Alpha","function":"first"},{"id":"b","name":"Beta","function":"second","parent":"a"}],"edges":[]}}}
    lprog={"Old Graph":{"cards":{"n:a":{"b":3,"due":9999999999999,"seen":4}},"quiz":{"right":2,"total":3}}}
    ctx,pg,logs=fresh(b)
    ctx.add_init_script("""if(!localStorage.getItem('seeded')){localStorage.setItem('seeded','1');
      localStorage.setItem('wg_lib',%s);localStorage.setItem('wg_prog',%s);localStorage.setItem('wg_last','Old Graph')}"""%(json.dumps(json.dumps(legacy)),json.dumps(json.dumps(lprog))))
    pg.goto(URL); ready(pg)
    check('legacy graph is opened',pg.inner_text('#title')=='Old Graph',pg.inner_text('#title'))
    check('legacy progress arrives in the new store',(kv(pg,'prog') or {}).get('Old Graph',{}).get('cards',{}).get('n:a',{}).get('b')==3)
    check('legacy graph arrives in the new store',(kv(pg,'g:Old Graph') or {}).get('data',{}).get('nodes',[{}])[0].get('name')=='Alpha')
    check('old copy in localStorage is left untouched',pg.evaluate("!!localStorage.getItem('wg_lib')"))
    check('migration marked done',kv(pg,'migrated')==1)
    pg.evaluate("data.nodes[0].function='changed';persist()"); kv(pg,'last')
    pg.reload(); ready(pg)
    check('after reload the new store wins (edit kept, not re-imported)',pg.evaluate("N.a.function")=='changed',pg.evaluate("N.a.function"))
    check('no JS errors (migration)',not logs,logs); ctx.close()

    # ---- 4. progress export / import round trip and merge rule
    ctx,pg,logs=fresh(b); pg.goto(URL); ready(pg); fixture(pg)
    pg.evaluate('showCards()'); n=0
    while pg.query_selector('[data-act=cflip]') and n<60:
        pg.click('[data-act=cflip]'); pg.click('[data-crate="3"]'); n+=1
    txt=pg.evaluate("progressText()")
    j=json.loads(txt)
    check('progress file has type, version and cards',j['type']=='wg-progress' and j['version']==1 and len(j['progress']['Brain – Example']['cards'])==11)
    pg.click('[data-tab=l]'); pg.click('#detail [data-m=prog]'); pg.click('[data-act=preset]'); pg.click('#askYes')
    check('after reset no cards are saved',pg.evaluate("Object.keys((prog['Brain – Example']||{cards:{}}).cards).length")==0)
    pg.click('[data-act=pimp]'); pg.fill('#ppaste',txt); pg.click('#bPImp')
    check('import restores the 11 cards',pg.evaluate("Object.keys(prog['Brain – Example'].cards).length")==11)
    check('import persisted',len(((kv(pg,'prog') or {}).get('Brain – Example') or {}).get('cards',{}))==11)
    # merge: a file with a lower "seen" count must not overwrite newer local data
    old=json.loads(txt)
    k=next(iter(old['progress']['Brain – Example']['cards']))
    old['progress']['Brain – Example']['cards'][k]={'b':1,'due':1,'seen':0}
    pg.evaluate("prog['Brain – Example'].cards[%s].seen=5"%json.dumps(k))
    pg.evaluate("mergeProgress(JSON.parse(%s))"%json.dumps(json.dumps(old)))
    c=pg.evaluate("prog['Brain – Example'].cards[%s]"%json.dumps(k))
    check('merge keeps the entry with more reviews',c['seen']==5 and c['b']!=1,c)
    pg.click('[data-act=pimp]'); pg.fill('#ppaste','{"hello":1}'); pg.click('#bPImp')
    check('wrong file is rejected with a message','not a progress file' in pg.inner_text('#perr').lower(),pg.inner_text('#perr'))
    pg.fill('#ppaste','not json'); pg.click('#bPImp')
    check('garbage is rejected with a plain message',pg.inner_text('#perr')=='Could not import: the text is not a valid progress file.',pg.inner_text('#perr'))
    check('no JS errors (progress)',not logs,logs); ctx.close()

    # ---- 5. backup reminder
    ctx,pg,logs=fresh(b); pg.goto(URL); ready(pg)
    check('no reminder for a fresh install',not pg.is_visible('#warn'))
    pg.evaluate("kvSet('firstUse',Date.now()-20*864e5)"); kv(pg,'last')
    fixture(pg); kv(pg,'last')
    pg.reload(); ready(pg)
    check('reminder after 14 days without export',pg.is_visible('#warn') and 'Backup tip' in pg.inner_text('#warnTx'),pg.inner_text('#warnTx'))
    pg.evaluate("markExport()"); kv(pg,'last')
    check('exporting clears the reminder',not pg.is_visible('#warn'))
    pg.reload(); ready(pg)
    check('and it stays away after reload',not pg.is_visible('#warn'))
    check('no JS errors (backup)',not logs,logs); ctx.close()

    # ---- 6. IndexedDB unavailable -> fallback + warning
    ctx,pg,logs=fresh(b)
    ctx.add_init_script("Object.defineProperty(window,'indexedDB',{value:undefined,configurable:true})")
    pg.goto(URL); ready(pg)
    check('fallback warns that main storage is blocked',pg.is_visible('#warn') and 'older' in pg.inner_text('#warnTx'),pg.inner_text('#warnTx'))
    fixture(pg)
    pg.evaluate("data.nodes[0].function='kept';persist()")
    lsl=pg.evaluate("JSON.parse(localStorage.getItem('wg_lib')||'{}')")
    check('edits still persist through the fallback',lsl.get('Brain – Example',{}).get('data',{}).get('nodes',[{}])[0].get('function')=='kept',list(lsl)[:2])
    check('no JS errors (fallback)',not logs,logs); ctx.close()

    b.close()
print('FAILED:',errs if errs else 'none')
