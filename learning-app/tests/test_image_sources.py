"""Image suggestions from Wikidata, Wikimedia Commons and Wellcome (all mocked: the work environment cannot reach them).
Run: python3 tests/test_image_sources.py"""
import json
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
import tempfile
BRAIN=Path(tempfile.mkdtemp())/'g.json'; BRAIN.write_text(json.dumps({'meta':{'title':'G'},'nodes':[{'id':'a','name':'Brain','function':'thinks'}],'edges':[]}))
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
CORS={'access-control-allow-origin':'*','content-type':'application/json'}
PNG=bytes.fromhex('89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000001e221bc330000000049454e44ae426082')
calls=[]
def commons(r):
    calls.append('commons'); r.fulfill(status=200,headers=CORS,body=json.dumps({'query':{'pages':{'1':{'index':1,'title':'File:Brain top.jpg','imageinfo':[{'thumburl':'https://upload.wikimedia.org/t1.png','url':'https://upload.wikimedia.org/o1.jpg','mime':'image/jpeg','extmetadata':{'Artist':{'value':'<b>Ann</b>'},'LicenseShortName':{'value':'CC BY-SA 4.0'}}}]}}}}))
def wp(r):
    calls.append('wikipedia:'+r.request.url[8:10]); im=lambda rep,t:{'title':t,'imagerepository':rep,'imageinfo':[{'thumburl':'https://upload.wikimedia.org/t2.png','url':'https://upload.wikimedia.org/o2.jpg','mime':'image/jpeg','extmetadata':{}}]}
    r.fulfill(status=200,headers=CORS,body=json.dumps({'query':{'pages':{'1':im('shared','File:Lobes.jpg'),'2':im('shared','File:Commons-logo.jpg'),'3':im('local','File:Unfree.jpg')}}}))
def wd(r):
    u=r.request.url
    if 'wbsearchentities' in u: calls.append('wdsearch'); r.fulfill(status=200,headers=CORS,body=json.dumps({'search':[{'id':'Q1'}]}))
    else: calls.append('wdget'); r.fulfill(status=200,headers=CORS,body=json.dumps({'entities':{'Q1':{'labels':{'en':{'value':'brain'}},'claims':{'P18':[{'mainsnak':{'datavalue':{'value':'Human brain.jpg'}}},{'mainsnak':{'datavalue':{'value':'Brain.tif'}}}]}}}}))
