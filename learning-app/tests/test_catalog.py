"""Catalog and installable-app tests: catalog list and add, errors, offline start through the service worker,
"new version" notice, manifest and icons, sw.js stamp. Run: python3 tests/test_catalog.py"""
import json, re, subprocess, sys, threading, http.server, functools
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
FILE_URL=(APP/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def ready(pg): pg.wait_for_selector('html[data-ready]')

state={'sw_body':None,'block_catalog':False}
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=str(APP),**k)
    def log_message(s,*a): pass
    def do_GET(s):
        path=s.path.split('?')[0]
        if path=='/datasets/index.json' and state['block_catalog']:
            s.send_error(404); return
        if path=='/sw.js' and state['sw_body']:
            body=state['sw_body'].encode()
            s.send_response(200); s.send_header('Content-Type','text/javascript'); s.send_header('Content-Length',str(len(body))); s.send_header('Cache-Control','no-store'); s.end_headers(); s.wfile.write(body); return
        return super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H)
threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/index.html'%srv.server_address[1]

# static checks
r=subprocess.run([sys.executable,str(APP/'stamp_sw.py'),'--check'],capture_output=True,text=True)
check('sw.js stamp is current (run stamp_sw.py after changing the app)',r.returncode==0,r.stdout.strip())
man=json.loads((APP/'manifest.webmanifest').read_text())
check('manifest: standalone, start_url, 3 icons',man['display']=='standalone' and man['start_url'] and len(man['icons'])==3)
check('manifest: icon files exist',all((APP/i['src']).is_file() for i in man['icons']))
cat=json.loads((APP/'datasets/index.json').read_text())
r=subprocess.run([sys.executable,str(APP/'datasets/build_catalog.py')],capture_output=True,text=True)
check('catalog builds',r.returncode==0,r.stdout.strip()+r.stderr.strip())
check('catalog is up to date with the dataset files',json.loads((APP/'datasets/index.json').read_text())==cat)

with sync_playwright() as pw:
    b=pw.chromium.launch()
    # 1) opened from a file: catalog explains itself
    ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(FILE_URL); ready(pg)
    pg.click('[data-wcat]'); pg.wait_for_selector('#dCat[open]')
    check('file: catalog says it needs the web version','web version' in pg.inner_text('#catList'))
    check('file: no service worker registration attempted',pg.evaluate("!navigator.serviceWorker.controller"))
    check('file: no JS errors',not je,je)
    ctx.close()

    # 2) web version
    ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(URL); ready(pg)
    check('web: empty start offers catalog and file import','data-wcat' in pg.content() and 'data-wel' in pg.content())
    pg.click('[data-wcat]'); pg.wait_for_selector('#catList .li')
    txt=pg.inner_text('#catList')
    check('web: catalog lists Human Nervous System with counts','Human Nervous System' in txt and '488 structures' in txt and '159 connections' in txt,txt[:120])
    pg.click('[data-cadd="0"]')
    pg.wait_for_function("document.querySelector('#title').textContent==='Human Nervous System'")
    check('web: dataset added and opened',pg.evaluate("Object.keys(lib)")==['Human Nervous System'] and pg.evaluate("data.nodes.length")==488)
    check('web: catalog dialog closed after adding',not pg.evaluate("document.querySelector('#dCat').open"))
    # in library marker + get again leads to the same-title choice
    pg.evaluate("openCatalog()"); pg.wait_for_selector('#catList .li .tag')
    check('web: catalog marks "in library"','in library' in pg.inner_text('#catList'))
    pg.click('[data-cadd="0"]'); pg.wait_for_selector('#dDup[open]')
    check('web: adding an existing title asks replace / keep both / skip',True)
    pg.click('[data-dup="skip"]'); pg.wait_for_function("!document.querySelector('#dDup').open")
    check('web: skip keeps exactly one copy',pg.evaluate("Object.keys(lib).length")==1)
    if pg.evaluate("document.querySelector('#dCat').open"): pg.click('#dCat [data-close]')

    # service worker, offline start
    pg.evaluate("navigator.serviceWorker.ready.then(()=>1)")
    pg.reload(); ready(pg)
    pg.wait_for_function("!!navigator.serviceWorker.controller")
    check('sw: page controlled by the service worker',True)
    keys=pg.evaluate("caches.keys()")
    check('sw: app shell cached',any(k.startswith('wg-shell-') for k in keys),keys)
    pg.evaluate("openCatalog()"); pg.wait_for_selector('#catList .li'); pg.click('#dCat [data-close]')  # fills the data cache
    ctx.set_offline(True)
    pg.reload(); ready(pg)
    check('offline: app starts and shows the saved dataset',pg.evaluate("document.querySelector('#title').textContent")=='Human Nervous System')
    pg.evaluate("openCatalog()"); pg.wait_for_selector('#catList .li')
    check('offline: last seen catalog still listed','Human Nervous System' in pg.inner_text('#catList'))
    pg.click('#dCat [data-close]')
    ctx.set_offline(False)

    # new version notice
    check('update: no notice while nothing changed',pg.evaluate("document.querySelector('#upd').hidden"))
    new_src=re.sub(r"const VERSION='[^']*'","const VERSION='stamp:testtesttest'",(APP/'sw.js').read_text(encoding='utf-8'))
    state['sw_body']=new_src
    pg.evaluate("window.__reg.update()")
    pg.wait_for_function("!document.querySelector('#upd').hidden",timeout=15000)
    check('update: "new version" notice appears',True)
    pg.click('#updGo')
    pg.wait_for_function("navigator.serviceWorker.controller&&true"); pg.wait_for_selector('html[data-ready]',timeout=15000)
    keys=pg.evaluate("caches.keys()")
    check('update: new cache active, old shell cache removed',any(k=='wg-shell-stamp:testtesttest' for k in keys) and not any(k.startswith('wg-shell-')and k!='wg-shell-stamp:testtesttest' for k in keys),keys)
    check('update: dataset still in library after update',pg.evaluate("Object.keys(lib)")==['Human Nervous System'])
    check('web: no JS errors',not je,je)
    state['sw_body']=None; ctx.close()

    # 3) catalog failure
    state['block_catalog']=True
    ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(URL); ready(pg)
    pg.click('[data-wcat]'); pg.wait_for_function("document.querySelector('#catList').textContent.includes('Could not load')")
    check('error: failed catalog gives a clear message and keeps the app usable','Could not load the catalog' in pg.inner_text('#catList'))
    pg.click('#dCat [data-close]'); pg.click('[data-wel]'); pg.wait_for_selector('#dData[open]')
    check('error: file import still available',True)
    check('error: no JS errors',not je,je)
    ctx.close(); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
sys.exit(1 if errs else 0)
