"""Browser tests for the learning app (Playwright, Chromium). Run: python3 tests/test_offline_images.py"""
import json,base64
from playwright.sync_api import sync_playwright
from pathlib import Path
URL=(Path(__file__).resolve().parent.parent/'index.html').as_uri()
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')
CORS={'access-control-allow-origin':'*'}
fails=[]
FIXTURE=(Path(__file__).resolve().parent/'fixtures'/'brain_example.json').read_text(encoding='utf-8')
def fixture(pg):
    """The small 11-card test graph (the app itself starts with the built-in nervous system)."""
    pg.evaluate("load(JSON.parse(%s))"%json.dumps(FIXTURE))
def check(n,c,x=''):
    print(('PASS ' if c else 'FAIL ')+n+(' '+str(x) if x!='' else ''))
    if not c: fails.append(n)
def count(pg):
    return pg.evaluate("new Promise(res=>{const r=indexedDB.open('wg_images');r.onsuccess=()=>{const q=r.result.transaction('b').objectStore('b').count();q.onsuccess=()=>res(q.result)}})")
def run(pw,mode):
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800}); pg=ctx.new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    if mode=='direct':
        pg.route('https://commons.wikimedia.org/wiki/Special:FilePath/**',lambda r:r.fulfill(status=200,body=PNG,headers={**CORS,'content-type':'image/png'}))
    elif mode=='api':
        pg.route('https://commons.wikimedia.org/wiki/Special:FilePath/**',lambda r:r.fulfill(status=200,body=PNG,headers={'content-type':'image/png'}))  # no CORS header -> blocked
        pg.route('https://commons.wikimedia.org/w/api.php**',lambda r:r.fulfill(status=200,headers={**CORS,'content-type':'application/json'},body=json.dumps({'query':{'pages':{'1':{'imageinfo':[{'thumburl':'https://upload.wikimedia.org/thumb/x.png'}]}}}})))
        pg.route('https://upload.wikimedia.org/**',lambda r:r.fulfill(status=200,body=PNG,headers={**CORS,'content-type':'image/png'}))
    else:
        pg.route('https://commons.wikimedia.org/**',lambda r:r.abort())
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    pg.evaluate('imgLast=null'); fixture(pg)
    pg.wait_for_function("imgLast!==null",timeout=15000)
    st=pg.evaluate("imgLast"); n=count(pg)
    if mode in('direct','api'):
        check(mode+': 2 images downloaded',st['saved']==2 and n==2,(st,n))
        pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); txt=pg.inner_text('#mImg'); check(mode+': menu shows status','2/2 saved' in txt,txt); pg.keyboard.press('Escape')
        ctx.set_offline(True); pg.unroute_all(); pg.reload(); pg.wait_for_selector('html[data-ready]')
        pg.click('[data-tab=o]'); pg.click('#tree [data-go=cerebrum]')
        pg.wait_for_function("[...document.querySelectorAll('img[data-img]')].length>0 && [...document.querySelectorAll('img[data-img]')].every(i=>i.src.startsWith('blob:')&&i.complete)",timeout=10000)
        w=pg.evaluate("document.querySelector('img[data-img]').naturalWidth")
        check(mode+': offline shows image from cache (blob URL, decoded)',w==1,w)
        if mode=='direct':
            pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=imgclear]'); pg.click('#askYes')
            check('clear removes cached images',count(pg)==0,count(pg))
    else:
        check('blocked: failures counted, no crash',st['failed']==2 and st['saved']==0 and n==0,st)
        pg.click('[data-tab=o]'); pg.click('#tree [data-go=cerebrum]')
        pg.wait_for_selector('.fg.bad',timeout=8000); check('blocked: broken-image fallback shown',True)
    errs=[e for e in errs]; check(mode+': no JS errors',not errs,errs)
    b.close()
with sync_playwright() as pw:
    for m in('direct','api','blocked'): run(pw,m)
print('FAILED:',fails or 'none')
