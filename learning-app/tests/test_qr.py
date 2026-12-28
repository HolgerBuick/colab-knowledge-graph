"""Connecting devices by QR code. The pictures are read back with OpenCV if it is there (pip install opencv-python-headless).
Run: python3 tests/test_qr.py (needs node)"""
import functools,http.server,os,subprocess,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
try: import cv2,numpy as np
except ImportError: cv2=None
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra)[:300] if extra!='' else ''))
    if not cond: errs.append(name)
class H(http.server.SimpleHTTPRequestHandler):
    seen=[]
    def do_GET(s): H.seen.append(s.path); super().do_GET()
    def log_message(s,*a): pass
web=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=web.serve_forever,daemon=True).start(); U='http://127.0.0.1:%d/learning-app/'%web.server_address[1]
srv=subprocess.Popen(['node',str(APP/'server/lernstand.mjs')],env={**os.environ,'PORT':'0','DIR':str(Path(tempfile.mkdtemp())/'s')},stdout=subprocess.PIPE,text=True); C='http://127.0.0.1:%d/api/lernstand'%int(srv.stdout.readline().split()[1])
def read(png): return cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(np.frombuffer(png,np.uint8),1))[0]
try:
    with sync_playwright() as pw:
        b=pw.chromium.launch(); je=[]
        def dev(path='index.html'):
            p=b.new_context(viewport={'width':390,'height':800},service_workers='block',locale='en-GB',device_scale_factor=2).new_page(); p.on('pageerror',lambda e:je.append(str(e))); p.route('https://**',lambda r:r.abort())
            p.goto(U+path); p.wait_for_selector('html[data-ready]'); p.evaluate('u=>{CLOUD_URL=u}',C); return p
        a=dev()
        if cv2:
            bad=[]
            for n in list(range(1,107,7))+[17,18,32,33,53,54,78,79,106]:
                t=('https://ex.io/#code=AB2-xyz/%7e?Q=9&'*4)[:n]; m=a.evaluate("t=>qrBits(t)",t); im=np.kron(np.pad(1-np.array(m,np.uint8),4,constant_values=1),np.ones((8,8),np.uint8))*255
                if cv2.QRCodeDetector().detectAndDecode(im)[0]!=t: bad.append(n)
            check('every length is read back',not bad,bad)
        else: print('note: OpenCV missing, pictures not read back')
        check('too long: no picture instead of a wrong one',a.evaluate("qrBits('x'.repeat(107))")is None and a.evaluate("qrSvg('x'.repeat(107),'')")=='')
        a.evaluate("async()=>{await getAll();N;P().cards['n:zz1']=schedule(null,4);saveProg();await clStart(clNew())}"); code=a.evaluate("cloud.code")
        a.evaluate("openSave()"); a.click('[data-cl=qr]'); a.wait_for_selector('#cl_qr svg'); link=a.evaluate("appUrl()+'#code='+cloud.code"); check('link points to the public page',link=='https://holgerbuick.github.io/colab-knowledge-graph/learning-app/#code='+code,link)
        if cv2: check('the picture on screen contains the link',read(a.locator('#cl_qr svg').screenshot())==link)
        a.evaluate("clDraw()"); check('stays open when the state is drawn again',a.is_visible('#cl_qr svg')); check('nothing sticks out',a.evaluate("$('#dSave').scrollWidth<=$('#dSave').clientWidth+1")); a.click('#dSave [data-close]')
        a.evaluate("openShareApp()"); s=read(a.locator('#saQr svg').screenshot()) if cv2 else ''; check('sharing the app: link without the code',a.is_visible('#saQr svg') and (not cv2 or s==link.split('#')[0]),s)
        g=dev('index.html#code='+code); g.wait_for_selector('#dAsk[open]'); check('asks first; code is gone from the address line',code not in g.url and not g.evaluate("!!cloud"),g.url); g.click('#askNo'); g.wait_for_timeout(800); check('no: nothing happens',not g.evaluate("!!cloud"))
        g.evaluate("c=>{location.hash='code='+c}",code); g.wait_for_selector('#dAsk[open]'); g.click('#askYes'); g.wait_for_function("!!cloud&&!!P().cards['n:zz1']",timeout=40000); check('yes: datasets and progress are there',g.evaluate("cloud.code")==code and code not in g.url)
        g.wait_for_timeout(500); g.evaluate("$('#dSave').open&&$('#dSave').close()"); g.wait_for_timeout(500); g.evaluate("c=>{location.hash='code='+c}",code); g.wait_for_timeout(900); check('already connected: no question',not g.evaluate("$('#dAsk').open"))
        g.evaluate("location.hash='code=AAAABBBBCCCCDDDD'"); g.wait_for_selector('#dAsk[open]'); check('another code: says the old connection ends','previous code' in g.inner_text('#askMsg')); g.click('#askYes'); g.wait_for_function("$('#cl_msg').textContent.includes('not known')"); check('unknown code: the old connection stays',g.evaluate("cloud&&cloud.code")==code)
        d=dev('de.html#code='+code.lower()); d.wait_for_selector('#dAsk[open]'); check('German',d.inner_text('#askYes')=='Verbinden' and 'gescannt' in d.inner_text('#askMsg'))
        n=dev('index.html#code=quatsch'); n.wait_for_timeout(1000); check('rubbish is ignored',not n.evaluate("$('#dAsk').open")); check('the code never went to the web server',not any(code in x for x in H.seen)); check('no page errors',not je,je)
        if os.environ.get('SHOT'):
            d.click('#askNo'); d.evaluate("async c=>{await clStart(c);await openSave()}",code); d.click('[data-cl=qr]'); d.wait_for_timeout(400); d.screenshot(path=os.environ['SHOT'])
        b.close()
finally:
    srv.terminate(); web.shutdown()
print('FAILED:',errs if errs else 'none')
