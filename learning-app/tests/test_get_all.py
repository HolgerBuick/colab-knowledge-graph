"""First start: all datasets with one tap; new datasets are offered; newer versions arrive by themselves without losing own work.
Run: python3 tests/test_get_all.py"""
import copy, functools, hashlib, http.server, json, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
CAT=json.loads((APP.parent/'buecher/index.json').read_text(encoding='utf-8')); CAT['datasets']=[d for d in CAT['datasets'] if d['subject']=='koerper']; ALL=[d['title'] for d in CAT['datasets']]
state={'body':{},'only':None,'fail':set()}   # changed dataset files, listed files, failing files
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=str(APP.parent),**k)
    def log_message(s,*a): pass
    def do_GET(s):
        f=s.path.split('?')[0].rsplit('/',1)[1]
        if f in state['fail']: return s.send_error(503)
        if not s.path.startswith('/buecher/'): return super().do_GET()
        if f=='index.json':
            c=copy.deepcopy(CAT); c['datasets']=[d for d in c['datasets'] if not state['only'] or d['title'] in state['only']]
            for d in c['datasets']:
                if d['file'] in state['body']: d['sha1']=hashlib.sha1(state['body'][d['file']]).hexdigest()[:12]
            b=json.dumps(c).encode()
        else: b=state.get('stale',{}).get(f) or state['body'].get(f) or (APP.parent/s.path.split('?')[0][1:]).read_bytes()
        s.send_response(200); s.send_header('Content-Type','application/json'); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/learning-app/index.html'%srv.server_address[1]
