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
    def __init__(s,*a,**k): super().__init__(*a,directory=str(APP.parent),**k)
    def log_message(s,*a): pass
    def do_GET(s):
        if '/buecher/' in s.path:
            S['hits']+=1; time.sleep(S['slow'])
            if S['fail'] and '/de/' in s.path: s.send_error(503); return
        super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); URL='http://127.0.0.1:%d/learning-app/'%srv.server_address[1]
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},locale='de-DE'); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    n=lambda L:ev("L=>Object.values(lib).filter(x=>x.data.meta.language===L).length",L)
    def allin(L,ms=30000): pg.wait_for_function("L=>Object.values(lib).every(x=>x.data.meta.language===L)&&!autoBusy&&!langSt",arg=L,timeout=ms)
    def turn(l):
        t=time.time(); ev("l=>{setTimeout(()=>setLang(l))}",l); pg.wait_for_url('**/'+('de.html' if l=='de' else 'index.html')); pg.wait_for_selector('html[data-ready]'); return t
    pg.goto(URL+'index.html'); pg.wait_for_selector('html[data-ready]'); pg.wait_for_function("catItems.length>0"); ev("getAll()"); pg.wait_for_function("Object.keys(lib).length===19&&!getting",timeout=60000)
    ev("navigator.serviceWorker.ready.then(()=>1)")
    # server refuses the German files: said openly, no endless loop, button repeats
    S['fail']=True; turn('de'); pg.wait_for_selector('[data-langretry]'); pg.wait_for_timeout(1500); h=S['hits']; pg.wait_for_timeout(2000)
    check('a failure is shown and not repeated without end',S['hits']==h and n('English')==19,S['hits']-h)
    # slow line
    S['fail']=False; S['slow']=1.0; t=time.time(); pg.click('[data-langretry]'); pg.wait_for_selector('[data-langst] .bar'); check('progress is visible at once',time.time()-t<1,pg.inner_text('[data-langst]')[:60])
    check('names of the datasets are German at once','Nervensystem' in pg.inner_text('#detail'))
    ev("goTab('o');pushView({k:'o'})"); allin('Deutsch'); d=time.time()-t; check('14 files load at the same time, also away from Today',d<7,round(d,1))
    check('open dataset and outline are German, view stays',ev("curView.k")=='o' and ev("data.meta.language")=='Deutsch' and 'system' in pg.inner_text('#title').lower(),pg.inner_text('#title'))
    ev("kvGet('last')"); pg.wait_for_timeout(500)
    # back without internet
    ctx.set_offline(True); t=turn('en'); allin('English'); d=time.time()-t; check('changing back works offline and fast',d<4,round(d,1))
    check('English names','Nervous' in ev("dsN('Human Nervous System')") and n('English')==19)
    # while a session is open the open dataset waits, the others change; Today finishes it
    ctx.set_offline(False); S['slow']=0; turn('de'); ev("showLearn()"); pg.wait_for_function("Object.values(lib).filter(x=>x.data.meta.language==='Deutsch').length>=13&&!autoBusy"); pg.wait_for_timeout(500)
    ev("showToday()"); allin('Deutsch'); check('Today finishes the change after learning',n('Deutsch')==19)
    check('no box left',pg.locator('[data-langst]').count()==0 and pg.locator('#updn [data-m=cat]').count()==0)
    # ---- back to the same place
    T='Human Skeletal System'
    def there(l,k):
        ev("kvGet('last')"); turn(l); pg.wait_for_function("k=>curView&&curView.k===k&&!backTo",arg=k,timeout=20000); L={'de':'Deutsch','en':'English'}[l]; allin(L); pg.wait_for_timeout(200)
    ev("t=>{switchTo(t);selectNode('humerus')}",T); there('en','n'); check('structure page stays open, now English',ev("curTitle")==T and 'umerus' in pg.inner_text('#detail h2') and 'function' in pg.inner_text('#detail').lower(),pg.inner_text('#detail h2'))
    ev("showMap('humerus')"); there('de','m'); check('the map stays open',ev("[mapId,LANG]")==['humerus','de'])
    # the text in the other language
    ev("selectNode('humerus')"); de=pg.inner_text('#detail h2'); pg.click('.olang'); pg.wait_for_selector('#oth .box'); t_=pg.inner_text('#oth')
    check('one tap shows the English text, the page stays German','Humerus' in t_ and ' the ' in t_ and pg.inner_text('#detail h2')==de and ev("LANG")=='de',t_[:80]); pg.set_viewport_size({'width':390,'height':800})
    if len(__import__('sys').argv)>1: pg.screenshot(path=__import__('sys').argv[1])
    pg.click('.olang'); check('a second tap hides it',pg.inner_text('#oth')=='')
    ev("()=>{data.nodes.push({id:'mine2',name:'Eigenes',parent:data.nodes[0].id,etymology:'',function:'x',note:'',images:[]});index();persist();selectNode('mine2')}"); check('own structures have no such button',pg.locator('.olang').count()==0)
    # learning sessions go on with the same cards
    q="ls.queue.map(c=>[c.t||'',c.key,c.tries])"
    for kind,start in (('one dataset',"()=>{cardScope='all';selId=null;learnMode='cards';switchTo('%s');showLearn(false,'',true)}"%T),('part of a dataset',"()=>{selId='humerus';learnMode='cards';selectNode('humerus');cardScope='branch';showLearn(false,'',true)}"),('all datasets',"()=>{['Cell Biology','Human Immune System'].forEach(t=>withDeck(t,()=>{P().cards['n:'+data.nodes[4].id]={st:'review',ivl:3,ease:2.5,step:0,due:Date.now()-1e6,lapses:0,seen:3}}));saveProg();cardScope='all';learnMode='cards';showMix(true)}")):
        ev(start)
        ev("()=>{ls.step.shown=true;learnRate(1);if(ls.queue.length&&ls.step){ls.step.shown=true;learnRate(4)}}"); w=ev(q); d0=ev("[ls.done,ls.total,ls.missed.size]"); l='en' if ev("LANG")=='de' else 'de'
        ev("localStorage.setItem('wg_lmode','cards')"); there(l,'l'); L={'de':'Deutsch','en':'English'}[l]
        check('session goes on: '+kind,ev(q)==w and ev("[ls.done,ls.total,ls.missed.size]")==d0 and ev("data.meta.language")==L and pg.locator('#lbox .fc').count()==1,(len(w),d0))
    check('Today stays Today',(ev("showToday()"),there('en' if ev("LANG")=='de' else 'de','t'))and ev("curView.k")=='t')
    check('no script errors',not je,je[:3]); b.close()
print('\nFAILED:',errs or 'none')
