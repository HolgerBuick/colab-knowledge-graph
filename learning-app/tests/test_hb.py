"""One code for all apps and the study list shared with HumanMed. Real server, nothing goes out."""
import functools,http.server,os,subprocess,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
web=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=web.serve_forever,daemon=True).start()
srv=subprocess.Popen(['node',str(APP/'server/lernstand.mjs')],env={**os.environ,'PORT':'0','DIR':str(Path(tempfile.mkdtemp())/'s')},stdout=subprocess.PIPE,text=True)
C='http://127.0.0.1:%d/api/lernstand'%int(srv.stdout.readline().split()[-1].split(':')[-1].strip('/'))
URL='http://127.0.0.1:%d/learning-app/index.html'%web.server_address[1]
bad=[]
def check(name,ok,more=''):
    print(('ok  ' if ok else 'BAD ')+name,more if not ok else '')
    if not ok: bad.append(name)
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800}); errs=[]
    ctx.route('https://**',lambda r:r.abort())
    ctx.add_init_script('window.HB_SERVER=%r'%C)
    g=ctx.new_page(); g.on('pageerror',lambda e:errs.append(str(e))); g.goto(URL); g.wait_for_selector('html[data-ready]')
    g.evaluate("localStorage.setItem('hb:lernliste',JSON.stringify(['skeletal-system/femur','nothing/here']))")
    g.wait_for_function("(localStorage.getItem('hb:kartensets')||'').includes('skeletal-system/femur')",timeout=20000)
    check('the noted structure is in the study list',g.evaluate("Object.values(prog).some(x=>x.study&&x.study.ids.includes('femur'))"))
    check('what is unknown stays noted',g.evaluate("localStorage.getItem('hb:lernliste')")=='["nothing/here"]')
    o=ctx.new_page(); o.goto(URL.replace('index.html','manifest.webmanifest'))
    o.evaluate("localStorage.setItem('hb:code','ABCDEFGHJKLMNPQR')")
    g.wait_for_function("cloud&&cloud.code==='ABCDEFGHJKLMNPQR'&&cloud.ver",timeout=20000); check('a code from another app connects this one',True)
    o.evaluate("localStorage.setItem('hb:code','')"); g.wait_for_function("!cloud",timeout=10000); check('switched off everywhere',True)
    g.evaluate("clStart('ZZZZZZZZZZZZZZZZ')"); g.wait_for_function("localStorage.getItem('hb:code')==='ZZZZZZZZZZZZZZZZ'",timeout=20000); check('switching on here tells the others',True)
    check('no errors',not errs,errs)
    b.close()
srv.kill(); web.shutdown()
print('FAILED:',', '.join(bad) if bad else 'none')