FILE={d['title']:d['file'] for d in CAT['datasets']}
def version(title,mark):
    d=json.loads((APP.parent/'buecher'/FILE[title]).read_text(encoding='utf-8'))
    for n in d['nodes']: n['function']=mark+' '+n['function']
    return json.dumps(d).encode()
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    def boot(): pg.goto(URL); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    HELD=ALL[-1]; state['only']=ALL[:-1]; broken=FILE[ALL[2]]; state['fail']={broken}
    # ---- first start
    boot(); pg.wait_for_function("document.querySelector('#welInfo').textContent.includes('datasets with')"); check('first start offers all datasets with size','%d datasets'%len(state['only']) in pg.inner_text('#welInfo') and 'MB' in pg.inner_text('#welInfo') and pg.locator('[data-getall]').first.is_visible(),pg.inner_text('#welInfo'))
    pg.click('#welInfo [data-getall]'); pg.wait_for_function("Object.keys(lib).length===%d&&!getting"%(len(ALL)-2),timeout=60000); pg.wait_for_timeout(300)
    check('one tap loads them and opens Today',ev("curView.k")=='t' and bool(ev("curTitle")) and 'Today' in pg.inner_text('#detail')); check('a failed one is named, the others stay',ALL[2] in pg.inner_text('#detail') and 'Not loaded' in pg.inner_text('#detail'))
    state['fail']=set(); ev("openCatalog()"); pg.wait_for_selector('#catList .li'); check('the catalog can fetch the missing one',pg.locator('#catList [data-cadd]').count()==1)
    pg.click('#catList [data-cadd]'); pg.wait_for_function("Object.keys(lib).length===%d"%(len(ALL)-1)); ev("kvGet('last')"); pg.wait_for_timeout(500)
    boot(); pg.wait_for_timeout(500); check('everything is still there after a restart, nothing to announce',ev("Object.keys(lib).length")==len(ALL)-1 and pg.inner_text('#updn').strip()=='' and not pg.is_visible('#news'))
    # ---- a deleted dataset is not pushed again, a new one is offered
    gone=ALL[1]; ev("async t=>{delete lib[t];await kvDel('g:'+t)}",gone); state['only']=None
    boot(); pg.wait_for_selector('#news'); s=pg.inner_text('#news'); short=lambda t:t.replace('Human ','').replace(' System','')
    check('a new dataset is offered, a deleted one is not','1 new dataset' in s and short(HELD) in s and short(gone) not in s,s)
    pg.click('#newsX'); pg.wait_for_timeout(200); check('✕ hides the offer',not pg.is_visible('#news')); boot(); pg.wait_for_timeout(500); check('also after a restart',not pg.is_visible('#news'))
    ev("openCatalog()"); pg.wait_for_selector('#catList [data-getall]'); pg.click('#catList [data-getall]'); pg.wait_for_function("Object.keys(lib).length===%d&&!getting"%len(ALL)); check('"Get all" in the catalog completes the library',True); pg.wait_for_timeout(500)
    # ---- updates by themselves
    A=ev("curTitle"); B=next(t for t in ALL if t!=A)
    ev("()=>{const n=data.nodes[1];n.function='My own text';n.note='mine';persist();P().cards['n:'+n.id]={st:'review',ivl:9,ease:2.5,step:0,due:Date.now()+9e8,lapses:0,seen:3};saveProg()}"); ev("kvGet('last')"); pg.wait_for_timeout(300)
    for t in (A,B): state['body'][FILE[t]]=version(t,'Better:')
    state['stale']={FILE[B]:(APP.parent/'buecher'/FILE[B]).read_bytes()}   # list is new, file still the old copy
    boot(); pg.wait_for_function("document.querySelector('#updn').textContent.includes('Improved texts loaded')&&!autoBusy")
    check('newer version arrives without a tap',ev("data.nodes[0].function").startswith('Better:') and ev("curTitle")==A and ev("curView.k")=='t')
    check('own text, note and progress stay',ev("data.nodes[1].function+data.nodes[1].note")=='My own textmine' and ev("P().cards['n:'+data.nodes[1].id].ivl")==9)
    check('an old copy of a file does not count as the new version',not ev("t=>lib[t].data.nodes[0].function",B).startswith('Better:') and '1 dataset update' in pg.inner_text('#news')); pg.click('[data-updok]'); check('the message can be closed','Improved' not in pg.inner_text('#updn'))
    state['stale']={}; boot(); pg.wait_for_function("t=>lib[t].data.nodes[0].function.startsWith('Better:')&&!autoBusy",arg=B); check('it arrives as soon as the file is there',True)
    ev("()=>{undoUpdate(%s)}"%json.dumps(B)); pg.click('dialog[open] >> text="Go back"'); pg.wait_for_function("t=>!lib[t].data.nodes[0].function.startsWith('Better:')",arg=B); ev("kvGet('last')"); pg.wait_for_timeout(500)
    boot(); pg.wait_for_timeout(800); check('after going back the update is not repeated by itself',not ev("t=>lib[t].data.nodes[0].function",B).startswith('Better:'))
    # ---- not while learning, and it can be switched off
    state['body'][FILE[A]]=version(A,'Third:'); ev("curTitle"); boot(); ev("()=>{showLearn()}"); pg.wait_for_timeout(800); busy=ev("autoUpdate().then(()=>data.nodes[0].function)"); check('texts are not exchanged in the middle of learning',not busy.startswith('Third:') or ev("updDone.length")==1,busy[:30])
    state['body'][FILE[A]]=version(A,'Fourth:'); ev("()=>{showToday();return openCatalog()}"); pg.wait_for_selector('#autoUpd'); pg.uncheck('#autoUpd'); pg.wait_for_timeout(300); boot(); pg.wait_for_timeout(800)
    check('switched off: only a notice',not ev("data.nodes[0].function").startswith('Fourth:') and 'dataset update' in pg.inner_text('#news'))
    pg.click('#newsGo'); pg.wait_for_function("data.nodes[0].function.startsWith('Fourth:')&&!newsBusy"); check('one tap on the line brings the new texts',not pg.is_visible('#news'))
    state['body'][FILE[A]]=version(A,'Fifth:'); ev("lookedAt=0;document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_selector('#news'); check('coming back to the open app finds them too','1 dataset update' in pg.inner_text('#news')); state['body'][FILE[A]]=version(A,'Fourth:'); pg.click('#newsX')
    ev("openCatalog()"); pg.wait_for_selector('#autoUpd'); pg.check('#autoUpd'); pg.wait_for_function("data.nodes[0].function.startsWith('Fourth:')"); check('switched on again: arrives at once',True)
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390); check('no JS errors',not je,je[:3]); ctx.close()
    # ---- without internet
    state['fail']={'index.json'}; ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page(); ev=pg.evaluate; boot(); pg.click('#welInfo [data-getall]'); pg.wait_for_function("document.querySelector('#welMsg').textContent.includes('Could not load the catalog')"); check('failure is explained and can be repeated',pg.locator('[data-getall]').is_enabled())
    state['fail']=set(); pg.click('#welInfo [data-getall]'); pg.wait_for_function("Object.keys(lib).length===%d&&!getting"%len(ALL),timeout=60000); check('the second try works',True)
    # ---- the medical cases belong to the datasets of this app: whoever only learns something else does not see them
    ctx.close(); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page(); ev=pg.evaluate; boot(); pg.wait_for_function("catItems.length>0"); tile=lambda:(ev("showPractice()"),pg.locator('[data-m="cases"]').count())[1]
    ev("d=>addDataset(d)",{'meta':{'title':'My knots'},'nodes':[{'id':'k','name':'Knot','parent':None,'function':'x'}],'edges':[]}); ev("switchTo('My knots')"); pg.wait_for_function("curTitle==='My knots'"); check('own topic only: no medical cases',tile()==0)
    ev("d=>addDataset(d)",json.loads((APP.parent/'buecher'/FILE[ALL[0]]).read_text(encoding='utf-8'))); check('with a dataset of the body they are there',tile()==1); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