def ov(r):
    calls.append('wellcome'); r.fulfill(status=200,headers=CORS,body=json.dumps({'results':[{'id':'w1','thumbnail':{'url':'https://iiif.wellcomecollection.org/image/V1/info.json','license':{'id':'pdm','label':'Public Domain Mark'}},'source':{'id':'abc','title':'Brain | drawing','type':'Work'}},{'id':'w2','thumbnail':{'url':'https://iiif.wellcomecollection.org/image/V2/full/!200,200/0/default.jpg','license':{'id':'in-copyright','label':'In copyright'}},'source':{'id':'x','title':'closed'}}]}))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.route('https://commons.wikimedia.org/w/api.php**',commons)
    pg.route('https://*.wikipedia.org/w/api.php**',wp)
    pg.route('https://www.wikidata.org/w/api.php**',wd)
    pg.route('https://api.wellcomecollection.org/catalogue/v2/images**',ov)
    for pat in ['https://upload.wikimedia.org/**','https://commons.wikimedia.org/wiki/**','https://iiif.wellcomecollection.org/**']:
        pg.route(pat,lambda r:r.fulfill(status=200,body=PNG,headers={'content-type':'image/png','access-control-allow-origin':'*'}))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    pg.click('[data-wel]'); pg.set_input_files('#file',[str(BRAIN)]); pg.wait_for_function("document.querySelector('#title').textContent.length>0")
    pg.wait_for_timeout(800); pg.evaluate("selectNode('a')"); pg.wait_for_selector('[data-act=sug]'); pg.click('[data-act=sug]'); pg.wait_for_function("sugItems.length&&!document.querySelector('#sgrid .sgb.wait')&&document.querySelector('#sstat').textContent===''")
    its=pg.evaluate("sugItems")
    check('all sources queried',set(calls)>={'commons','wdsearch','wdget','wellcome','wikipedia:en'} and calls.count('commons')==2,calls)
    check('Wikidata result first (P18 only, no .tif)',its[0]['src']=='wikidata' and 'Human_brain.jpg' in its[0]['url'] and sum(1 for x in its if x['src']=='wikidata')==1,[x['src'] for x in its])
    check('Commons result has author and licence',any(x['src'] in('commons','drawings') and 'Ann' in x['credit'] and 'CC BY-SA' in x['credit'] for x in its))
    ovr=[x for x in its if x['src']=='wellcome']
    check('Wellcome: one hit (in-copyright dropped), licence and link in the credit, no | characters',len(ovr)==1 and 'Public Domain' in ovr[0]['credit'] and 'wellcomecollection.org/works/abc' in ovr[0]['credit'] and '|' not in ovr[0]['credit']+ovr[0]['caption'],ovr)
    check('Wellcome: thumb and big are real image URLs built from the info.json base',ovr[0]['thumb']=='https://iiif.wellcomecollection.org/image/V1/full/!320,320/0/default.jpg' and ovr[0]['url'].endswith('/image/V1/full/!800,800/0/default.jpg'),ovr)
    check('Wikipedia: pictures of the article, no logos, nothing unfree',[x['caption'] for x in its if x['src']=='wikipedia']==['Lobes'],its)
    check('the search field stays folded and has no focus (no keyboard)',not pg.is_visible('#sq') and pg.evaluate("document.activeElement.tagName")=='H3',pg.evaluate("document.activeElement.outerHTML.slice(0,80)"))
    check('source name shown under each picture',pg.locator('#sgrid .sgb em').count()==len(its))
    # attach an Wellcome picture
    idx=[i for i,x in enumerate(its) if x['src']=='wellcome'][0]
    pg.click('[data-sug="%d"]'%idx); pg.wait_for_timeout(300)
    im=pg.evaluate("(selId?N[selId]:null).images")
    check('picture is attached with credit',len(im)==1 and '!800,800' in im[0]['url'] and 'Wellcome' in im[0]['credit'],im)
    # single source and failing source
    calls.clear()
    pg.evaluate('openSug()'); pg.wait_for_selector('#sgrid .sgb'); pg.wait_for_timeout(500); calls.clear(); pg.click('#sMore summary'); pg.select_option('#sSrc','wellcome'); pg.wait_for_timeout(500)
    check('single source: only Wellcome is asked',calls==['wellcome'],calls)
    pg.unroute('https://api.wellcomecollection.org/catalogue/v2/images**'); pg.route('https://api.wellcomecollection.org/catalogue/v2/images**',lambda r:r.abort())
    pg.select_option('#sSrc','all'); pg.wait_for_timeout(800)
    check('one source down: others still shown with a note','Not reachable: Wellcome' in pg.inner_text('#sstat') and pg.locator('#sgrid .sgb').count()>=2,pg.inner_text('#sstat'))
    # no Search button: typing searches by itself, Enter searches at once
    check('no Search button any more',pg.locator('#bSug').count()==0)
    n0=len(calls); pg.fill('#sq','heart'); pg.wait_for_timeout(300)
    check('typing alone does not search at once (debounce)',len(calls)==n0,calls[n0:])
    pg.wait_for_timeout(1200)
    check('typing a new term searches by itself',len(calls)>n0,calls[n0:])
    n1=len(calls); pg.fill('#sq','liver'); pg.press('#sq','Enter'); pg.wait_for_timeout(300)
    check('Enter searches immediately',len(calls)>n1,calls[n1:])
    # slow answers: frames from the first moment, the window keeps its size, late pictures come at the end
    import threading
    pg.evaluate("()=>{$('#dSug').close();window.__r={};for(const [k,ms,n] of [['wikidata',2600,1],['wikipedia',300,2],['drawings',100,0],['commons',400,3],['wellcome',100,0]])IMG_SRC[k].run=()=>new Promise(r=>setTimeout(()=>r(Array.from({length:n},(_,i)=>({thumb:'https://upload.wikimedia.org/x.png',url:'https://upload.wikimedia.org/'+k+i+'.png',caption:k+i,credit:''}))),ms))}"); pg.wait_for_timeout(500)
    pg.evaluate("openSug()"); box=lambda:pg.evaluate("(()=>{const r=$('#dSug').getBoundingClientRect(),g=$('#sgrid').getBoundingClientRect();return [r.top,r.height,g.top].map(Math.round)})()"); pg.wait_for_timeout(60); b0=box(); w=pg.locator('.sgb.wait').count(); pg.wait_for_timeout(1700); n=pg.evaluate("sugItems.map(x=>x.caption)"); b1=box(); pg.wait_for_timeout(1300); m=pg.evaluate("sugItems.map(x=>x.caption)")
    check('frames first, window does not jump',w==6 and b0==b1==box(),(w,b0,b1,box())); check('slow source is added at the end',n==['wikipedia0','wikipedia1','commons0','commons1','commons2'] and m==n+['wikidata0'],(n,m))
    # many pictures on a phone: a swipe over the pictures scrolls, Close stays in sight and works (2026-12-26: the pictures swallowed the swipe)
    t=b.new_context(viewport={'width':390,'height':800},is_mobile=True,has_touch=True).new_page(); t.on('pageerror',lambda e:je.append(str(e))); t.goto(URL); t.wait_for_selector('html[data-ready]'); cdp=t.context.new_cdp_session(t)
    t.evaluate("()=>{for(const k in IMG_SRC)IMG_SRC[k].run=async()=>Array.from({length:12},(_,i)=>({thumb:'data:image/gif;base64,R0lGODlhAQABAAAAACw=',url:'https://upload.wikimedia.org/'+k+i+'.png',caption:k+i,credit:''}));N.zz={id:'zz',name:'Heart'};selE=null;selId='zz'}")
    for h in (800,360):
        t.set_viewport_size({'width':390,'height':h}); t.evaluate("openSug()"); t.wait_for_function("sugItems.length===60"); t.wait_for_timeout(300)
        touch=lambda k,y=None:cdp.send('Input.dispatchTouchEvent',{'type':k,'touchPoints':[] if y is None else [{'x':195,'y':y}]})
        top=lambda:t.evaluate("$('#sgrid .sgb').getBoundingClientRect().top"); y0=top(); y=h-100; touch('touchStart',y)
        for j in range(1,11): touch('touchMove',y-j*12); t.wait_for_timeout(16)
        touch('touchEnd'); t.wait_for_timeout(300); check(f'height {h}: a swipe over the pictures scrolls',top()<y0-60,(y0,top()))
        r=t.evaluate("(()=>{const r=$('#dSug [data-close]').getBoundingClientRect();return [r.top,r.bottom]})()"); check(f'height {h}: Close is in sight',0<r[0]<r[1]<h,r)
        t.tap('#dSug [data-close]'); check(f'height {h}: Close closes',not t.evaluate("$('#dSug').open")); t.wait_for_timeout(500)
    check('no script errors',not je,je)
    b.close()
print('FAILED:',errs if errs else 'none')
