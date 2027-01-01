"""Collection of the app: free pictures that stand in while an entry has no own one, never mixed with the user's pictures.
Run: python3 tests/test_app_pictures.py   (nothing goes out, pictures are answered here)"""
import base64, functools, http.server, json, re, subprocess, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra)[:300] if extra!='' else ''))
    if not cond: errs.append(name)
load=lambda f:json.loads((APP.parent/'buecher'/f).read_text(encoding='utf-8')); en,de,ix=load('zugaben/bilder-en.json')['pics'],load('zugaben/bilder-de.json')['pics'],load('index.json')
T='Human Cardiovascular System'; ds={e['title']:load(e['file']) for e in ix['datasets']}
flat=lambda p:[(t,k,i) for t,o in p.items() for k,l in o.items() for i in l]
check('both languages: same pictures, all entries exist',[(t,k,i['url'],i['credit'],i.get('many')) for t,k,i in flat(en)]==[(t,k,i['url'],i['credit'],i.get('many')) for t,k,i in flat(de)] and all(k[2:] in {n['id'] for n in ds[t]['nodes']} for t,k,_ in flat(en)),len(flat(en)))
check('every picture: caption, author, free licence, direct address',all(i['caption'] and re.fullmatch(r'Wikimedia Commons, .{2,}, (CC0|CC BY(-SA)? \d\.\d( JP| fr| igo)?|Public domain)',i['credit']) and i['url'].startswith('https://upload.wikimedia.org/wikipedia/commons/') for _,_,i in flat(en)))
check('catalog knows the collection',ix['pictures']['count']==len(flat(en)) and ix['pictures']['de']['file']=='zugaben/bilder-de.json')
check('datasets themselves stay free of pictures',not any(n.get('images') for d in ds.values() for n in d['nodes']+d['edges']))
one=[k[2:] for t,k,i in flat(en) if t==T and not i.get('many')]; many=[k for k in en[T] if all(i.get('many') for i in en[T][k])]
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(); cx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=cx.new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    down=[True]; asked=[]
    pg.route('https://*.wikimedia.org/**',lambda r:(asked.append(r.request.url),r.fulfill(status=429,body='')) if down[0] else r.fulfill(status=200,body=PNG,headers={'content-type':'image/png','access-control-allow-origin':'*'})); pg.route('https://insel.tsoo.de/**',lambda r:r.abort())
    pg.goto('http://127.0.0.1:%d/learning-app/de.html'%srv.server_address[1]); pg.wait_for_selector('html[data-ready]'); pg.wait_for_function("catItems.length>0"); ev("FUZZ=false;extraQ=true;CLOUD_URL='http://127.0.0.1:9/x'"); ev("getAll()"); pg.wait_for_function("Object.keys(lib).length===21&&!getting"); ev("t=>{switchTo(t)}",T)
    check('loaded together with the datasets, in German',ev("t=>apDoc[t]['n:neutrophils'][0].caption",T)==de[T]['n:neutrophils'][0]['caption'])
    pg.wait_for_function("!imgJob&&imgLast&&imgLast.failed>40"); pg.wait_for_timeout(300); check('source throttles: no message, only a few attempts',not re.search('Bild|image',pg.inner_text('#toast')) and 0<len({x for x in asked if 'upload' in x})<=6,len(asked)); down[0]=False
    fig=lambda s:pg.locator(s+' figure').count()
    # Gleiches in zwei Büchern zeigt die Bilder beider: Die Zahlen werden darum erst gezählt
    N0,N1=ev("[picsOf(N.neutrophils).length,picsOf(N.monocytes).length]")
    ev("selectNode('neutrophils')"); check('on the page: from the app, with author and licence, own search still offered',fig('#apics')==N0 and 'Von der App' in pg.text_content('#apics') and 'CC0' in pg.inner_text('#apics') and pg.locator('#apics [data-act=sug]').count()==1 and 'Noch kein Bild' not in pg.inner_text('#detail'))
    check('the entry itself has no picture',ev("!(N.neutrophils.images||[]).length&&!lib[curTitle].data.nodes.some(n=>(n.images||[]).length)"))
    q="id=>questions(id,true).filter(q=>q.t==='img').length"
    check('asked: clear pictures yes, labelled ones never',all(ev(q,i)==1 for i in one if i!='heart') and not any(ev(q,k[2:]) for k in many if ev('id=>picsOf(N[id]).every(i=>i.many)',k[2:])),one)
    check('card front only with clear pictures, back shows any',ev("quizPic(N.cardiac_cycle)")is None and 'data-img' in ev("cardBack(cardList('all').find(c=>c.key==='n:cardiac_cycle'))"))
    ev("prefetchImages()"); pg.wait_for_function("!imgJob"); u=[i['url'] for t,_,i in flat(en) if t==T]; check('saved for offline like own ones',ev("async l=>{for(const u of l)if(!await imgHas(u))return false;return true}",u)); check('and not counted as unused',ev("async()=>(await imgUnused()).unused.length")==0)
    check('sharing passes on only own pictures',ev("Object.keys(shMine()).length")==0)
    ev("(()=>{N.neutrophils.images=[{url:'https://upload.wikimedia.org/own.png',caption:'mein Bild',credit:''}];persist();selectNode('neutrophils')})()"); check('an own picture comes first, the one of the app stays below',ev("quizPic(N.neutrophils).url").endswith('own.png') and ev("[...document.querySelectorAll('#detail figure img')].map(x=>x.dataset.u)")[0].endswith('own.png') and fig('#apics')==N0)
    ev("(()=>{N.neutrophils.images=[];persist();selectNode('neutrophils')})()"); pg.locator('#apics [data-shp]').first.click(); check('taken over: now an own one, shown once',ev("N.neutrophils.images.length")==1 and fig('#apics')==N0-1)
    ev("(()=>{N.neutrophils.images=[];persist();selectNode('neutrophils')})()"); check('removed again: back to the one of the app',fig('#apics')==N0)
    while pg.locator('#apics [data-grx]').count(): pg.locator('#apics [data-grx]').first.click(); pg.wait_for_timeout(200)
    check('not suitable: gone here, on cards and in questions',pg.locator('#apics').count()==0 and ev("picsOf(N.neutrophils).length")==0 and ev(q,'neutrophils')==0 and 'Noch kein Bild' in pg.inner_text('#detail'))
    ev("(async()=>{await updateDataset(curTitle,parseDataset(await fetchDataset(catItems.find(e=>e.title===curTitle))),'x')})()"); check('an update of the dataset does not bring it back',ev("picsOf(N.neutrophils).length")==0)
    pg.wait_for_timeout(400); pg.reload(); pg.wait_for_selector('html[data-ready]'); check('kept after a restart',ev("!!apDoc&&picsOf(N.neutrophils).length===0&&picsOf(N.monocytes).length==="+str(N1)))
    ev("openImgSt()"); check('switch is on',pg.is_checked('#apOn')); pg.uncheck('#apOn'); ev("$('#dImgSt').close()"); pg.wait_for_timeout(500); ev("selectNode('monocytes')"); check('switched off: nothing from the app anywhere',pg.locator('#apics').count()==0 and ev("data.nodes.every(n=>!picsOf(n).length)")); ev("apSet(true)"); check('and on again',ev("picsOf(N.monocytes).length")==N1)
    ev("""()=>{apDoc={[curTitle]:{'n:monocytes':[{url:'https://evil.example/x.png',caption:'x'},{url:'https://upload.wikimedia.org/wikipedia/a.png',caption:'<img src=x onerror=window.__x=1>',credit:5}]}};selectNode('monocytes')}"""); pg.wait_for_timeout(200); check('foreign addresses are ignored, texts are harmless',fig('#apics')==1 and not ev("window.__x"))
    ev("()=>{apDoc=null;apSha=''}"); ev("loadPics()"); pg.wait_for_timeout(300); pg.click('[data-tab=o]'); pg.click('#bFlt'); pg.click('[data-tf=img]'); pg.wait_for_function("document.querySelectorAll('#tree .pgr img:not([src])').length===0"); n=ev("data.nodes.filter(n=>picsOf(n).length).length")
    check('filter shows the pictures themselves, one tile per structure, no names without picture',pg.locator('#tree .pgr button').count()==n and pg.locator('#tree .tr').count()==0 and pg.locator('#tree .pgr img[src]').count()==n,n)
    pg.evaluate("$('#tree').scrollTop=900"); pg.locator('#tree [data-go=neutrophils], #tree [data-go=eosinophils]').first.click(); pg.wait_for_timeout(300); check('a tap opens the structure',ev("curView.k")=='n'); pg.go_back(); pg.wait_for_timeout(400); check('and back leads to the same place',pg.locator('#tree .pgr').is_visible() and ev("$('#tree').scrollTop")>300)
    pg.click('[data-tf=img]'); check('off: the outline is back',pg.locator('#tree .pgr').count()==0 and pg.locator('#tree .tr').count()>5); ev("(()=>{apDoc={[T]:apDoc[T]};netVer++;openDeck('Common Diseases')})()".replace("[T]:apDoc[T]","'"+T+"':apDoc['"+T+"']")); pg.wait_for_timeout(300); pg.click('[data-tf=img]'); check('dataset without pictures says so and leads to those that have some','noch keine Bilder' in pg.inner_text('#tree')); pg.click('#tree [data-open="'+T+'"]'); pg.wait_for_timeout(400); check('one tap further there they are',ev("curTitle")==T and pg.locator('#tree .pgr button').count()==ev("data.nodes.filter(n=>picsOf(n).length).length"))
    ev("switchTo('Human Skeletal System')"); check('same German name, different thing: the end of a bone is not the pineal gland',ev("alsoIn(N.epiphysis).every(x=>x.n.id!=='pineal_gland')&&!picsOf(N.epiphysis).length")); ev("t=>switchTo(t)",T)
    t=ev("()=>{netVer++;const a=performance.now();data.nodes.forEach(picsOf);return performance.now()-a}"); check('fast',t<300,round(t)); check('no page overflow',ev("document.documentElement.scrollWidth<=390")); check('no script errors',not je,je); b.close()
print('FAILED:',errs or 'none')
if errs: sys.exit(1)
