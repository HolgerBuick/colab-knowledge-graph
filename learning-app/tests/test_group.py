"""Study group: members share pictures, own topics and notes, never their progress. Real server, nothing goes out.
Run: python3 tests/test_group.py (needs node)"""
import functools,http.server,json,os,re,subprocess,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]; SHOT=os.environ.get('SHOT')
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra)[:400] if extra!='' else ''))
    if not cond: errs.append(name)
class H(http.server.SimpleHTTPRequestHandler):
    seen=[]
    def do_GET(s): H.seen.append(s.path); super().do_GET()
    def log_message(s,*a): pass
web=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=web.serve_forever,daemon=True).start(); U='http://127.0.0.1:%d/learning-app/'%web.server_address[1]
D=Path(tempfile.mkdtemp())/'s'
srv=subprocess.Popen(['node',str(APP/'server/lernstand.mjs')],env={**os.environ,'PORT':'0','DIR':str(D)},stdout=subprocess.PIPE,text=True); C='http://127.0.0.1:%d/api/lernstand'%int(srv.stdout.readline().split()[1])
SK='Human Skeletal System'; files=lambda:[f for f in D.iterdir() if len(f.name)==64] if D.exists() else []
TOPIC={'meta':{'title':'Vorlesung Knie'},'nodes':[{'id':'k','name':'Kniegelenk','function':'beugt'},{'id':'m','name':'Meniskus','parent':'k','function':'federt','note':'topicnote','images':[{'url':'data:image/png;base64,AAAA'},{'url':'https://uni.example/m.png'}]}],'edges':[]}
try:
    with sync_playwright() as pw:
        b=pw.chromium.launch(); je=[]
        def dev(path='index.html',load=True):
            p=b.new_context(viewport={'width':390,'height':800},service_workers='block',locale='en-GB',device_scale_factor=2 if SHOT else 1).new_page(); p.set_default_timeout(15000); p.on('pageerror',lambda e:je.append(str(e))); p.route(re.compile('^https://'),lambda r:r.abort())
            p.add_init_script('window.HB_SERVER=%r'%C); p.goto(U+path); p.wait_for_selector('html[data-ready]'); p.evaluate('GR_MS=1500;shStart()')
            if load: p.evaluate("async t=>{await getAll();switchTo(t)}",SK)
            return p
        def until(p,js,arg=None,ms=15000):
            try: p.wait_for_function(js,arg=arg,timeout=ms); return True
            except Exception: return False
        pic="([i,u])=>{N[i].images=[...(N[i].images||[]),{url:u,caption:'cap <b>',credit:'k'}];persist()}"
        a=dev(); a.wait_for_function("!$('#mPics').hidden"); a.click('[data-tab=m]'); a.click('#mPics'); a.click('[data-gr=new]'); a.click('[data-gr=ok]'); check('a name is needed','name' in a.inner_text('#gr_msg') and not files())
        check('notes are not ticked at first',a.is_checked('[data-grs=pics]') and a.is_checked('[data-grs=topics]') and not a.is_checked('[data-grs=notes]'))
        a.fill('#gr_me','Anna'); a.fill('#gr_name','Dienstag'); a.click('[data-gr=ok]'); check('group started',until(a,"!!grp&&!grMode") and len(files())==1 and 'Dienstag' in a.inner_text('#gr_t')); code=a.evaluate('grp.code')
        a.click('[data-gr=qr]'); check('invitation: QR code and code',a.is_visible('#gr_in svg') and a.evaluate('clShow(grp.code)') in a.inner_text('#gr_in') and a.evaluate("!!qrBits(grLinkOf().replace('app/','app/de.html'))")); a.wait_for_timeout(2500); check('QR code stays while the group is fetched',a.is_visible('#gr_in svg')); check('window fits',a.evaluate("$('#dPics').scrollWidth<=$('#dPics').clientWidth+1"))
        a.click('#dPics [data-close]'); a.wait_for_timeout(500)
        a.evaluate(pic,['femur','https://uni.example/femur.jpg']); a.evaluate("()=>{N.femur.note='geheime Notiz';N.tibia.images=[{url:'data:image/png;base64,AAAA'},{url:'http://plain.example/x.jpg'}];persist();P().cards['n:zz1']=schedule(null,4);saveProg()}"); a.evaluate("async t=>{await addDataset(t)}",TOPIC)
        ok=until(a,"!!grDoc.m[grp.id].t&&!!grDoc.m[grp.id].p"); doc=a.evaluate('JSON.stringify(grDoc)'); check('shared: https pictures and own topic',ok and 'femur.jpg' in doc and 'Meniskus' in doc and 'uni.example/m.png' in doc)
        check('not shared: notes, progress, picture files, unsafe links',not any(x in doc for x in('geheime','topicnote','zz1','data:image','plain.example')),doc); raw=files()[0].read_bytes(); check('unreadable on the server',b'Anna' not in raw and b'femur' not in raw)
        # an empty device is invited
        z=dev('de.html#group='+code,False); z.wait_for_selector('#gr_code'); check('invitation: code filled in, gone from the address line',z.input_value('#gr_code').replace('-','')==code and code not in z.url and z.evaluate('!grp')); z.fill('#gr_me','Ben <i>'); z.evaluate("CLOUD_URL"); 
        if SHOT: z.wait_for_timeout(300); z.screenshot(path=SHOT+'grp1.png')
        z.click('[data-gr=ok]'); check('joined, datasets are there',until(z,"!!grp&&!grMode",ms=40000) and z.evaluate("Object.keys(lib).length")==21); check('both know each other',until(a,"grOthers().length===1") and 'Anna' in z.inner_text('#gr_in') and 'Ben <i>' in z.inner_text('#gr_in'),z.inner_text('#gr_in'))
        if SHOT: z.wait_for_timeout(300); z.screenshot(path=SHOT+'grp2.png')
        z.click('[data-gr=topic]'); check('own topic loaded',until(z,"!!lib['Vorlesung Knie']&&!document.querySelector('[data-gr=topic]')") and '✓ Geladen' in z.inner_text('#gr_in'),z.inner_text('#gr_in')); z.wait_for_timeout(4500); check('a taken topic is not passed on again',not z.evaluate("!!grDoc.m[grp.id].t"))
        z.click('#dPics [data-close]'); z.wait_for_timeout(500); z.evaluate("t=>{switchTo(t);apSet(false);selectNode('femur')}",SK); check('picture on the page of the structure, with name','Anna' in z.inner_text('#shp') and z.locator('#shp img').count()==1 and 'Notiz' not in z.inner_text('#shp'),z.inner_text('#shp'))
        if SHOT: z.evaluate("$('#shp').scrollIntoView()"); z.wait_for_timeout(300); z.screenshot(path=SHOT+'grp3.png')
        a.evaluate("openPics()"); a.check('[data-grs=notes]'); check('notes appear by themselves once shared',until(z,"$('#shp').textContent.includes('geheime Notiz')")); a.click('#dPics [data-close]')
        z.click('#shp [data-shp]'); check('taken over cleanly',z.evaluate("JSON.stringify(Object.keys(N.femur.images[0]).sort())")=='["caption","credit","url"]' and z.locator('#shp img').count()==0)
        # both at the same time: nobody overwrites anybody
        z.evaluate(pic,['ulna','https://uni.example/ulna.jpg']); a.evaluate("t=>{switchTo(t)}",SK); a.evaluate(pic,['radius','https://uni.example/radius.jpg']); z.evaluate('grSync()'); a.evaluate('grSync()')
        check('simultaneous changes: both arrive',until(a,"JSON.stringify(grAllPics()).includes('ulna.jpg')") and until(z,"JSON.stringify(grAllPics()).includes('radius.jpg')"))
        z.evaluate("openPics()"); check('bulk offer',until(z,"!!document.querySelector('[data-gr=all]')")); z.click('[data-gr=all]'); check('gaps filled',until(z,"(N.radius.images||[]).length===1")); z.click('#dPics [data-close]')
        # new version of a topic
        a.evaluate("()=>{switchTo('Vorlesung Knie');N.m.function='federt und verteilt';persist()}"); check('changed topic is offered as new version',until(z,"grTopics().some(x=>JSON.stringify(x.d).includes('verteilt'))")); z.evaluate("openPics()"); check('button says so','Neue Fassung' in z.inner_text('#gr_in'),z.inner_text('#gr_in')); z.click('#dPics [data-close]')
        # quiet
        z.wait_for_timeout(5000); x=files()[0].read_bytes(); z.wait_for_timeout(5000); check('at rest nothing is written',files()[0].read_bytes()==x)
        # hostile member
        z.evaluate("""async()=>{const d=clone(grDoc);d.m['AAAABBBBCCCCDDDD']={n:'<img src=x onerror=window.__x=1>',p:{'Human Skeletal System':{'n:humerus':[{url:'javascript:alert(1)'},{url:'https://a.example/"onerror=window.__x=1 x.jpg'},{url:'https://a.example/ok.jpg',caption:'<img src=x onerror=window.__x=1>'}],'n:femur':'x','n:tibia':[null,5]},'__proto__':{a:1},x:null},o:{'Human Skeletal System':{'n:humerus':'<img src=x onerror=window.__x=1>','n:ulna':{}}},t:{'<img src=x onerror=window.__x=1>':{nodes:[{id:1}],edges:7},b:null}};d.m['EEEE']=null;grDoc=d;$('#dPics').close();switchTo('Human Skeletal System')}"""); z.wait_for_timeout(500)
        z.evaluate("()=>{const s=grSync;grSync=async()=>true;selectNode('humerus');openPics()}"); z.wait_for_timeout(600); check('bad contents are harmless',z.locator('#shp img').count()==1 and z.evaluate('window.__x')is None,z.inner_text('#shp')); z.reload(); z.wait_for_selector('html[data-ready]'); z.evaluate('u=>{CLOUD_URL=u;GR_MS=1500;shStart()}',C); check('still a member after a restart',z.evaluate('grp.code')==code and z.evaluate("grOthers().length")==1)
        # second device of the same person
        a.evaluate("async()=>{await clStart(clNew())}"); a2=dev(); a2.evaluate("async c=>{await clStart(c)}",a.evaluate('cloud.code')); check('own second device is in the group too, as the same person',until(a2,"!!grp&&!!grDoc") and a2.evaluate('grp.id')==a.evaluate('grp.id') and until(a2,"grOthers().length===1")); a2.wait_for_timeout(5000); x=files(); y=[f.read_bytes() for f in x]; a2.wait_for_timeout(5000); check('the two do not answer each other forever',[f.read_bytes() for f in x]==y); check('nothing got lost through it','femur.jpg' in a.evaluate("JSON.stringify(grDoc.m[grp.id])"))
        # leaving
        n=len(files()); a.evaluate("openPics()"); a.click('#gr_in .adv summary'); a.click('[data-gr=leave]'); check('left',until(a,"!grp") and a.is_visible('[data-gr=new]')); check('second device leaves too',until(a2,"!grp",ms=20000)); check('own part is gone for the others',until(z,"grOthers().length===0")); check('what was taken over stays',z.evaluate("lib['Human Skeletal System'].data.nodes.find(n=>n.id==='radius').images.length")==1 and z.evaluate("!!lib['Vorlesung Knie']"))
        z.evaluate("openPics()"); z.click('#gr_in .adv summary'); z.click('[data-gr=leave]'); check('last one leaves: file deleted',until(z,"!grp") and len(files())==n-1,(n,len(files())))
        z.click('[data-gr=join]'); z.fill('#gr_me','Ben'); z.fill('#gr_code',code); z.click('[data-gr=ok]'); check('a group that no longer exists is not revived',until(z,"$('#gr_msg').textContent.includes('gibt es nicht')") and z.evaluate('!grp'),z.inner_text('#gr_msg'))
        check('nothing English in the German window',not re.search(r'\b(the|your|group|Join|from)\b',z.inner_text('#dPics')),z.inner_text('#dPics')); check('the code never went to the web server',not any(code in x for x in H.seen)); check('no page errors',not je,je); b.close()
finally:
    srv.terminate(); web.shutdown()
print('FAILED:',errs if errs else 'none')
