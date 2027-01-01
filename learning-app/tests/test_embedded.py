"""The app inside another page (project "baukasten"): opens a structure by address, tells what is opened or answered (never before the answer),
does not tear a session away, keeps itself for offline use; and two open windows do not overwrite each other's progress.
Run: python3 tests/test_embedded.py"""
import http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
HOST='''<!doctype html><html><body style="margin:0"><script>window.got=[];addEventListener('message',e=>got.push(e.data));
function put(h){document.querySelector('iframe')?.remove();got=[];const f=document.createElement('iframe');f.style='width:100%;height:560px;border:0';f.src='de.html'+h;document.body.append(f)}</script></body></html>'''
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=str(APP.parent),**k)
    def log_message(s,*a): pass
    def do_GET(s):
        if s.path=='/learning-app/host': b=HOST.encode(); s.send_response(200); s.send_header('Content-Type','text/html'); s.end_headers(); s.wfile.write(b); return
        super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); URL='http://127.0.0.1:%d/learning-app/'%srv.server_address[1]
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':600},locale='de-DE'); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    ids=lambda:pg.evaluate("got.filter(m=>m.method==='gewaehlt').map(m=>m.params.id)")
    def frame():
        pg.wait_for_function("got.some(m=>m.method==='bereit')",timeout=30000); return next(f for f in pg.frames if f.parent_frame)
    # ---- a structure by address, on a device that has nothing yet
    pg.goto(URL+'host'); pg.evaluate("put('#id=skeletal-system/femur')"); f=frame(); ev=f.evaluate
    check('fetches the dataset and opens the structure',ev("[curTitle,selId,curView.k]")==['Human Skeletal System','femur','n'],ev("Object.keys(lib)"))
    check('what came from outside is not told back',ids()==[])
    check('no link out of the page to the place of an entry',ev("(()=>{const o=data.meta.open;data.meta.open={name:'x',url:'https://example.org/#{id}'};const r=openBtn({id:'a',geo:[1,2]});data.meta.open=o;return r})()")=='')
    check('no hint to install, no own history',ev("!document.querySelector('#inst')") and (f.click('#detail h2') or ev("histReady"))==False)
    ev("location.replace('#id=skeletal-system/humerus')"); f.wait_for_function("selId==='humerus'"); check('follows a new address without loading again',ids()==[])
    ev("selectNode('radius')"); pg.wait_for_function("got.some(m=>m.method==='gewaehlt')"); check('tells what is opened here',ids()==['skeletal-system/radius'])
    ev("location.replace('#id=skeletal-system/humerus')"); f.wait_for_function("selId==='humerus'"); check('the same structure can be chosen again',True)
    ev("location.replace('#id=nothing/there')"); ev("location.replace('#id=skeletal-system/nothing')"); pg.wait_for_timeout(300); check('unknown things change nothing',ev("selId")=='humerus')
    pg.evaluate("document.querySelector('iframe').style.height='360px'"); check('little height: no second search, small bar, More stays',ev("!$('hb-suche').checkVisibility()&&getComputedStyle($('.top')).position==='fixed'&&$('.hb-mehr').checkVisibility()&&$('.tabs').offsetHeight<48")); pg.evaluate("document.querySelector('iframe').style.height='900px'"); check('no second search with room either',not ev("$('hb-suche').checkVisibility()")); check('answers the search of Konsole',ev("hbSuche('femur')[0].id")=='skeletal-system/femur'); pg.evaluate("document.querySelector('iframe').style.height='560px'")
    # ---- a dialog in a low frame asks for the whole space and gives it back; with room it does not ask
    room=lambda:pg.evaluate("got.filter(m=>m.method==='platz').map(m=>m.params.ganz)"); tall=lambda h:(pg.evaluate("h=>{document.querySelector('iframe').style.height=h+'px'}",h),f.wait_for_function("h=>innerHeight===h",arg=h))
    tall(360); ev("dlg.cat.showModal()"); pg.wait_for_timeout(150); check('low frame: a dialog asks for the whole space',room()==[True],room()); tall(700); ev("dlg.cat.close()"); pg.wait_for_timeout(150); check('closed: the space is given back',room()==[True,False],room())
    ev("dlg.cat.showModal()"); pg.wait_for_timeout(150); ev("dlg.cat.close()"); pg.wait_for_timeout(150); check('with enough height nothing is asked',room()==[True,False],room()); tall(560)
    # ---- a learning session: told only after the answer
    for mode,btn in (('cards','[data-act=lflip]'),('quiz','[data-lopt="0"]')):
        ev("m=>{learnMode=m;selId='humerus';cardScope='branch';for(const k in prog)delete prog[k];showLearn(false,'',true)}",mode); pg.wait_for_timeout(150); a=ids()
        check(mode+': the card alone tells nothing',f.locator(btn).count()==1 and len(a)==len(ids()),a)
        f.click(btn); want=ev("(()=>{const c=ls.queue[0];return 'skeletal-system/'+(c.kind==='n'?c.id:E[c.id].from)})()"); pg.wait_for_timeout(150)
        check(mode+': after the answer the structure is told',ev("hostId")==want and (ids()[-1]==want),want)
        ev("location.replace('#id=skeletal-system/femur')"); f.wait_for_function("!$('#warn').hidden"); check(mode+': a choice from outside waits, the session stays',ev("curView.k")=='l' and 'Oberschenkelknochen' in f.inner_text('#warn'),f.inner_text('#warn').replace('\n',' '))
        if mode=='cards' and len(sys.argv)>1: pg.screenshot(path=sys.argv[1])
        f.click('#warnGo'); check(mode+': one tap opens it',ev("[selId,curView.k]")==['femur','n'] and ev("$('#warn').hidden"))
    # ---- for offline use: files are kept, the library stays as it is
    n=ev("Object.keys(lib).length"); pg.evaluate("put('')"); pg.wait_for_function("got.some(m=>m.method==='offline'&&(m.params.fehler||m.params.fertig===m.params.gesamt))",timeout=60000)
    last=pg.evaluate("got.filter(m=>m.method==='offline').pop().params"); f=frame(); ev=f.evaluate; check('keeps all files, adds nothing',last=={'fertig':22,'gesamt':22} and ev("Object.keys(lib).length")==n,last)
    ctx.set_offline(True); ev("location.replace('#id=nervous-system/'+encodeURIComponent('brain'))"); f.wait_for_function("curTitle==='Human Nervous System'",timeout=15000); check('a new dataset opens without internet',ev("selId")=='brain'); ctx.set_offline(False)
    # ---- two windows, one progress
    p2=ctx.new_page(); p2.on('pageerror',lambda e:je.append(str(e))); p2.goto(URL+'de.html#id=skeletal-system/femur'); p2.wait_for_selector('html[data-ready]'); e2=p2.evaluate
    check('the address also works in an own window',e2("[selId,location.hash]")==['femur',''])
    e2("switchTo('Human Skeletal System');gradeCard({key:'n:femur'},3)"); f.wait_for_function("!!((prog['Human Skeletal System']||{}).cards||{})['n:femur']")
    ev("switchTo('Human Skeletal System');gradeCard({key:'n:humerus'},3)"); p2.wait_for_function("!!prog['Human Skeletal System'].cards['n:humerus']")
    k="kvGet('prog').then(p=>Object.keys(p['Human Skeletal System'].cards).filter(k=>/^n:(femur|humerus)$/.test(k)).length)"
    check('both answers are kept',e2(k)==2)
    e2("selectNode('femur')"); ev("selectNode('femur');N.femur.note='Hallo';persist()"); p2.wait_for_function("N.femur.note==='Hallo'"); check('a note appears in the other window','Hallo' in p2.inner_text('#detail'))
    ev("setTimeout(()=>setLang('en'))&&0"); pg.wait_for_function("frames[0].location.pathname.endsWith('index.html')&&frames[0].document.documentElement?.dataset.ready"); f=next(f for f in pg.frames if f.parent_frame)
    f.wait_for_function("selId==='femur'&&curView.k==='n'",timeout=15000); check('change of language keeps the place',f.evaluate("[LANG,selId]")==['en','femur'],f.evaluate("location.hash"))
    # ---- own content by address: the window to make the first one, later the newest own dataset
    c3=b.new_context(viewport={'width':390,'height':600},locale='de-DE'); pg=c3.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(URL+'host'); pg.evaluate("put('#own')"); f=frame(); ev=f.evaluate
    check('own content, nothing there yet: the window to make it',ev("dlg.prompt.open&&!Object.keys(lib).length"))
    ev("addDataset(parseDataset(JSON.stringify({meta:{title:'Mein Garten'},nodes:[{id:'beet',name:'Beet',parent:null},{id:'rose',name:'Rose',parent:'beet'}],edges:[]}))).then(()=>0)")
    pg.evaluate("put('#id=skeletal-system/femur')"); f=frame(); ev=f.evaluate; check('meanwhile a dataset of the catalog',ev("curTitle")=='Human Skeletal System')
    ev("location.replace('#own')"); f.wait_for_function("curTitle==='Mein Garten'"); check('own content is found again',ids()==[] and not ev("dlg.prompt.open"))
    ev("location.replace('#id=skeletal-system/femur')"); f.wait_for_function("curTitle==='Human Skeletal System'"); pg.evaluate("put('#own')"); f=frame(); check('and opens at the start',f.evaluate("curTitle")=='Mein Garten')
    own=f.evaluate("ownSlug('Mein Garten')"); check('the id of an own dataset stays the same as in baukasten',own=='eigen-mein-garten-'+own.split('-')[-1] and f.evaluate("ownSlug('Öl & Gas 😀')")=='eigen-o-l-gas-1xprk0c',f.evaluate("ownSlug('Öl & Gas 😀')"))
    f.evaluate("selectNode('rose')"); pg.wait_for_function("got.some(m=>m.method==='gewaehlt')"); check('own entries are told too',ids()==[own+'/rose'],ids())
    f.evaluate("location.replace('#id=skeletal-system/femur')"); f.wait_for_function("curTitle==='Human Skeletal System'"); f.evaluate("location.replace('#id=%s/beet')"%own); f.wait_for_function("curTitle==='Mein Garten'&&selId==='beet'"); check('and open by address',True)
    f.evaluate("location.replace('#id=skeletal-system/femur')"); f.wait_for_function("curTitle==='Human Skeletal System'"); f.evaluate("location.replace('#id=%s/_alles')"%own); f.wait_for_function("curTitle==='Mein Garten'"); check('the whole own dataset by address',True)
    p4=c3.new_page(); p4.goto(URL+'de.html#own'); p4.wait_for_selector('html[data-ready]'); check('also in an own window',p4.evaluate("[curTitle,location.hash]")==['Mein Garten',''])
    # ---- only one half of the app: the library, or the learning
    c5=b.new_context(viewport={'width':390,'height':700},locale='de-DE'); pg=c5.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(URL+'host'); vis=lambda q:f.evaluate("q=>!!$(q)?.checkVisibility()",q)
    pg.evaluate("put('?part=read#id=skeletal-system/femur')"); f=frame(); ev=f.evaluate
    check('library: the entry, nothing that asks',ev("[selId,curView.k,$('.hb-name').textContent]")==['femur','n','Library'] and not any(map(vis,('.tabs','[data-act=learn-here]','[data-act=study-toggle]','#qbox'))))
    if len(sys.argv)>2: pg.screenshot(path=sys.argv[2])
    check('library: no second path above the entry, new books wait in More',not vis('#crumbs') and ev("!!$('#news').closest('#more')"))
    f.click('#bBook'); check('library: the book button leads to the outline',ev("curView.k")=='o' and vis('#tree') and not vis('#bSel'))
    f.click('#bBook'); check('library: there already, it offers the other books',ev("dlg.top.open")); ev("dlg.top.close()")
    f.click('.hb-mehr'); check('library: More has a way back, no bar',vis('#more') and vis('#moreUp') and not vis('.tabs')); f.click('#moreUp .lk'); check('library: and it leads back to where one was',ev("curView.k")=='o' and not vis('#more') and vis('#tree'))
    ev("selectNode('femur')"); f.click('.hb-mehr'); check('library: nothing about learning in More',not vis('[data-m=pics]') and 'Lern' not in f.inner_text('#more .ways') and vis('[data-m=save]')); f.click('.hb-mehr'); check('library: the same button closes it, the entry is there again',ev("[curView.k,selId]")==['n','femur'] and not vis('#more'))
    check('library: no questions on a page',not vis('#ncases')); ev("showRoots()"); check('library: word roots are for reading',not vis('[data-pg0]') and not vis('.rknown') and 'Nachschlagen' in f.inner_text('#crumbs')); ev("browse()")
    ev("showToday()"); check('library: no Today page',ev("curView.k")=='o')
    pg.evaluate("put('?part=learn#id=skeletal-system/femur')"); f=frame(); ev=f.evaluate
    check('learn: what there is to learn about the entry',ev("[selId,curView.k,cardScopeNow(),$('.hb-name').textContent]")==['femur','g','branch','Flashcards'] and 'Oberschenkelknochen' in f.inner_text('#about') and vis('.tabs [data-tab=t]') and not vis('.tabs [data-tab=o]'),f.inner_text('#about'))
    if len(sys.argv)>3: pg.screenshot(path=sys.argv[3])
    ev("location.replace('#id=skeletal-system/humerus')"); f.wait_for_function("selId==='humerus'"); check('learn: follows at once',ev("curView.k")=='g' and not vis('#warn') and ids()==[])
    asks=lambda:pg.evaluate("got.filter(m=>m.method==='voraus').map(m=>m.params.id||'')")
    f.click('#about [data-go]'); pg.wait_for_function("got.some(m=>m.method==='voraus')"); check('learn: the text is a matter for the library',asks()==['skeletal-system/humerus'] and ev("curView.k")=='g' and ids()==[],asks())
    ev("showToday()"); f.click('[data-open]'); pg.wait_for_function("got.filter(m=>m.method==='voraus').length>1"); check('learn: a book too',asks()[-1].startswith('skeletal-system/') and ev("curView.k")=='t',asks())
    f.click('.hb-mehr'); check('learn: no books in More',not any(map(vis,('[data-m=cat]','[data-m=prompt]','[data-m=data]'))) and vis('[data-m=save]'))
    ev("showStudy()"); f.click('[data-act=studyedit]'); check('learn: what to learn is chosen in the outline',vis('#tree')); f.click('[data-act=seldone]'); check('learn: and then the outline is gone',not vis('#tree') and ev("curView.k")=='s'); ev("showPractice()")
    ev("location.replace('#id=skeletal-system/femur')"); f.wait_for_function("selId==='femur'"); f.click('[data-pg=learn]'); f.wait_for_function("curView.k==='l'"); check('learn: a round about the entry and its parts',ev("(b=>ls.queue.length>0&&ls.queue.every(c=>(c.kind==='n'?[c.id]:[E[c.id].from,E[c.id].to]).some(i=>b.includes(i))))(branchIds('femur'))"))
    ev("location.replace('#id=skeletal-system/humerus')"); f.wait_for_function("!$('#warn').hidden"); check('learn: a round is not torn away',ev("curView.k")=='l'); f.click('#warnGo'); check('learn: one tap leads on',ev("[selId,curView.k]")==['humerus','g'])
    ev("setTimeout(()=>setLang('en'))&&0"); pg.wait_for_function("frames[0].location.pathname.endsWith('index.html')&&frames[0].document.documentElement?.dataset.ready"); f=next(f for f in pg.frames if f.parent_frame); check('a change of language keeps the half',f.evaluate("part")=='learn')
    c7=b.new_context(viewport={'width':390,'height':700},locale='de-DE'); pg=c7.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(URL+'host')
    pg.evaluate("put('?part=read')"); f=frame(); check('first time, library: its name, and which books',f.inner_text('#title')=='Library' and 'Welche Bücher' in f.inner_text('#tree'),f.inner_text('#tree')[:80])
    # ---- both halves side by side
    pg.evaluate("()=>{put('?part=read');window.lib2=document.querySelector('iframe');document.body.insertAdjacentHTML('beforeend','<iframe id=\"zwei\" style=\"width:100%;height:400px\" src=\"de.html?part=learn\"></iframe>')}")
    pg.wait_for_function("got.filter(m=>m.method==='bereit').length===2"); a,z=[next(f for f in pg.frames if 'part='+k in f.url) for k in ('read','learn')]
    check('learn, nothing there yet: one way, to the library',z.evaluate("curTitle")=='' and z.locator('#detail button').count()==1 and not z.locator('#pOutline').is_visible(),z.inner_text('#detail'))
    z.click('#detail button'); pg.wait_for_function("got.some(m=>m.method==='voraus'&&!m.params.id)"); check('and it leads there',True)
    a.evaluate("importTexts([{name:'x',text:JSON.stringify({meta:{title:'Mein Garten'},nodes:[{id:'beet',name:'Beet',parent:null},{id:'rose',name:'Rose',parent:'beet',function:'Blüht.'}],edges:[]})}]).then(()=>browse())")
    z.wait_for_function("curTitle==='Mein Garten'"); check('an own book made in the library can be learned at once',z.locator('[data-learn]').count()>0)
    pg.wait_for_function("got.some(m=>m.method==='gewaehlt')"); check('the library tells which book is open',ids()[0].startswith('eigen-mein-garten-') and ids()[0].endswith('/beet'),ids())
    a.evaluate("(()=>{delete lib['Mein Garten'];kvDel('g:Mein Garten');showEmpty()})()"); z.wait_for_function("!curTitle"); check('a deleted book is gone in both',z.evaluate("Object.keys(lib).length")==0)
    p6=c5.new_page(); p6.goto(URL+'index.html?part=read'); p6.wait_for_selector('html[data-ready]'); check('alone the app is always whole',p6.evaluate("part===''&&$('.tabs').checkVisibility()"))
    check('no errors',je==[],je); b.close()
srv.shutdown(); print('FAILED:',errs or 'none'); sys.exit(bool(errs))
