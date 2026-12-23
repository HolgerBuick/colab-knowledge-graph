"""Changing the language on a slow phone: progress is visible, all files load at the same time, leaving Today does not stop it,
changing back needs no internet, a failure is shown and can be repeated. Run: python3 tests/test_language_switch.py"""
import http.server, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
S={'slow':0,'fail':False,'hits':0}
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=str(APP),**k)
    def log_message(s,*a): pass
    def do_GET(s):
        if '/datasets/' in s.path:
            S['hits']+=1; time.sleep(S['slow'])
            if S['fail'] and '/de/' in s.path: s.send_error(503); return
        super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); URL='http://127.0.0.1:%d/'%srv.server_address[1]
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},locale='de-DE'); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    n=lambda L:ev("L=>Object.values(lib).filter(x=>x.data.meta.language===L).length",L)
    def allin(L,ms=30000): pg.wait_for_function("L=>Object.values(lib).every(x=>x.data.meta.language===L)&&!autoBusy&&!langSt",arg=L,timeout=ms)
    def turn(l):
        t=time.time(); ev("l=>setLang(l)",l); pg.wait_for_url('**/'+('de.html' if l=='de' else 'index.html')); pg.wait_for_selector('html[data-ready]'); return t
    pg.goto(URL+'index.html'); pg.wait_for_selector('html[data-ready]'); pg.wait_for_function("catItems.length>0"); ev("getAll()"); pg.wait_for_function("Object.keys(lib).length===12&&!getting",timeout=60000)
    ev("navigator.serviceWorker.ready.then(()=>1)")
    # server refuses the German files: said openly, no endless loop, button repeats
    S['fail']=True; turn('de'); pg.wait_for_selector('[data-langretry]'); h=S['hits']; pg.wait_for_timeout(1500)
    check('a failure is shown and not repeated without end',S['hits']==h and n('English')==12,S['hits']-h)
    # slow line
    S['fail']=False; S['slow']=1.0; t=time.time(); pg.click('[data-langretry]'); pg.wait_for_selector('[data-langst] .bar'); check('progress is visible at once',time.time()-t<1,pg.inner_text('[data-langst]')[:60])
    check('names of the datasets are German at once','Nervensystem' in pg.inner_text('#detail'))
    ev("goTab('o');pushView({k:'o'})"); allin('Deutsch'); d=time.time()-t; check('12 files load at the same time, also away from Today',d<7,round(d,1))
    check('open dataset and outline are German, view stays',ev("curView.k")=='o' and ev("data.meta.language")=='Deutsch' and 'system' in pg.inner_text('#title').lower(),pg.inner_text('#title'))
    ev("kvGet('last')"); pg.wait_for_timeout(500)
    # back without internet
    ctx.set_offline(True); t=turn('en'); allin('English'); d=time.time()-t; check('changing back works offline and fast',d<4,round(d,1))
    check('English names','Nervous' in ev("dsN('Human Nervous System')") and n('English')==12)
    # while a session is open the open dataset waits, the others change; Today finishes it
    ctx.set_offline(False); S['slow']=0; turn('de'); ev("showLearn()"); pg.wait_for_function("Object.values(lib).filter(x=>x.data.meta.language==='Deutsch').length>=11&&!autoBusy"); pg.wait_for_timeout(500)
    ev("showToday()"); allin('Deutsch'); check('Today finishes the change after learning',n('Deutsch')==12)
    check('no box left',pg.locator('[data-langst]').count()==0 and pg.locator('#updn [data-m=cat]').count()==0)
    check('no script errors',not je,je[:3]); b.close()
print('\nFAILED:',errs or 'none')
