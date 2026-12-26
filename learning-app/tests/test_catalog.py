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
TITLES=[e['title'] for e in cat['datasets']]
NS=TITLES.index('Human Nervous System')   # position of the nervous-system entry in the catalog list
check('catalog lists all datasets',sorted(TITLES)==['Biochemistry','Cell Biology','Common Diseases','Human Cardiovascular System','Human Digestive System','Human Endocrine System','Human Immune System','Human Muscular System','Human Nervous System','Human Reproductive System','Human Respiratory System','Human Skeletal System','Human Skin and Senses','Human Urinary System'],TITLES)
r=subprocess.run([sys.executable,str(APP/'datasets/build_catalog.py')],capture_output=True,text=True)
check('catalog builds',r.returncode==0,r.stdout.strip()+r.stderr.strip())
check('catalog is up to date with the dataset files',json.loads((APP/'datasets/index.json').read_text())==cat)

with sync_playwright() as pw:
    b=pw.chromium.launch()
    # 1) opened from a file: the catalog comes straight from GitHub (mocked here, the test has no need for the network)
    GH='https://raw.githubusercontent.com/HolgerBuick/colab-knowledge-graph/main/learning-app/datasets/'
    gh_hits=[]
    def gh(route):
        u=route.request.url; gh_hits.append(u)
        f=APP/'datasets'/u.rsplit('/',1)[1]
        route.fulfill(status=200,body=f.read_text(encoding='utf-8'),headers={'access-control-allow-origin':'*','content-type':'text/plain'})
    ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page(); je=[]
    pg.route(GH+'*',gh)
    pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(FILE_URL); ready(pg)
    check('file: no install banner (cannot be installed from a file)',pg.evaluate("document.querySelector('#inst').hidden"))
    pg.click('[data-wcat]'); pg.wait_for_selector('#catList .li')
    check('file: catalog loaded from GitHub',gh_hits[0]==GH+'index.json' and 'Human Nervous System' in pg.inner_text('#catList'),gh_hits)
    pg.click('[data-cadd="%d"]'%NS); pg.wait_for_function("document.querySelector('#title').textContent==='Human Nervous System'")
    check('file: dataset added from GitHub',gh_hits[-1]==GH+'nervous-system.json' and pg.evaluate("data.nodes.length")==488,gh_hits)
    check('file: no service worker registration attempted',pg.evaluate("!navigator.serviceWorker.controller"))
    check('file: no JS errors',not je,je)
    ctx.close()
    # GitHub unreachable
    ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page(); je=[]
    pg.route(GH+'*',lambda r:r.abort()); pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(FILE_URL); ready(pg)
    pg.click('[data-wcat]'); pg.wait_for_function("document.querySelector('#catList').textContent.includes('Could not load')")
    check('file: unreachable GitHub gives a clear message','Could not load the catalog' in pg.inner_text('#catList'))
    pg.click('#dCat [data-close]'); pg.click('[data-wel]'); pg.wait_for_selector('#dData[open]')
    check('file: import dialog offers the GitHub catalog',pg.locator('#dData [data-lcat]').count()==1)
    check('file: no JS errors (unreachable)',not je,je)
    ctx.close()

    # install help
    AND='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
    IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1'
    ctx=b.new_context(viewport={'width':390,'height':800},user_agent=AND); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(URL); ready(pg)
    pg.wait_for_function("!document.querySelector('#inst').hidden")
    check('install: banner shown on first visit in the browser',True)
    pg.click('#instHow'); pg.wait_for_selector('#dInst[open]')
    st=pg.inner_text('#instSteps')
    check('install: Android steps (menu, Install app)','Android' in st and 'Install app' in st,st[:80])
    check('install: no "Install now" without a browser prompt',pg.evaluate("document.querySelector('#instNow').hidden"))
    pg.click('#dInst [data-close]')
    pg.evaluate("""()=>{window.__prompted=0;const e=new Event('beforeinstallprompt');e.prompt=async()=>{window.__prompted++};e.userChoice=Promise.resolve({outcome:'dismissed'});window.dispatchEvent(e)}""")
    pg.click('#instHow'); pg.wait_for_selector('#dInst[open]')
    check('install: "Install now" appears when the browser offers it',not pg.evaluate("document.querySelector('#instNow').hidden"))
    pg.click('#instNow'); pg.wait_for_function("window.__prompted===1")
    check('install: "Install now" opens the browser prompt',True)
    pg.click('#dInst [data-close]')
    pg.click('#instX'); pg.wait_for_function("document.querySelector('#inst').hidden")
    pg.evaluate("kvGet('instHint')"); pg.wait_for_timeout(500); pg.reload(); ready(pg)   # closing a dialog goes back in history; let that settle first; pg.wait_for_timeout(300)
    check('install: dismissed banner stays hidden',pg.evaluate("document.querySelector('#inst').hidden"))
    pg.click('[data-tab=m]'); pg.click('#more [data-m="inst"]')
    pg.wait_for_selector('#dInst[open]'); check('install: help reachable from the menu any time',True)
    check('install: no JS errors',not je,je); ctx.close()
    ctx=b.new_context(viewport={'width':390,'height':800},user_agent=IOS); pg=ctx.new_page(); pg.goto(URL); ready(pg)
    pg.evaluate("MENU.inst()"); pg.wait_for_selector('#dInst[open]')
    check('install: iPhone steps (Share, Add to Home Screen)','Add to Home Screen' in pg.inner_text('#instSteps'))
    ctx.close()
    ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page()
    pg.add_init_script("const _m=window.matchMedia.bind(window);window.matchMedia=q=>q.includes('display-mode: standalone')?{matches:true,media:q,addEventListener(){},removeEventListener(){}}:_m(q)")
    pg.goto(URL); ready(pg); pg.wait_for_timeout(300)
    check('install: no banner and no menu entry inside the installed app',pg.evaluate("document.querySelector('#inst').hidden&&getComputedStyle(document.querySelector('#mInst')).display==='none'"))
    ctx.close()

    # 2) web version
    ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); pg.goto(URL); ready(pg)
    check('web: empty start offers catalog and file import','data-wcat' in pg.content() and 'data-wel' in pg.content())
    pg.click('[data-wcat]'); pg.wait_for_selector('#catList .li')
    txt=pg.inner_text('#catList')
    check('web: catalog lists Human Nervous System with counts','Human Nervous System' in txt and '488 entries' in txt and '159 connections' in txt,txt[:120])
    pg.click('[data-cadd="%d"]'%NS)
    pg.wait_for_function("document.querySelector('#title').textContent==='Human Nervous System'")
    check('web: dataset added and opened',pg.evaluate("Object.keys(lib)")==['Human Nervous System'] and pg.evaluate("data.nodes.length")==488)
    check('web: catalog dialog closed after adding',not pg.evaluate("document.querySelector('#dCat').open"))
    # a topic that is here can be opened and deleted, but not fetched a second time
    pg.evaluate("openCatalog()"); pg.wait_for_selector('#libList .li.have'); pg.wait_for_selector('[data-cadd]')
    check('web: the topic is listed once, under "On this device"',pg.inner_text('#catList').count('Nervous System')==1 and 'Nervous System' in pg.inner_text('#libList'),pg.inner_text('#catList')[:300])
    check('web: no "Get again"',pg.locator('[data-cadd="%d"]'%NS).count()==0 and 'Get again' not in pg.inner_text('#catList'))
    if pg.evaluate("document.querySelector('#dCat').open"): pg.click('#dCat [data-close]')

    # service worker, offline start
    pg.evaluate("navigator.serviceWorker.ready.then(()=>1)")
    pg.wait_for_timeout(500); pg.reload(); ready(pg)   # closing a dialog goes back in history; let that settle first
    pg.wait_for_function("!!navigator.serviceWorker.controller")
    check('sw: page controlled by the service worker',True)
    keys=pg.evaluate("caches.keys()")
    check('sw: app shell cached',any(k.startswith('wg-shell-') for k in keys),keys)
    pg.evaluate("openCatalog()"); pg.wait_for_selector('#catList .li'); pg.click('#dCat [data-close]')  # fills the data cache
    ctx.set_offline(True)
    pg.wait_for_timeout(500); pg.reload(); ready(pg)   # closing a dialog goes back in history; let that settle first
    check('offline: app starts and shows the saved dataset',pg.evaluate("document.querySelector('#title').textContent")=='Human Nervous System')
    pg.evaluate("openCatalog()"); pg.wait_for_selector('#catList .li')
    pg.wait_for_function("!document.querySelector('#catList').textContent.includes('Loading')"); check('offline: last seen catalog still listed','Nervous System' in pg.inner_text('#catList'))
    pg.click('#dCat [data-close]')
    ctx.set_offline(False)

    # manual update check from the menu
    pg.click('[data-tab=m]'); pg.click('#more [data-m=upd]'); pg.wait_for_function("document.querySelector('#toast').textContent.includes('latest version')",timeout=15000)
    check('menu: "Check for updates" says the app is current',True)
    # new version notice
    check('update: no notice while nothing changed',pg.evaluate("document.querySelector('#upd').hidden"))
    new_src=re.sub(r"const VERSION='[^']*'","const VERSION='stamp:testtesttest'",(APP/'sw.js').read_text(encoding='utf-8'))
    state['sw_body']=new_src
    pg.click('[data-tab=m]'); pg.click('#more [data-m=upd]')
    pg.wait_for_function("!document.querySelector('#upd').hidden",timeout=15000)
    check('update: "new version" notice appears',True)
    with pg.expect_navigation(timeout=15000): pg.click('#updGo')   # the page reloads itself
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
