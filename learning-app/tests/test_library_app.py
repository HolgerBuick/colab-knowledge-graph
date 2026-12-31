"""The library installed as an app of its own (bibliothek/, built by build_library.py): own name and address, read only, offline,
beside the study app; and inside another page "install on its own" leads there.
Run: python3 tests/test_library_app.py"""
import http.server, subprocess, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; ROOT=APP.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
HOST=b'<!doctype html><body style="margin:0"><iframe src="de.html?part=read" style="width:100%;height:760px;border:0"></iframe>'
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=str(ROOT),**k)
    def log_message(s,*a): pass
    def do_GET(s):
        if s.path=='/learning-app/host': s.send_response(200); s.send_header('Content-Type','text/html'); s.end_headers(); s.wfile.write(HOST); return
        super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H); threading.Thread(target=srv.serve_forever,daemon=True).start(); URL='http://127.0.0.1:%d/'%srv.server_address[1]
check('built files are up to date',subprocess.run([sys.executable,str(APP/'stamp_sw.py'),'--check'],capture_output=True).returncode==0)
with sync_playwright() as pw:
    b=pw.chromium.launch(); je=[]
    ctx=b.new_context(viewport={'width':390,'height':800},locale='de-DE'); pg=ctx.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    pg.goto(URL+'bibliothek/de.html#id=skeletal-system/femur'); pg.wait_for_selector('html[data-ready]',timeout=30000)
    check('opens the structure, alone',ev("[selId,part,hosted]")==['femur','read',False],ev("[selId,part,hosted]"))
    check('its own name',ev("[document.title,$('.hb-name').textContent]")==['Bibliothek','Bibliothek'],ev("[document.title,$('.hb-name').textContent]"))
    m=ev("fetch(document.querySelector('link[rel=manifest]').href).then(r=>r.json())")
    check('its own manifest, outside the study app',m['name']=='Bibliothek' and ev("new URL('./',location.href).pathname")=='/bibliothek/',m['name'])
    check('icons are there',all(ev("u=>fetch(u).then(r=>r.ok)",i['src']) for i in m['icons']))
    check('nothing that asks',ev("!$('.tabs').checkVisibility()&&!$('[data-act=study-toggle]')?.checkVisibility()&&!$('#bStar').checkVisibility()"))
    check('the lego button leads to the library of Baukasten',ev("$('#bkKnopf').click(),$('#bkKnopf').href").endswith('?apps=bibliothek#skeletal-system/femur'))
    ev("navigator.serviceWorker.ready"); pg.wait_for_timeout(1500)
    keys=ev("caches.keys()"); check('keeps itself for offline use, under its own name',any(k.startswith('bib-shell-') for k in keys),keys)
    ctx.set_offline(True); pg.reload(); pg.wait_for_selector('html[data-ready]',timeout=20000); check('opens without internet',ev("part")=='read'); ctx.set_offline(False)
    # a new book of the shelf is offered in the library too, as soon as it comes back into view
    pg.reload(); pg.wait_for_selector("html[data-ready]"); pg.wait_for_function("catItems.length&&seenReady")
    ev("async()=>{const t=catItems[catItems.length-1].title;delete lib[t];await kvDel('g:'+t);catSeen=catItems.map(e=>e.title).filter(x=>x!==t);lookedAt=0;document.dispatchEvent(new Event('visibilitychange'))}")
    pg.wait_for_selector('#news'); check('new book is offered in the library','neue' in pg.inner_text('#news').lower(),pg.inner_text('#news'))
    pg.click("#newsGo"); pg.wait_for_function("!newsBusy&&!!lib[catItems[catItems.length-1].title]",timeout=60000); check('and loaded with one tap',not pg.is_visible('#news'))
    # the study app beside it keeps the cache of the library
    p2=ctx.new_page(); p2.goto(URL+'learning-app/de.html'); p2.wait_for_selector('html[data-ready]'); p2.evaluate("navigator.serviceWorker.ready"); p2.wait_for_timeout(1500)
    keys=p2.evaluate("caches.keys()"); check('both caches side by side',any(k.startswith('bib-shell-') for k in keys) and any(k.startswith('wg-shell-') for k in keys),keys)
    check('the study app alone stays whole',p2.evaluate("part")=='')
    # inside another page: "open on its own and install" leads to the library
    p3=b.new_context(viewport={'width':390,'height':800},locale='de-DE',service_workers='block').new_page(); p3.goto(URL+'learning-app/host'); p3.wait_for_timeout(3000)
    f=next(x for x in p3.frames if x.parent_frame); f.wait_for_selector('html[data-ready]')
    href=f.evaluate("$('hb-menue a.hb-inst').href"); check('leads to the library',href==URL+'bibliothek/de.html',href)
    check('no page errors',not je,je)
    b.close()
print('FAILED:',errs or 'none')
