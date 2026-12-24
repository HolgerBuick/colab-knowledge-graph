"""Image storage: browser or chosen folder (SD card), moving, no mix-ups, unused pictures. Run: python3 tests/test_image_storage.py
The folder picker is mocked with the browser's private file system (OPFS)."""
import json,base64
from playwright.sync_api import sync_playwright
from pathlib import Path
import threading,functools,http.server
ROOT=Path(__file__).resolve().parent.parent
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=str(ROOT)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/index.html'%srv.server_port   # OPFS (the mock folder) needs http, not file://
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')
CORS={'access-control-allow-origin':'*'}
FIXTURE=(Path(__file__).resolve().parent/'fixtures'/'brain_example.json').read_text(encoding='utf-8')
fails=[]
def check(n,c,x=''):
    print(('PASS ' if c else 'FAIL ')+n+(' '+str(x) if x!='' else ''))
    if not c: fails.append(n)
INIT="""
FileSystemDirectoryHandle.prototype.queryPermission=async()=>sessionStorage.perm||'granted';
FileSystemDirectoryHandle.prototype.requestPermission=async()=>{sessionStorage.perm='granted';return 'granted'};
window.showDirectoryPicker=async()=>{const r=await navigator.storage.getDirectory();return r.getDirectoryHandle('sd',{create:true})};
"""
def names(pg):
    return pg.evaluate("(async()=>{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('sd',{create:true});const o=[];for await(const [n] of d.entries())if(!n.startsWith('study-backup-auto-'))o.push(n);return o.sort()})()")
def dbcount(pg):
    return pg.evaluate("new Promise(res=>{const r=indexedDB.open('wg_images');r.onsuccess=()=>{const q=r.result.transaction('b').objectStore('b').count();q.onsuccess=()=>res(q.result)}})")
