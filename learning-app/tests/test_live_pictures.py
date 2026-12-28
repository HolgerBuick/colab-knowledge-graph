"""Changes reach the other device at once; pictures shared between users (both sides agree). Real server, nothing goes out.
Run: python3 tests/test_live_pictures.py (needs node)"""
import functools,http.client,http.server,json,os,re,subprocess,tempfile,threading,time
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra)[:300] if extra!='' else ''))
    if not cond: errs.append(name)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
web=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=web.serve_forever,daemon=True).start(); U='http://127.0.0.1:%d/learning-app/'%web.server_address[1]
D=Path(tempfile.mkdtemp())/'s'
srv=subprocess.Popen(['node',str(APP/'server/lernstand.mjs')],env={**os.environ,'PORT':'0','DIR':str(D)},stdout=subprocess.PIPE,text=True); port=int(srv.stdout.readline().split()[1]); C='http://127.0.0.1:%d/api/lernstand'%port
def rq(m,path,body=None,ver=None):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=40); c.request(m,'/api/lernstand'+path,body,{'x-version':ver} if ver else {}); r=c.getresponse(); b=r.read(); return r.status,b,r.getheader('x-version'),r.getheader('x-wait')
W=lambda n:'https://upload.wikimedia.org/wikipedia/commons/a/%s.jpg'%n; SK='Human Skeletal System'
pics=lambda:json.loads(rq('GET','/bilder')[1])['pics']
try:
    i='/'+'a'*64; v=rq('PUT',i,b'one','new')[2]
    t=time.time(); r=rq('GET',i+'?wait=1',ver=v); check('server: waits when nothing is new',.9<time.time()-t<3 and r[2:]==(v,'1') and r[1]==b''); check('server: answers at once when there is news',rq('GET',i+'?wait=20',ver='x')[2]==v)
    out=[]; th=threading.Thread(target=lambda:out.append((rq('GET',i+'?wait=20',ver=v),time.time()))); th.start(); time.sleep(.5); t=time.time(); v2=rq('PUT',i,b'two',v)[2]; th.join(); check('server: wakes the waiting device',out[0][0][2]==v2 and out[0][1]-t<1); rq('DELETE',i)
    A,B,X='/bilder/'+'1'*64,'/bilder/'+'2'*64,'/bilder/'+'3'*64; one=lambda u,**k:{'url':u,'caption':'c','credit':'k',**k}
    check('server: empty list',pics()=={}); bad=['http://upload.wikimedia.org/wikipedia/a.jpg','https://evil.example/a.jpg','javascript:alert(1)','https://upload.wikimedia.org.evil.example/wikipedia/a.jpg','https://upload.wikimedia.org/wikipedia/a"onerror=x.jpg','data:image/png;base64,AAAA']
    check('server: takes the list',rq('PUT',A,json.dumps({SK:{'n:femur':[one(u) for u in bad]+[one(W('A'),note='geheim')],'zz':[one(W('Z'))]},'<b>':{'n:x':[one(W('Q'))]}}))[0]==204); check('server: only expected things get through',pics()=={SK:{'n:femur':[{**one(W('A')),'n':1}]}},pics())
    check('server: rubbish refused',[rq('PUT',A,b)[0] for b in('nope','[]','null')]==[400]*3 and rq('PUT','/bilder/../x','{}')[0]in(400,404) and rq('PUT','/bilder/abc','{}')[0]==400)
    rq('PUT',B,json.dumps({SK:{'n:femur':[one(W('B')),one(W('A'))]}})); check('server: more often chosen comes first, nobody is named',[x['url'][-5] for x in pics()[SK]['n:femur']]==['A','B'] and '1'*64 not in json.dumps(pics()))
    v=rq('GET','/bilder')[2]; check('server: unchanged list is not sent again',rq('GET','/bilder',ver=v)[0]==204); rq('PUT',A+'/weg',W('A')); rq('PUT',A+'/weg',W('A')); n1=len(pics()[SK]['n:femur']); rq('PUT',X+'/weg',W('A')); check('server: gone after two different people call it unsuitable',n1==2 and len(pics()[SK]['n:femur'])==1); check('server: calling a foreign address unsuitable is refused',rq('PUT',X+'/weg','https://evil.example')[0]==400)
    rq('DELETE',A); rq('DELETE',B); (D/'bilder'/'weg.json').unlink(); rq('PUT',A,'{}'); rq('DELETE',A); check('server: withdrawn is gone',pics()=={})
    with sync_playwright() as pw:
        b=pw.chromium.launch(); je=[]
        def dev(page='index.html'):
            cx=b.new_context(viewport={'width':390,'height':800},service_workers='block',locale='en-GB'); p=cx.new_page(); p.on('pageerror',lambda e:je.append(str(e))); p.add_init_script('window.__c=%s'%json.dumps(C))
            p.route('https://insel.tsoo.de/**',lambda r:r.abort()); p.route('https://*.wikimedia.org/**',lambda r:r.abort()); p.route(re.compile(r'https://(private\.example|[a-z]+\.wikipedia\.org|www\.wikidata\.org|api\.wellcomecollection\.org)/'),lambda r:r.abort())
            p.goto(U+page); p.wait_for_selector('html[data-ready]'); p.wait_for_function("catItems.length>0"); p.evaluate("CLOUD_URL=__c;shStart()"); p.evaluate("getAll()"); p.wait_for_function("Object.keys(lib).length===17&&!getting"); p.evaluate("t=>{switchTo(t);apSet(false)}",SK); return p   # the app's own collection has its own test (test_app_pictures.py)
        def until(p,js,ms=9000):
            t=time.time()
            try: p.wait_for_function(js,timeout=ms); return round(time.time()-t,1)
            except Exception: return None
        a=dev(); a.evaluate("async()=>{await clStart(clNew())}"); code=a.evaluate("cloud.code"); g=dev('de.html'); g.evaluate("async c=>{await clStart(c)}",code)
        add="([i,u])=>{N[i].images=[...(N[i].images||[]),{url:u,caption:'c',credit:'k'}];persist()}"
        g.evaluate("selectNode('femur')"); g.evaluate("$('#pDetail').scrollTop=150"); a.evaluate(add,['femur',W('One')]); s=until(g,"!!document.querySelector('#detail .gal img[data-u$=\"One.jpg\"]')"); check('a picture appears on the open page of the other device by itself',s is not None and s<7,s); check('the page keeps its place',g.evaluate("$('#pDetail').scrollTop")==150,g.evaluate("[$('#pDetail').scrollTop,$('#pDetail').scrollHeight,$('#pDetail').clientHeight]"))
        g.evaluate("()=>{P().cards['n:zz1']=schedule(null,4);saveProg()}"); s=until(a,"!!P().cards['n:zz1']"); check('progress goes the other way just as fast',s is not None and s<7,s)
        g.evaluate("openSug()"); a.evaluate(add,['tibia',W('Two')]); g.wait_for_timeout(6000); check('nothing is exchanged under an open window',not g.evaluate("(N.tibia.images||[]).length")); g.evaluate("$('#dSug').close()"); s=until(g,"(N.tibia.images||[]).length===1",32000); check('but right afterwards',s is not None and s<8,s)
        a.evaluate("showLearn()"); g.evaluate("selectNode('ulna')"); g.evaluate(add,['ulna',W('Three')]); a.wait_for_timeout(6000); check('a running round is not disturbed',a.evaluate("curView.k")=='l' and not a.evaluate("(N.ulna.images||[]).length")); a.evaluate("showToday()"); s=until(a,"(N.ulna.images||[]).length===1",32000); check('the picture comes right after the round',s is not None and s<8,s)
        n=[f for f in D.iterdir() if len(f.name)==64][0]; a.wait_for_timeout(4000); m=n.stat().st_mtime_ns; raw=n.read_bytes(); a.wait_for_timeout(5000); check('at rest nothing is written',n.read_bytes()==raw)
        # sharing: off by default, needs both
        check('nothing is shared without consent',pics()=={}); z=dev(); z.evaluate("selectNode('femur')"); z.wait_for_timeout(300); check('nothing foreign without consent',z.locator('#shp img').count()==0)
        a.evaluate(add,['patella','https://private.example/me.jpg']); a.evaluate("()=>{N.femur.note='geheim';persist()}"); a.click('[data-tab=m]'); a.click('#mPics'); a.click('#shBox summary'); a.check('#shGive'); a.wait_for_function("$('#shGiveSt').textContent.includes('✓')"); a.screenshot(path='/tmp/claude-0/s/936697062363/scratchpad/ui/pics1.png')
        p=pics(); check('shared: only free sources, no notes, only the links',set(p[SK])=={'n:femur','n:tibia','n:ulna'} and 'geheim' not in json.dumps(p) and 'private' not in json.dumps(p),p); s=until(g,"shGive===true"); check('the decision holds for the second device too',s is not None)
        z.click('[data-tab=m]'); z.click('#mPics'); z.click('#shBox summary'); check('giving needs online saving, taking does not',z.is_disabled('#shGive') and z.is_visible('#shNeed')); z.check('#shTake'); z.wait_for_function("$('#shTakeSt').textContent.startsWith('3')"); z.screenshot(path='/tmp/claude-0/s/936697062363/scratchpad/ui/pics2.png'); check('offers to fill the gaps','(3)' in z.inner_text('#shAll')); z.click('#dPics [data-close]'); z.wait_for_timeout(500)
        z.evaluate("selectNode('femur')"); check('shown on the page of the structure',z.locator('#shp [data-shp]').count()==1 and not z.evaluate("(N.femur.images||[]).length")); z.click('#shp [data-shp]'); check('taken over with source',z.evaluate("N.femur.images[0].credit")=='k' and z.locator('#shp img').count()==0)
        z.evaluate("selectNode('tibia')"); z.click('#shp [data-shx]'); check('unsuitable: gone for me',z.locator('#shp img').count()==0); z.evaluate("showMore();openPics()"); z.wait_for_timeout(300); check('and not in the bulk offer','(1)' in z.inner_text('#shAll')); z.click('#shAll'); z.wait_for_function("$('#shMsg').textContent.startsWith('1')"); check('gaps filled in one go',z.evaluate("N.ulna.images.length")==1)
        z.evaluate("()=>{shPics={'"+SK+"':{'n:humerus':[{url:'https://evil.example/x.jpg'},{url:'"+W('Q')+"',caption:'<img src=x onerror=window.__x=1>'}]}};$('#dPics').close();selectNode('humerus')}"); z.wait_for_timeout(300); check('foreign text is harmless, foreign hosts are ignored',z.locator('#shp figure').count()==1 and z.evaluate("window.__x")is None)
        a.uncheck('#shGive'); a.wait_for_function("shSum===''"); check('withdrawn: gone for others',pics()=={}); check('what was taken stays',z.evaluate("t=>lib[t].data.nodes.find(n=>n.id==='femur').images.length",SK)==1)
        until(g,"shGive===false"); g.wait_for_timeout(1500); check('second device does not bring it back',pics()=={}); check('window fits',a.evaluate("$('#dPics').scrollWidth<=$('#dPics').clientWidth+1"))
        g.evaluate("showMore();openPics()"); g.evaluate("$('#shBox').open=true"); g.wait_for_timeout(300); g.screenshot(path='/tmp/claude-0/s/936697062363/scratchpad/ui/pics3.png'); check('nothing English in the German window',not re.search(r'\b(the|your|Share|pictures|Others)\b',g.inner_text('#dPics')),g.inner_text('#dPics'))
        # old server: does not know waiting, answers at once
        n=[]; g.evaluate("()=>{if(clWA)clWA.abort()}"); g.route(C+'/*wait=25',lambda r:(n.append(1),r.fulfill(status=204,headers={'access-control-allow-origin':'*','access-control-expose-headers':'x-version','x-version':g_ver[0]}))); g_ver=[g.evaluate("cloud.ver")]; g.wait_for_timeout(7000); check('old server: asked calmly, not in a rush',len(n)<=2,len(n))
        z.evaluate("CLOUD_URL='http://127.0.0.1:9/x'"); z.evaluate("()=>{shTake=false;return shStart()}"); check('without the server no button',z.evaluate("$('#mPics').hidden")); check('no page errors',not je,je); b.close()
finally:
    srv.terminate(); web.shutdown()
print('FAILED:',errs if errs else 'none')
