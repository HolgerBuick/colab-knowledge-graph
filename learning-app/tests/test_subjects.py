"""Subjects of the shelf: every subject has its own heading and button, new books are offered only within a subject the user has chosen,
a book brings its own words, year and place, questions about when, where and what came first. The book of history is a mock here.
Run: python3 tests/test_subjects.py"""
import json, hashlib, threading, http.server, functools
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' and not cond else ''))
    if not cond: errs.append(name)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent)))
threading.Thread(target=srv.serve_forever,daemon=True).start()
ROOT='http://127.0.0.1:%d/learning-app/'%srv.server_address[1]
CAT=json.loads((APP.parent/'buecher/index.json').read_text()); CAT['datasets']=[d for d in CAT['datasets'] if d['subject']=='koerper']; OWN=len(CAT['datasets']); SRC='http://127.0.0.1:%d/buecher/'%srv.server_address[1]
OLD=json.loads((APP/'datasets/index.json').read_text()); check('the old address leads older versions of the app to the shelf',OLD['datasets']==[] and OLD['sources'][0]['url'].endswith('/colab-knowledge-graph/buecher/'))
# id, year, place, [lat,lon], English name, German name
EV=[('plague',1347,'Messina',[38.2,15.6],'Black Death','Die Pest'),('print',1450,'Mainz',[50,8.3],'Printing press','Buchdruck'),
 ('columbus',1492,'Guanahani',[24,-74.5],'Columbus lands','Kolumbus landet'),('luther',1517,'Wittenberg',[51.9,12.6],'Ninety-five Theses','Die 95 Thesen'),
 ('kopernikus',1543,'Frombork',[54.4,19.7],'Sun in the centre','Sonne im Zentrum'),('peace',1648,'Münster',[52,7.6],'Peace of Westphalia','Westfälischer Friede'),
 ('steam',1769,'Glasgow',[55.9,-4.3],'Steam engine','Dampfmaschine'),('bastille',1789,'Paris',[48.9,2.4],'Storming of the Bastille','Sturm auf die Bastille'),
 ('caesar',-44,'Rome',[41.9,12.5],'Death of Caesar','Tod Caesars')]
W={'en':{'top':'Main topic','about':'What happened','consists':'Contains','links':'Causes & effects','out':'Led to','in':'Caused by','which':'Which event is this?','qname':'Which event is described here?','qpart':'Which topic does {a} belong to?','qlink':'How did {a} contribute to {b}?','qto':'{a}, {c}: what did it lead to?','qfrom':'{c}: which event led to {a}?'},
   'de':{'top':'Hauptthema','about':'Was geschah','consists':'Enthält','links':'Ursachen & Folgen','out':'Führte zu','in':'Ursachen','which':'Welches Ereignis ist das?','qname':'Welches Ereignis wird hier beschrieben?','qpart':'Zu welchem Thema gehört {a}?','qlink':'Wie trug {a} zu {b} bei?'}}
def pack(l):
    i=4 if l=='en' else 5
    T=[('t%d'%k,('Topic ' if l=='en' else 'Thema ')+x) for k,x in enumerate(['Alpha','Beta','Gamma','Delta'])]
    nodes=[{'id':a,'name':b,'parent':None,'function':'Text about '+b} for a,b in T]
    nodes+=[{'id':e[0],'name':e[i],'parent':'t%d'%(k%4),'function':f'Description number {k} of something that matters very much','year':e[1],'place':e[2],'geo':e[3]} for k,e in enumerate(EV)]
    edges=[{'id':f'e{k}','from':EV[k][0],'to':EV[k+1][0],'name':('Way ' if l=='en' else 'Weg ')+str(k),'function':'x'} for k in range(7)]
    return json.dumps({'meta':{'title':'Test History',**({'label':'Testgeschichte'} if l=='de' else {}),'language':'Deutsch' if l=='de' else 'English','words':W[l],'open':{'name':'Show on the globe','url':'https://example.org/?lang='+l+'#{id}'}},'nodes':nodes,'edges':edges})
