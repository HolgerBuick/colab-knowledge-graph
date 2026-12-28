"""Saving online: real server (server/lernstand.mjs), two devices, encryption, merging, conflicts, errors, German page.
Run: python3 tests/test_cloud.py (needs node)"""
import functools,hashlib,http.client,http.server,json,os,re,subprocess,tempfile,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra)[:300] if extra!='' else ''))
    if not cond: errs.append(name)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
web=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=web.serve_forever,daemon=True).start(); U='http://127.0.0.1:%d/learning-app/'%web.server_address[1]
tmp=tempfile.mkdtemp(); D=Path(tmp)/'s'
srv=subprocess.Popen(['node',str(APP/'server/lernstand.mjs')],env={**os.environ,'PORT':'0','DIR':str(D)},stdout=subprocess.PIPE,text=True); port=int(srv.stdout.readline().split()[1]); C='http://127.0.0.1:%d/api/lernstand'%port
def rq(m,path,body=None,ver=None):
    c=http.client.HTTPConnection('127.0.0.1',port); c.request(m,'/api/lernstand'+path,body,{'x-version':ver} if ver else {}); r=c.getresponse(); b=r.read(); return r.status,b,r.getheader('x-version')
try:
    # server alone
    i='/'+'a'*64; check('server: is there',rq('GET','')[1]==b'ok'); check('server: unknown and bad names',rq('GET',i)[0]==404 and rq('GET','/../../etc/passwd')[0] in(400,404) and rq('GET','/abc')[0]==400)
    check('server: first save needs "new"',rq('PUT',i,b'x')[0]==409); s,_,v=rq('PUT',i,b'one','new'); check('server: saves',s==204 and rq('GET',i)[1:]==(b'one',v)); check('server: a second "new" is refused',rq('PUT',i,b'two','new')[0]==409)
    s,_,v2=rq('PUT',i,b'two',v); check('server: next version',s==204 and v2!=v and rq('PUT',i,b'old',v)[0]==409); check('server: unchanged answers without data',rq('GET',i,ver=v2)[0]==204); check('server: too large',rq('PUT',i,b'x'*4100000,v2)[0]==413); check('server: delete',rq('DELETE',i)[0]==204 and rq('GET',i)[0]==404)
    n=[rq('PUT','/'+hashlib.sha256(str(k).encode()).hexdigest(),b'x','new')[0] for k in range(25)]; check('server: many new saves from one address are stopped',n.count(429)>0 and n[0]==204,n.count(429))
    srv.terminate(); srv.wait(); srv=subprocess.Popen(['node',str(APP/'server/lernstand.mjs')],env={**os.environ,'PORT':str(port),'DIR':str(D)},stdout=subprocess.PIPE,text=True); srv.stdout.readline(); check('server: data survive a restart',rq('GET','/'+hashlib.sha256(b'0').hexdigest())[1]==b'x')
    for f in D.iterdir(): f.unlink()
    with sync_playwright() as pw:
        b=pw.chromium.launch(); je=[]
        def dev(page='index.html',all_=True):
            cx=b.new_context(viewport={'width':390,'height':800},service_workers='block',locale='en-GB'); p=cx.new_page(); p.on('pageerror',lambda e:je.append(str(e))); p.add_init_script('window.__c=%s'%json.dumps(C))
            # the app's own address of the server is replaced by the local one; nothing goes out
            p.route('https://insel.tsoo.de/**',lambda r:r.abort())
            p.goto(U+page); p.wait_for_selector('html[data-ready]'); p.evaluate("CLOUD_URL=__c;CL_LIVE=false"); p.wait_for_function("catItems.length>0")
            if all_: p.evaluate("getAll()"); p.wait_for_function("Object.keys(lib).length===17&&!getting")
            return p
        SK='Human Skeletal System'
        a=dev(); ev=a.evaluate; ev("t=>switchTo(t)",SK); ev("FUZZ=false")
        ev("()=>{cardList('all').slice(0,30).forEach(c=>{P().cards[c.key]=schedule(null,4)});saveStudy(new Set(['humerus','femur']));hist[dayKey()]=30;kvSet('hist',hist);srs.newPerDay=7;kvSet('srs',srs);saveProg()}")
        ev("()=>{selectNode('femur');N.femur.note='geheime Notiz';data.nodes.push({id:'own1',name:'My bone',parent:'humerus',etymology:'',function:'mine',note:'',images:[]});index();persist();showToday()}")
        # never without being asked
        check('nothing is sent without a code',not list(D.iterdir()))
        a.click('[data-tab=m]'); a.click('#more [data-m=save]'); a.wait_for_selector('#cl_box:not([hidden])'); a.click('[data-cl=new]'); a.wait_for_function("cloud&&cloud.at>0&&!clBusy"); a.wait_for_timeout(100)
        code=ev("clShow(cloud.code)"); check('code shown',re.fullmatch(r'([A-Z2-9]{4}-){3}[A-Z2-9]{4}',code) and code in a.inner_text('#dSave') and 'Saved online' in a.inner_text('#dSave')); a.screenshot(path='/tmp/cloud1.png')
        f=list(D.iterdir()); raw=f[0].read_bytes(); check('one file, unreadable, without the code',len(f)==1 and b'geheim' not in raw and b'femur' not in raw and code.replace('-','').encode() not in raw,len(raw)); check('small: only own things, no catalog texts',len(raw)<20000,len(raw))
        ev("(async()=>{await cloudSync()})()"); check('nothing new: nothing written',f[0].read_bytes()==raw)
        # second device, empty, German
        g=dev('de.html',False); g.evaluate("showEmpty()"); g.wait_for_selector('#welCloud:not([hidden])'); g.click('#welCloud .lk'); g.wait_for_selector('#cl_box:not([hidden])'); g.click('[data-cl=code]')
        g.fill('#cl_code','ABCD'); g.click('[data-cl=join]'); check('typing error is explained','16 Buchstaben' in g.inner_text('#cl_msg')); g.fill('#cl_code','ABCD-ABCD-ABCD-ABCD'); g.click('[data-cl=join]'); g.wait_for_function("document.querySelector('#cl_msg').textContent.includes('gibt es nicht')"); check('unknown code: nothing is changed',g.evaluate("cloud===null&&!Object.keys(lib).length"))
        g.fill('#cl_code',code.lower().replace('-',' ')); g.click('[data-cl=join]'); g.wait_for_function("cloud&&cloud.at>0&&!clBusy",timeout=60000); g.wait_for_timeout(300); g.screenshot(path='/tmp/cloud2.png')
        G=g.evaluate; G("t=>switchTo(t)",SK)
        check('second device: progress, list, history, settings',G("Object.keys(P().cards).length")==30 and G("[...studySet()].sort()")==['femur','humerus'] and G("hist[dayKey()]")==30 and G("srs.newPerDay")==7)
        check('second device: note, own structure; German text stays German',G("N.femur.note")=='geheime Notiz' and G("N.own1.name")=='My bone' and G("N.femur.name")=='Oberschenkelknochen',G("N.femur.name"))
        check('nothing English in the dialog',not re.search(r'\b(the|your|online copy|Save)\b',g.inner_text('#dSave')),g.inner_text('#dSave')); g.keyboard.press('Escape'); g.wait_for_timeout(500)
        syA=lambda:ev("(async()=>await cloudSync())()"); syG=lambda:G("(async()=>await cloudSync())()")
        syG(); syA(); syG(); r1=f[0].read_bytes(); syA(); syG(); syA(); check('both level: no writing back and forth',f[0].read_bytes()==r1); check('English text stays English',ev("N.femur.name")=='Femur',ev("N.femur.name"))
        # both learn, offline from each other
        ev("()=>{cardList('all').slice(30,40).forEach(c=>{P().cards[c.key]=schedule(null,4)});saveProg()}"); G("()=>{cardList('all').slice(40,45).forEach(c=>{P().cards[c.key]=schedule(null,4)});saveProg()}"); syA(); syG(); syA()
        check('both learned: nothing lost',ev("Object.keys(P().cards).length")==45 and G("Object.keys(P().cards).length")==45,(ev("Object.keys(P().cards).length"),G("Object.keys(P().cards).length")))
        # at the same moment: two writers
        ev("()=>{P().cards['n:zz1']=schedule(null,4)}"); G("()=>{P().cards['n:zz2']=schedule(null,4)}"); ev("window.__p=cloudSync();0"); G("window.__p=cloudSync();0"); ok=(ev("__p"),G("__p")); syA(); syG(); check('at the same moment: both arrive',all(ok) and ev("!!P().cards['n:zz2']") and G("!!P().cards['n:zz1']"),ok)
        # changes, removal, conflicts
        ev("()=>{N.femur.note='neu';data.nodes=data.nodes.filter(n=>n.id!=='own1');index();persist();const s=studySet();s.delete('femur');saveStudy(s);srs.goal=55}"); syA(); G("showToday()"); syG()
        check('changed note, removed structure and shorter list arrive',G("N.femur.note")=='neu' and G("!N.own1") and G("[...studySet()]")==['humerus'] and G("srs.goal")==55,(G("N.femur.note"),G("[...studySet()]")))
        ev("()=>{N.tibia.note='von A';persist()}"); G("()=>{N.tibia.note='von B';persist()}"); syA(); syG(); syA(); x=(ev("N.tibia.note"),G("N.tibia.note")); check('both changed the same note: both texts stay',x[0]==x[1] and 'von A' in x[0] and 'von B' in x[0],x)
        ev("()=>{N.tibia.note='';persist()}"); syA(); syG(); check('an emptied note stays empty',G("N.tibia.note")==''); syA(); check('also on the first device',ev("N.tibia.note")=='')
        ev("()=>{data.nodes=data.nodes.filter(n=>n.id!=='patella');index();persist()}"); syA(); syG(); check('a deleted catalog entry goes on both',G("!N.patella"))
        # running session is left alone, change comes later
        G("showLearn()"); ev("()=>{N.fibula.note='spaeter';persist()}"); syA(); syG(); check('a running session is not disturbed',G("curView.k")=='l' and G("N.fibula.note")==''); syA(); check('and the change is not lost',ev("N.fibula.note")=='spaeter'); G("showToday()"); syG(); check('it arrives afterwards',G("N.fibula.note")=='spaeter')
        # own dataset
        ev("d=>addDataset(d)",{'meta':{'title':'Mine | A'},'nodes':[{'id':'a','name':'A'}],'edges':[]}); syA(); syG(); check('own dataset arrives',G("!!lib['Mine | A']")); ev("()=>{delete lib['Mine | A'];kvDel('g:Mine | A')}"); syA(); syG(); check('deleted on one: the other keeps its copy',G("!!lib['Mine | A']")); syA(); check('and it does not come back',ev("!lib['Mine | A']"))
        ev("()=>{delete lib['Cell Biology'];kvDel('g:Cell Biology')}"); G("()=>{const d=clone(lib['Cell Biology'].data);d.nodes[0].note='zell';lib['Cell Biology'].data=d;kvSet('g:Cell Biology',lib['Cell Biology'])}"); syG(); syA(); syG(); check('a dataset missing on one device: its notes stay online',G("lib['Cell Biology'].data.nodes[0].note")=='zell'); ev("getAll()"); a.wait_for_function("lib['Cell Biology']&&!getting"); syA(); check('and come when it is loaded again',ev("lib['Cell Biology'].data.nodes[0].note")=='zell')
        # reset
        ev("()=>{prog[curTitle]={study:P().study,reset:Date.now()};saveProg()}"); syA(); syG(); syA(); check('reset counts on both',ev("Object.keys(P().cards||{}).length")==0 and G("Object.keys(P().cards||{}).length")==0)
        # restart, offline, wake up
        a.reload(); a.wait_for_selector('html[data-ready]'); ev("CL_LIVE=false"); check('code survives a restart',ev("cloud&&clShow(cloud.code)")==code); ev("CLOUD_URL='http://127.0.0.1:9/x'"); check('server away: app works on, no loss',syA() is False and ev("clErr")=='net' and ev("Object.keys(lib).length")==17); ev("openSave()"); check('and says so','tries again' in a.inner_text('#dSave')); ev("CLOUD_URL=__c"); a.click('[data-cl=now]'); a.wait_for_function("!clBusy&&!clErr"); check('works again','Saved online:' in a.inner_text('#dSave'))
        # an own dataset with the name of a catalog topic, deleted and replaced by the one of the app: the old one stays away
        BC='Biochemistry'; old={'meta':{'title':BC},'nodes':[{'id':'g%d'%i,'name':'Old %d'%i} for i in range(20)],'edges':[]}
        drop="async t=>{delete lib[t];await kvDel('g:'+t)}"; again="async t=>{const e=catItems.find(e=>e.title===t);await addDataset(parseDataset(await fetchDataset(e)),e.sha1)}"; cnt="t=>lib[t].data.nodes.length"
        a.wait_for_function("catItems.length>0"); ev(drop,BC); ev("d=>addDataset(d)",old); syA(); ev(drop,BC); ev(again,BC); full=ev(cnt,BC); syA(); syA(); check('replaced by the topic of the app: the deleted old one does not come back',full>400 and ev(cnt,BC)==full,(full,ev(cnt,BC))); syG(); syA(); check('and stays away after the other device synced',ev(cnt,BC)==full,ev(cnt,BC))
        # the state left by the earlier error: old contents inside the entry of the app, so everything else counts as deleted
        ev("([t,d])=>{lib[t]={...lib[t],data:d};return kvSet('g:'+t,lib[t])}",[BC,old]); syA(); ev(drop,BC); ev(again,BC); syA(); syA(); check('a copy spoilt before is repaired by deleting and adding once',ev(cnt,BC)==full,(full,ev(cnt,BC)))
        ev("()=>{const d=lib['Biochemistry'].data;d.nodes[0].note='bleibt'}"); syA(); ev(drop,BC); ev(again,BC); syA(); check('own notes still come back after adding again',ev("lib['Biochemistry'].data.nodes[0].note")=='bleibt'); syG()
        # broken data
        good=f[0].read_bytes(); f[0].write_bytes(good[:-5]+b'xxxxx'); check('damaged copy: nothing taken, nothing overwritten',syA() is False and f[0].read_bytes()!=good); f[0].write_bytes(good)
        check('the code is not in the backup file',code.replace('-','') not in ev("backupText()"))
        a.click('#cl_in summary'); a.click('[data-cl=del]'); a.click('#askYes'); a.wait_for_function("cloud===null"); check('deleted online, progress stays here',not list(D.iterdir()) and ev("Object.keys(lib).length")==17)
        check('dialog fits',ev("document.querySelector('#dSave').scrollWidth<=document.querySelector('#dSave').clientWidth+1"))
        # picture links: a device without any never empties the others
        img=lambda n:{'url':'https://upload.wikimedia.org/%s.jpg'%n,'caption':'','credit':''}; pics=lambda p,i='tibia':sorted(x['url'][-5] for x in p.evaluate("i=>JSON.parse(ownMap()['x|Human Skeletal System|n:'+i]||'{}').images||[]",i))
        st=lambda p:(p.evaluate("window.__p=cloudSync();0"),p.evaluate("__p"))[1]
        p1=dev(); p1.evaluate("t=>switchTo(t)",SK); p1.evaluate("l=>{l.forEach(([i,m])=>{N[i].images=[m]});persist();showMore();openSave()}",[['tibia',img('A')],['femur',img('B')],['patella',img('C')],['ulna',img('D')]]); p1.wait_for_selector('#cl_box:not([hidden])'); p1.click('[data-cl=new]'); p1.wait_for_function("cloud&&cloud.at>0&&!clBusy"); cd=p1.evaluate("cloud.code")
        p2=dev(); p2.evaluate("t=>switchTo(t)",SK); p2.evaluate("m=>{N.tibia.images=[m];persist();showMore();openSave()}",img('E')); p2.wait_for_selector('#cl_box:not([hidden])'); p2.click('[data-cl=code]'); p2.fill('#cl_code',cd); p2.click('[data-cl=join]'); p2.wait_for_function("cloud&&cloud.at>0&&!clBusy"); st(p1)
        check('new device: links of the server arrive, none is lost',all(pics(x,i)==[l] for x in (p1,p2) for i,l in (('femur','B'),('patella','C'),('ulna','D'))))
        check('both have a picture at the same place: both stay',pics(p1)==pics(p2)==['A','E'],(pics(p1),pics(p2)))
        p2.evaluate("async t=>{delete lib[t];await kvDel('g:'+t);const e=catItems.find(e=>e.title===t),d=parseDataset(await fetchDataset(e));d.meta.title=t;await addDataset(d,e.sha1);load(clone(lib[t].data),true);showToday()}",SK); check('dataset fetched again: empty at first',pics(p2)==[])
        ok=[st(p2),st(p1)]; check('and the links come back instead of vanishing everywhere',ok==[True,True] and all(pics(x,i) for x in (p1,p2) for i in ('tibia','femur','patella','ulna')),[pics(p1),pics(p2)])
        p1.evaluate("()=>{N.ulna.images=[];persist()}"); st(p1); st(p2); check('a picture removed on purpose is removed on both',pics(p2,'ulna')==[] and pics(p2,'femur')==['B'])
        # small file, and back on an empty app
        t=p1.evaluate("backupText()"); check('the file holds only own things',len(t)<60000,len(t)); f3=Path(tmp)/'sicherung.txt'; f3.write_text(t)
        p3=dev(all_=False); p3.evaluate("showMore();openSave()")
        with p3.expect_file_chooser() as fc: p3.click('#dSave [data-m=restore]')
        fc.value.set_files(str(f3)); p3.wait_for_function("document.querySelector('#toast').textContent.includes('Backup restored')",timeout=60000); check('file on an empty app: datasets, links and progress are back',p3.evaluate("Object.keys(lib).length")==17 and pics(p3)==['A','E'] and pics(p3,'femur')==['B'])
        p3.evaluate("t=>importTexts([{name:'x',text:t}])",json.dumps({**json.loads(t),'own':{}})); check('a file without links empties nothing',pics(p3,'femur')==['B'])
        # sending: a kind of file that Chrome on Android accepts; if it is refused, the file is saved instead
        p1.evaluate("()=>{window.__f=[];navigator.share=async o=>{__f.push([o.files[0].name,o.files[0].type]);if(window.__no)throw new DOMException('x','NotAllowedError')};markExport()}"); p1.evaluate("shareBackup()"); n=p1.evaluate("__f[0]"); check('sent as text file',n[0].endswith('.txt') and n[1]=='text/plain',n)
        with p1.expect_download() as dl: p1.evaluate("()=>{__no=1;shareBackup()}")
        check('refused: saved in Downloads instead',dl.value.suggested_filename.endswith('.json'))
        # server not there: no trace of it
        z=dev(all_=False); z.evaluate("CLOUD_URL='http://127.0.0.1:9/x';showEmpty()"); z.wait_for_timeout(400); z.evaluate("openSave()"); z.wait_for_timeout(400); check('without the server only the file is offered',not z.is_visible('#cl_box') and not z.is_visible('#welCloud') and z.is_visible('#dSave [data-m=backup]'))
        check('no page errors',not je,je); b.close()
finally:
    srv.terminate(); web.shutdown()
print('FAILED:',errs if errs else 'none')
