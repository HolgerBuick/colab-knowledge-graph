"""Image suggestions from Wikidata, Wikimedia Commons and Openverse (all mocked: the work environment cannot reach them).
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
def wd(r):
    u=r.request.url
    if 'wbsearchentities' in u: calls.append('wdsearch'); r.fulfill(status=200,headers=CORS,body=json.dumps({'search':[{'id':'Q1'}]}))
    else: calls.append('wdget'); r.fulfill(status=200,headers=CORS,body=json.dumps({'entities':{'Q1':{'labels':{'en':{'value':'brain'}},'claims':{'P18':[{'mainsnak':{'datavalue':{'value':'Human brain.jpg'}}},{'mainsnak':{'datavalue':{'value':'Brain.tif'}}}]}}}}))
def ov(r):
    calls.append('openverse'); r.fulfill(status=200,headers=CORS,body=json.dumps({'results':[{'id':'abc','title':'Brain | scan','thumbnail':'https://api.openverse.org/v1/images/abc/thumb/','creator':'Bob','license':'by','license_version':'2.0','source':'flickr','filetype':'jpg','foreign_landing_url':'https://flickr.com/p/1'},{'id':'tif','title':'x','thumbnail':'https://api.openverse.org/v1/images/tif/thumb/','filetype':'tiff'}]}))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.route('https://commons.wikimedia.org/w/api.php**',commons)
    pg.route('https://www.wikidata.org/w/api.php**',wd)
    pg.route('https://api.openverse.org/v1/images/?**',ov)
    for pat in ['https://upload.wikimedia.org/**','https://commons.wikimedia.org/wiki/**','https://api.openverse.org/v1/images/*/thumb/']:
        pg.route(pat,lambda r:r.fulfill(status=200,body=PNG,headers={'content-type':'image/png','access-control-allow-origin':'*'}))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    pg.click('[data-wel]'); pg.set_input_files('#file',[str(BRAIN)]); pg.wait_for_function("document.querySelector('#title').textContent.length>0")
    pg.wait_for_timeout(800); pg.evaluate("selectNode('a')"); pg.wait_for_selector('[data-act=sug]'); pg.click('[data-act=sug]'); pg.wait_for_selector('#sgrid .sgb')
    its=pg.evaluate("sugItems")
    check('all three sources queried',set(calls)>={'commons','wdsearch','wdget','openverse'},calls)
    check('Wikidata result first (P18 only, no .tif)',its[0]['src']=='wikidata' and 'Human_brain.jpg' in its[0]['url'] and sum(1 for x in its if x['src']=='wikidata')==1,[x['src'] for x in its])
    check('Commons result has author and licence',any(x['src']=='commons' and 'Ann' in x['credit'] and 'CC BY-SA' in x['credit'] for x in its))
    ovr=[x for x in its if x['src']=='openverse']
    check('Openverse: one hit (tiff dropped), licence, author and landing page in the credit, no | characters',len(ovr)==1 and 'CC BY 2.0' in ovr[0]['credit'] and 'Bob' in ovr[0]['credit'] and 'flickr.com' in ovr[0]['credit'] and '|' not in ovr[0]['credit']+ovr[0]['caption'],ovr)
    check('source name shown under each picture',pg.locator('#sgrid .sgb em').count()==len(its))
    # attach an Openverse picture
    idx=[i for i,x in enumerate(its) if x['src']=='openverse'][0]
    pg.click('[data-sug="%d"]'%idx); pg.wait_for_timeout(300)
    im=pg.evaluate("(selId?N[selId]:null).images")
    check('picture is attached with credit',len(im)==1 and im[0]['url'].startswith('https://api.openverse.org/') and 'Openverse' in im[0]['credit'],im)
    # single source and failing source
    calls.clear()
    pg.evaluate('openSug()'); pg.wait_for_selector('#sgrid .sgb'); pg.wait_for_timeout(500); calls.clear(); pg.select_option('#sSrc','openverse'); pg.wait_for_timeout(500)
    check('single source: only Openverse is asked',calls==['openverse'],calls)
    pg.unroute('https://api.openverse.org/v1/images/?**'); pg.route('https://api.openverse.org/v1/images/?**',lambda r:r.abort())
    pg.select_option('#sSrc','all'); pg.wait_for_timeout(800)
    check('one source down: others still shown with a note','Not reachable: Openverse' in pg.inner_text('#sstat') and pg.locator('#sgrid .sgb').count()>=2,pg.inner_text('#sstat'))
    check('no script errors',not je,je)
    b.close()
print('FAILED:',errs if errs else 'none')