def menu(pg,m):
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=%s]'%m)
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    hits=[0]
    def img(r):
        hits[0]+=1; r.fulfill(status=200,body=PNG,headers={**CORS,'content-type':'image/png'})
    pg.route('https://commons.wikimedia.org/wiki/Special:FilePath/**',img)
    pg.add_init_script(INIT)
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    pg.evaluate('imgLast=null'); pg.evaluate("load(JSON.parse(%s))"%json.dumps(FIXTURE))
    pg.wait_for_function("imgLast!==null",timeout=15000)
    check('start: 2 pictures in browser storage',dbcount(pg)==2 and hits[0]==2,(dbcount(pg),hits[0]))
    # --- choose a folder: pictures move there
    menu(pg,'imgst'); pg.wait_for_selector('#dImgSt[open]')
    pg.wait_for_function("document.querySelector('#ist_stat').textContent.includes('2 pictures')",timeout=5000)
    check('dialog counts pictures',True,pg.inner_text('#ist_stat'))
    pg.evaluate("(async()=>{const d=await (await navigator.storage.getDirectory()).getDirectoryHandle('sd',{create:true});const w=await (await d.getFileHandle('notes.txt',{create:true})).createWritable();await w.write('mine');await w.close()})()")
    pg.click('#ist_dir'); pg.wait_for_function("IMG.mode==='dir'&&document.querySelector('#toast').textContent.includes('moved')",timeout=10000)
    nm=names(pg)
    check('2 picture files + the foreign file in the folder',len(nm)==3 and 'notes.txt' in nm and sum(1 for n in nm if n.endswith('.png'))==2,nm)
    check('browser storage emptied after the move',dbcount(pg)==0,dbcount(pg))
    # --- reload: pictures come from the folder, no download
    pg.reload(); pg.wait_for_selector('html[data-ready]'); pg.evaluate("IMG.mode") 
    pg.wait_for_function("IMG.mode==='dir'&&!IMG.need&&IMG.idx.size===2",timeout=8000)
    pg.click('[data-tab=o]'); pg.click('#tree [data-go=cerebrum]')
    pg.wait_for_function("[...document.querySelectorAll('img[data-img]')].length>0 && [...document.querySelectorAll('img[data-img]')].every(i=>i.src.startsWith('blob:')&&i.complete&&i.naturalWidth===1)",timeout=10000)
    check('after restart the pictures are shown from the folder',True)
    check('no new downloads',hits[0]==2,hits[0])
    # --- permission lost: falls back to the web, no crash
    pg.evaluate("sessionStorage.perm='prompt'"); pg.reload(); pg.wait_for_selector('html[data-ready]')
    pg.wait_for_function("IMG.mode==='dir'&&IMG.need===true",timeout=8000)
    check('permission needed is noticed',pg.evaluate("IMG.need")==True)
    menu(pg,'imgst'); pg.wait_for_function("!document.querySelector('#ist_perm').hidden",timeout=5000)
    pg.click('#ist_perm'); pg.wait_for_function("IMG.need===false&&IMG.idx.size===2",timeout=5000)
    check('Allow access brings the folder back',True)
    pg.click('#dImgSt [data-close]'); pg.wait_for_timeout(500)
    # --- delete the dataset: pictures stay; import again: found again, no download
    title=pg.evaluate("curTitle")
    pg.evaluate("goTab('o')"); pg.click('#title'); pg.click('[data-ldel]'); pg.click('#askYes'); pg.wait_for_timeout(500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(500)
    check('dataset deleted from library',pg.evaluate("Object.keys(lib).length")==0,pg.evaluate("Object.keys(lib)"))
    check('pictures stay in the folder',len(names(pg))==3,names(pg))
    menu(pg,'imgst'); pg.wait_for_function("document.querySelector('#ist_stat').textContent.includes('2 of them not used')",timeout=5000)
    check('unused pictures are counted',True,pg.inner_text('#ist_stat'))
    pg.click('#dImgSt [data-close]'); pg.wait_for_timeout(500)
    pg.evaluate("imgLast=null"); pg.evaluate("load(JSON.parse(%s))"%json.dumps(FIXTURE))
    pg.wait_for_function("imgLast!==null",timeout=8000)
    check('re-imported dataset finds its pictures (no download)',hits[0]==2 and pg.evaluate("imgLast.saved")==2,(hits[0],pg.evaluate("imgLast")))
    menu(pg,'imgst'); pg.wait_for_function("document.querySelector('#ist_stat').textContent.includes('0 of them not used')",timeout=5000)
    check('nothing unused while the dataset is in the library',True)
    pg.click('#ist_clean'); pg.wait_for_timeout(300)
    check('cleanup with nothing unused removes nothing',len(names(pg))==3,names(pg))
    pg.click('#dImgSt [data-close]'); pg.wait_for_timeout(500)
    # --- delete again and clean: only our own files go, the foreign file stays
    pg.evaluate("goTab('o')"); pg.click('#title'); pg.click('[data-ldel]'); pg.click('#askYes'); pg.wait_for_timeout(500)
    pg.evaluate("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(500)
    menu(pg,'imgst'); pg.wait_for_function("document.querySelector('#ist_stat').textContent.includes('2 of them not used')",timeout=5000)
    pg.click('#ist_clean'); pg.click('#askYes'); pg.wait_for_function("document.querySelector('#toast').textContent.includes('removed')",timeout=5000)
    check('cleanup removes only unused pictures',names(pg)==['notes.txt'],names(pg))
    pg.click('#dImgSt [data-close]'); pg.wait_for_timeout(500)
    # --- two datasets sharing a picture: removing one keeps it
    a=json.loads(FIXTURE); b2=json.loads(FIXTURE); b2['meta']['title']='Other graph'
    pg.evaluate("imgLast=null;load(JSON.parse(%s))"%json.dumps(json.dumps(a))); pg.wait_for_function("imgLast!==null",timeout=8000)
    pg.evaluate("imgLast=null;load(JSON.parse(%s))"%json.dumps(json.dumps(b2))); pg.wait_for_timeout(1500)
    pg.evaluate("delete lib['Other graph'];kvDel('g:Other graph')")
    menu(pg,'imgst'); pg.wait_for_function("document.querySelector('#ist_stat').textContent.includes('2 pictures')",timeout=5000)
    check('shared pictures stay used by the other dataset',pg.evaluate("document.querySelector('#ist_stat').textContent").find('0 of them not used')>0,pg.inner_text('#ist_stat'))
    # --- back to browser storage
    pg.click('#ist_db'); pg.wait_for_function("IMG.mode==='db'&&document.querySelector('#toast').textContent.includes('moved')",timeout=10000)
    check('pictures moved back to the browser',dbcount(pg)==2 and names(pg)==['notes.txt'],(dbcount(pg),names(pg)))
    check('no JS errors',not errs,errs)
    b.close()
print('FAILED:',fails or 'none')