P={'history.json':pack('en'),'de/history.json':pack('de')}
ent=lambda f:{'file':f,'bytes':len(P[f]),'sha1':hashlib.sha1(P[f].encode()).hexdigest()[:12]}
BOOK=lambda f,t:{'title':t,'subject':'geschichte',**ent(f),'structures':13,'connections':7,'description':'d','de':{**ent('de/'+f),'label':'Testgeschichte','language':'Deutsch','description':'d'}}
P['second.json'],P['de/second.json']=[P[f].replace('Test History','Second History') for f in ('history.json','de/history.json')]
IDX=lambda:json.dumps({**CAT,'datasets':CAT['datasets']+[BOOK('history.json','Test History')]+([BOOK('second.json','Second History')] if state['more'] else [])})
state={'down':False,'more':False}
def mock(route):
    f=route.request.url[len(SRC):].split('?')[0]
    if state['down']: return route.abort()
    b=IDX() if f=='index.json' else P.get(f)
    if not b: return route.continue_()
    route.fulfill(status=200,body=b,headers={'Access-Control-Allow-Origin':'*','Content-Type':'application/json'})
with sync_playwright() as pw:
    b=pw.chromium.launch(); je=[]
    def ctx():
        c=b.new_context(viewport={'width':390,'height':800},is_mobile=True,service_workers='block'); c.route(SRC+'**',mock); pg=c.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); return pg
    def go(pg,u): pg.goto('about:blank'); pg.goto(ROOT+u); pg.wait_for_selector('html[data-ready]')
    pg=ctx(); go(pg,'index.html'); ev=pg.evaluate
    ev('loadIndex()')
    check('the books stand in their subjects',ev("catItems.length===%d&&subjects().map(s=>s.key+s.items.length).join()==='koerper%d,geschichte1'"%(OWN+1,OWN)))
    check('first start: one button for each subject',pg.locator('#welInfo [data-getall]').count()==2 and all(x in pg.inner_text('#welInfo') for x in ev("subjects().map(s=>s.name)")),pg.inner_text('#welInfo'))
    ev('openCatalog()'); pg.wait_for_selector('#catList .li')
    check('own heading in the catalog',ev("subjects()[1].name") in ev("$('#catList').textContent") and ev("[...document.querySelectorAll('.catNew')].at(-1).textContent.includes('Test History')"))
    pg.locator('#catList .li',has_text='Test History').locator('[data-cadd]').click(); pg.wait_for_function("lib['Test History']"); pg.wait_for_timeout(500)
    ev("dlg.cat.open&&dlg.cat.close()"); pg.wait_for_timeout(400)
    ev("load(clone(lib['Test History'].data),true);showNode('luther')"); t=ev("$('#detail').textContent")
    check('page: year, place and own words','1517' in t and 'Wittenberg' in t and 'What happened' in t and 'Causes & effects' in t and 'Led to' in t and 'Function' not in t,t[:300])
    check('page: link to the other app',ev("$('#detail .obtn').href")=='https://example.org/?lang=en#luther')
    ev("showNode('t0')"); t=ev("$('#detail').textContent"); check('topic: no year, no link, own words','Main topic' in t and 'Contains' in t and not ev("!!$('#detail .obtn')"),t[:200])
    qs=ev("(()=>{const o=[];extraQ=true;for(let i=0;i<40;i++)for(const n of data.nodes)questions(n.id).forEach(q=>o.push({id:n.id,t:q.t,k:q.kind||'',q:q.q,c:q.correct,w:q.w,y:whyText(q,q.w[0])}));return o})()")
    by=lambda t:[q for q in qs if q['t']==t]; Y={e[0]:e[1] for e in EV}; N={e[4]:e[1] for e in EV}; yr=lambda s:-int(s[:-3]) if s.endswith(' BC') else int(s)
    wh=by('when'); check('when: right year, three others at least five years apart',wh and all(yr(q['c'])==Y[q['id']] and len(q['w'])==3 and all(abs(yr(a)-yr(b))>4 for i,a in enumerate(q['w']+[q['c']]) for b in (q['w']+[q['c']])[:i]) for q in wh))
    check('when: before Christ is written out',any(q['c']=='44 BC' for q in wh))
    check('when: a wrong year names what happened then',all('data-' in q['y'] or 'lk' in q['y'] for q in wh))
    pl={e[0]:e[2] for e in EV}; wr=by('where'); check('where: right place, three others',wr and all(q['c']==pl[q['id']] and len(set(q['w']))==3 and q['c'] not in q['w'] for q in wr))
    fi=by('first'); check('first: the earliest of three is right',fi and all(len(q['w'])==2 and N[q['c']]<min(N[w] for w in q['w']) for q in fi))
    nm=[q for q in qs if q['t']=='name']; topics={'Topic '+x for x in ('Alpha','Beta','Gamma','Delta')}
    evn=[q for q in nm if q['id'] in Y]; check('events are never mixed with topics',evn and all(not topics&set(q['w']) for q in evn))
    check('questions in the words of the subject',all('structure' not in q['q'] for q in qs) and any('Which event is described here?' in q['q'] for q in qs) and any('How did <b>' in q['q'] for q in qs),[q['q'] for q in qs if 'structure' in q['q']][:2])
    check('card of a connection still gets its question',ev("(()=>{learnMode='mix';const q=questionFor({kind:'e',id:'e2',key:'e:e2'});return !!q&&q.correct==='Way 2'})()"))
    check('card back shows when and where',ev("cardBack({kind:'n',id:'luther'}).includes('1517')&&cardFront({kind:'n',id:'t0'}).includes('Main topic')"))
    for m in ('quiz','cards','type'):
        ev(f"extraQ=true;learnMode='{m}';showLearn(false,'',true)"); pg.wait_for_timeout(250); check('session runs: '+m,ev("!!(ls&&ls.step)"))
    # pictures and cases about the body are not fetched for a reader of history
    check('nothing that belongs to other books is loaded',ev("!apDoc&&!allCases().length"))
    # a new book of the chosen subject is offered, the other subject is not
    ev("markSeen(catItems.filter(e=>lib[e.title]).map(e=>e.title))"); check('the other subject is not pushed',ev("freshSets().length")==0)
    state['more']=True; ev('loadIndex().then(updNote).then(showToday)'); pg.wait_for_function("$('#updn')&&$('#updn').textContent.includes('Second History')"); check('a new book of the subject is offered',ev("freshSets().map(e=>e.title).join()")=='Second History')
    pg.click('#updn [data-getall]'); pg.wait_for_function("lib['Second History']&&!getting"); check('and fetched alone',ev("Object.keys(lib).length")==2); state['more']=False
    ev("(async()=>{delete lib['Second History'];await kvDel('g:Second History')})()")
    # the other language
    state['down']=False; go(pg,'de.html'); ev('loadIndex().then(autoUpdate)'); pg.wait_for_function("lib['Test History']&&lib['Test History'].data.meta.language==='Deutsch'",timeout=20000)
    ev("load(clone(lib['Test History'].data),true);showNode('luther')"); t=ev("$('#detail').textContent")
    check('German: turned along with the app','Die 95 Thesen' in t and 'Was geschah' in t and 'Führte zu' in t,t[:200])
    q=ev("(()=>{extraQ=true;const o=[];for(let i=0;i<20;i++)questions('caesar').forEach(q=>o.push(q.q+'|'+q.correct));return o})()")
    check('German questions',any('Wann war das' in x and '44 v. Chr.' in x for x in q) and any('Wo war das' in x for x in q) and any('Was war zuerst?' in x for x in q))
    # link from the other app into a fresh app
    pg=ctx(); go(pg,'de.html#id=history/luther'); 
    try: pg.wait_for_function("document.querySelector('#detail').innerText.includes('Die 95 Thesen')",timeout=15000); ok=True
    except Exception: ok=False
    check('link #id= opens the entry and brings its dataset',ok); check('… and nothing else',pg.evaluate("Object.keys(lib).join()")=='Test History')
    pg=ctx(); go(pg,'index.html'); pg.evaluate('loadIndex()')
    # default words stay for datasets without own ones
    pg.evaluate("(async()=>{const e=catItems.find(e=>e.title==='Cell Biology'),j=parseDataset(await fetchDataset(e));j.meta.title=e.title;await addDataset(j,e.sha1);load(clone(lib[e.title].data),true);showNode(data.nodes[0].id)})()"); pg.wait_for_timeout(300)
    t=pg.evaluate("$('#detail').textContent"); check('dataset without own words: words of the app','Function & description' in t and 'Consists of' in t and '🕑' not in t)
    check('no script errors',not je,je[:3]); b.close()
srv.shutdown(); print('\nFAILED:',errs or 'none')
