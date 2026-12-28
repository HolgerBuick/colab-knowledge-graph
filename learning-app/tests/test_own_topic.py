"""Own topic with an AI: empty field, topic or document, request, answer, errors, German page. Run: python3 tests/test_own_topic.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra)[:300] if extra!='' else ''))
    if not cond: errs.append(name)
A={'meta':{'title':'Kniegelenk'},'nodes':[{'id':'knee','name':'Knee joint','parent':None,'function':'Largest joint of the body.'},{'id':'men','name':'Meniscus','parent':'knee','synonyms':['Knee cartilage'],'etymology':'Greek','function':'Spreads the load.'},{'id':'acl','name':'Cruciate ligament','parent':'knee','function':'Stops the shin from sliding.'}],'edges':[{'from':'men','to':'acl','name':'Load','function':'Shares the load.'}]}
with sync_playwright() as pw:
    b=pw.chromium.launch(); je=[]
    for page in ('index.html','de.html'):
        cx=b.new_context(viewport={'width':390,'height':800}); pg=cx.new_page(); pg.on('pageerror',lambda e:je.append(str(e)))
        pg.goto((APP/page).as_uri()); pg.wait_for_selector('html[data-ready]'); pg.evaluate("window.__c='';navigator.clipboard.writeText=async t=>{__c=t};0")
        de=page=='de.html'; print('--',page)
        pg.click('[data-tab=m]'); pg.click('#more [data-m=prompt]'); check('the field is empty',pg.input_value('#pt')=='' and pg.input_value('#pans')=='')
        pg.click('#bCopy'); check('nothing is copied without a topic',pg.evaluate("__c")=='' and ('Thema' if de else 'topic') in pg.inner_text('#pNext'),pg.inner_text('#pNext'))
        pg.fill('#pt','Knee "joint"'); pg.select_option('#ps','s'); pg.click('#bCopy'); t=pg.evaluate("__c"); check('request: topic, size, language','the topic "Knee "joint""' in t and 'about 20 nodes' in t and 'in %s, and everything a second time in %s'%(('German','English') if de else ('English','German')) in t and 'undefined' not in t and '<document>' not in t,t[:200])
        head=t[t.index('{"meta"'):t.index('Rules:')]; check('the pattern in the request is valid JSON with both languages',set(json.loads(head)['nodes'][0]['tr'])=={'en' if de else 'de'} and 'tr' in json.loads(head)['meta'] and 'tr' in json.loads(head)['edges'][0])
        pg.select_option('#pl','fr'); pg.click('#bCopy'); t=pg.evaluate("__c"); check('one other language',' in French.' in t and '"tr"' not in t and '"language":"French"' in t and pg.inner_text('#plTx')==''); json.loads(t[t.index('{"meta"'):t.index('Rules:')])
        check('sizes are named',pg.evaluate("[...$('#ps').options].map(o=>o.textContent.match(/\\d+/)[0]).join()")=='20,60,150'); pg.select_option('#pl','both')
        pg.click('[data-pk=doc]'); check('document: hint to attach the file',pg.is_visible('#pd') and not pg.is_visible('#pt') and ('Dokument' if de else 'attach') in pg.inner_text('#pNext'))
        pg.click('#bCopy'); t=pg.evaluate("__c"); check('request for an attached file','the attached document' in t and 'Use only what the document says' in t and '<document>' not in t)
        pg.fill('#pd','Lecture 3: the meniscus …'); pg.click('#bCopy'); t=pg.evaluate("__c"); check('pasted text is part of the request','<document>\nLecture 3: the meniscus …\n</document>' in t)
        pg.click('#bMake'); check('no answer: says so',pg.inner_text('#pErr')!=''); full=json.dumps(A)
        pg.fill('#pans','I cannot read the file.'); pg.click('#bMake'); check('no data in the answer: says so',pg.inner_text('#pErr')!='' and pg.is_visible('#dPrompt'))
        pg.fill('#pans',full[:-90]); pg.click('#bMake'); check('answer broken off: says what to do','JSON' in pg.inner_text('#pErr') and pg.evaluate("Object.keys(lib).length")==0,pg.inner_text('#pErr'))
        pg.fill('#pans',json.dumps({**A,'nodes':[{'name':'x'}]})); pg.click('#bMake'); pg.wait_for_function("$('#pErr').textContent"); check('entry without id: message, nothing saved',pg.evaluate("Object.keys(lib).length")==0,pg.inner_text('#pErr'))
        check('dialog fits',pg.evaluate("$('#dPrompt').scrollWidth<=$('#dPrompt').clientWidth+1"))
        pg.fill('#pans','Here you are:\n```json\n'+json.dumps(A,indent=1)+'\n```\nGood luck!'); pg.click('#bMake'); pg.wait_for_function("curTitle==='Kniegelenk'"); pg.wait_for_timeout(500)
        check('topic is there and open',not pg.is_visible('#dPrompt') and pg.is_visible('#tree') and 'Knee joint' in pg.inner_text('#tree') and pg.evaluate("data.nodes.length+data.edges.length")==4); check('cards can be learned',pg.evaluate("deckKeys(curTitle,'all').length")>=3,pg.evaluate("deckKeys(curTitle,'all').length"))
        pg.click('[data-tab=m]'); pg.click('#more [data-m=prompt]'); check('next time all fields are empty again',pg.input_value('#pt')==pg.input_value('#pd')==pg.input_value('#pans')==''); cx.close()
    # ---- a topic in two languages: changes with the app, back and forth without loss
    import http.server,threading,functools
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(s,*a): pass
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start(); base='http://127.0.0.1:%d/learning-app/'%srv.server_port
    B={'meta':{'title':'Das Knie','language':'German','description':'Kurz.','tr':{'en':{'title':'The knee','description':'Short.'}}},
       'nodes':[{'id':'k','name':'Kniegelenk','parent':None,'function':'Größtes Gelenk.','synonyms':['Articulatio genus'],'tr':{'en':{'name':'Knee joint','synonyms':['Articulatio genus'],'function':'Largest joint.'}}},{'id':'m','name':'Meniskus','parent':'k','etymology':'griechisch','function':'Verteilt die Last.','tr':{'en':{'name':'Meniscus','etymology':'Greek','function':'Spreads the load.'}}},{'id':'x','name':'Nur deutsch','parent':'k','function':'Ohne Übersetzung.'}],
       'edges':[{'from':'m','to':'k','name':'Last','function':'Trägt.','tr':{'en':{'name':'Load','function':'Carries.'}}}]}
    cx=b.new_context(viewport={'width':390,'height':800},service_workers='block',locale='de-DE'); pg=cx.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    rdy=lambda:pg.wait_for_selector('html[data-ready]')
    pg.goto(base+'de.html'); rdy(); pg.click('#tree [data-m=prompt]'); pg.fill('#pans',json.dumps(B)); pg.click('#bMake'); pg.wait_for_function("curTitle==='Das Knie'"); pg.wait_for_timeout(500)
    check('German page shows German',ev("[$('#title').textContent,N.m.name,N.m.function,data.edges[0].name]")==['Das Knie','Meniskus','Verteilt die Last.','Last'])
    ev("N.m.note='meine Notiz';persist();P().cards['n:m']={due:9e12,b:2,seen:3};saveProg()"); n0=ev("ownMap()['d|Das Knie']"); g0=ev("grp={topics:true};const z=clText(grTopic('Das Knie'));grp=null;z")
    ev("selectNode('m')"); pg.click('.olang'); pg.wait_for_function("$('#oth').textContent"); check('the other language can be shown on the page of an entry','Meniscus' in pg.inner_text('#oth') and 'Spreads the load.' in pg.inner_text('#oth'))
    with pg.expect_navigation(): ev("void setLang('en')")
    rdy(); pg.wait_for_function("curTitle==='Das Knie'")
    check('English page shows the same topic in English',ev("[$('#title').textContent,N.m.name,N.m.function,N.m.etymology,data.edges[0].name,data.meta.language]")==['The knee','Meniscus','Spreads the load.','Greek','Load','English'],ev("[$('#title').textContent,N.m]"))
    check('note and progress stay, an entry without translation stays as it is',ev("[N.m.note,P().cards['n:m'].seen,N.x.name]")==['meine Notiz',3,'Nur deutsch'])
    check('nothing to send again only because of the language',ev("ownMap()['d|Das Knie']")==n0 and ev("grp={topics:true};const z=clText(grTopic('Das Knie'));grp=null;z")==g0)
    r=ev("async t=>{const h={};await addDataset(JSON.parse(t),undefined,h);return [h.st,Object.keys(lib).length,lib['Das Knie'].data.edges.length,lib['Das Knie'].data.nodes[1].name]}",json.dumps(B)); check('the same file again in the other language: nothing doubled',r[1:]==[1,1,'Meniscus'],r)
    ev("N.m.function='My own words.';persist()"); ev("kvGet('last')")
    with pg.expect_navigation(): ev("void setLang('de')")
    rdy(); pg.wait_for_function("curTitle==='Das Knie'"); check('back in German: complete, own English text kept',ev("[N.m.name,N.m.function,N.k.synonyms[0],N.m.tr.en.function,data.meta.language]")==['Meniskus','Verteilt die Last.','Articulatio genus','My own words.','Deutsch'],ev("N.m"))
    one=json.loads(json.dumps(B)); [o.pop('tr',None) for o in [one['meta'],*one['nodes'],*one['edges']]]; one['nodes'][0]['function']='Neu.'
    r=ev("async t=>{await addDataset(JSON.parse(t));const d=lib['Das Knie'].data;return [d.nodes[0].function,d.nodes[0].tr.en.name,d.edges[0].tr.en.name,d.meta.tr.en.label]}",json.dumps(one)); check('a file in one language does not take the other away',r==['Neu.','Knee joint','Load','The knee'],r)
    r=ev("async()=>{const d={meta:{title:'Nur Nodes'},nodes:[{id:'a',name:'Eins',tr:{en:{name:'One'},de:'x',zz:{name:'?'}}}],edges:[]};await addDataset(d);return [lib['Nur Nodes'].data.meta.language,lib['Nur Nodes'].data.nodes[0].tr,codeOf('French'),codeOf('Französisch'),codeOf('en-US')]}"); check('a sloppy answer is tidied',r==['Deutsch',{'en':{'name':'One'}},'fr','fr','en'],r)
    ev("openCatalog()"); pg.click('#dCat [data-m=prompt]'); pg.wait_for_timeout(500); check('Topics page leads to the own topic',pg.is_visible('#dPrompt') and not pg.is_visible('#dCat')); pg.screenshot(path='/tmp/claude-0/s/742655278336/scratchpad/p1.png'); pg.click('#dPrompt [data-close]'); pg.wait_for_timeout(400); ev("openCatalog()"); pg.wait_for_timeout(300); pg.screenshot(path='/tmp/claude-0/s/742655278336/scratchpad/p2.png'); cx.close(); srv.shutdown()
    check('no page errors',not je,je); b.close()
print('FAILED:',errs if errs else 'none')
