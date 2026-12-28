"""German version: de.html is up to date, every text is translated, switching the language keeps progress and own work,
gap texts hide German names, every screen fits a phone. Run: python3 tests/test_german.py [folder for screenshots]"""
import functools, http.server, json, re, subprocess, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
SHOTS=Path(sys.argv[1]) if len(sys.argv)>1 else None
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
r=subprocess.run([sys.executable,str(APP/'build_de.py'),'--check'],capture_output=True,text=True); check('de.html belongs to index.html and i18n/de.txt',r.returncode==0,(r.stdout+r.stderr).strip()[:300])
CAT=json.loads((APP.parent/'buecher/index.json').read_text(encoding='utf-8')); ALL=[d['title'] for d in CAT['datasets'] if d['subject']=='koerper']   # one tap on the first subject
load=lambda f:json.loads((APP.parent/'buecher'/f).read_text(encoding='utf-8'))
# ---- texts
check('all datasets and the cases have a German file',all('de' in d for d in CAT['datasets']) and 'de' in CAT['examples'][0])
EN=re.compile(r"\b(the|and|of|with|which|that|from|is|are|by|its|into|between|after|before|when|while)\b")
left,short,same=[],[],[]
for d in CAT['datasets']:
    e,g=load(d['file']),load(d['de']['file'])
    if [n['id'] for n in e['nodes']]!=[n['id'] for n in g['nodes']] or [(x['from'],x['to']) for x in e['edges']]!=[(x['from'],x['to']) for x in g['edges']]: errs.append(d['title']+' ids'); print('FAIL ids',d['title'])
    for a,b in zip(e['nodes']+e['edges'],g['nodes']+g['edges']):
        t=b['name']+' | '+b['function']+' | '+(b['etymology'] if not re.match('Englische Abk|Kurz für englisch',b['etymology']) else ''); t=t.replace('in vitro','').replace(" is 'Faser'",'')
        if len(EN.findall(t))>0 and not re.search(r"\b(Englisch|englisch|Bill of Rights)\b",t): left.append(t[:160])
        if a['function']==b['function']: same.append(b['name'])
        if b.get('en')!=a['name'] or bool(a['etymology'])!=bool(b['etymology']): short.append(b['name'])
check('no English sentences left in the datasets',not left,left[:8]); check('no text was simply copied',not same,same[:8]); check('English names are kept for reference, origins are complete',not short,short[:5])
ce,cg=load(CAT['examples'][0]['file'])['cases'],load(CAT['examples'][0]['de']['file'])['cases']
check('cases: same structures, German texts',all([[r[:2] for r in q['refs']] for q in a['qs']]==[[r[:2] for r in q['refs']] for q in b['qs']] and a['story']!=b['story'] for a,b in zip(ce,cg)) and len(ce)==len(cg),len(cg))
bad=[o for c in cg for q in c['qs'] for o in [*sum(q['o'],[]),q['q']] if len(EN.findall(o))]; check('no English left in the cases',not bad,bad[:4])
# ---- app
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),type('H',(http.server.SimpleHTTPRequestHandler,),{'log_message':lambda *a:None,'__init__':lambda s,*a,**k:http.server.SimpleHTTPRequestHandler.__init__(s,*a,directory=str(APP.parent),**k)}))
threading.Thread(target=srv.serve_forever,daemon=True).start(); URL='http://127.0.0.1:%d/learning-app/'%srv.server_address[1]
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},locale='de-DE',service_workers='block',device_scale_factor=2 if SHOTS else 1); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate; n_=[0]
    def ready(): pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    def fits(what):
        pg.wait_for_timeout(250); n_[0]+=1
        if SHOTS: pg.screenshot(path=str(SHOTS/('de%02d_%s.png'%(n_[0],re.sub(r'\W+','_',what)))))
        w=ev("""()=>{const v=document.querySelector('dialog[open]')||document.body,r=[];v.querySelectorAll('button,h1,h2,h3,p,label,select,.li').forEach(x=>{const q=x.getBoundingClientRect();if(q.width&&q.height&&(q.right>391||q.left<-1)){let p=x.parentElement,sc=false;while(p){const o=getComputedStyle(p).overflowX;if((o==='auto'||o==='scroll'||o==='hidden')&&p!==document.body&&p!==document.documentElement)sc=true;p=p.parentElement}if(!sc)r.push(x.textContent.trim().slice(0,40)+' '+Math.round(q.right))}});if(document.documentElement.scrollWidth>391)r.push('page '+document.documentElement.scrollWidth);return r}""")
        check('fits 390 px: '+what,not w,w[:4] if w else '')
        if ev("LANG")=='de':
            t=ev("()=>{const v=document.querySelector('dialog[open]')||document.body;return v.innerText+' '+[...v.querySelectorAll('[aria-label],[title],[placeholder]')].map(x=>(x.ariaLabel||'')+' '+(x.title||'')+' '+(x.placeholder||'')).join(' ')}")
            h=re.findall(r'.{0,30}\b(?:the|and|of|with|your|from|is|are|this|choose|open|cards?|all|show|start|words?|structures?|learn|back|next)\b.{0,30}',re.sub(r'Englisch: .*','',t)); check('only German: '+what,not h,h[:4] if h else '')
    # English first: a German phone gets the offer; then all datasets, some progress and own work
    pg.goto(URL+'index.html'); ready(); check('a German phone is offered the German version','auf Deutsch' in pg.inner_text('#welLang')); fits('offer')
    pg.wait_for_function("document.querySelector('#welInfo').textContent.includes('datasets with')"); pg.click('[data-getall]'); pg.wait_for_function("Object.keys(lib).length===%d&&!getting"%len(ALL),timeout=90000); pg.wait_for_timeout(400)
    T='Human Skeletal System'; ev("t=>switchTo(t)",T); pg.wait_for_function("t=>curTitle===t",arg=T)
    ev("""()=>{const n=N.humerus||data.nodes[5];window.x=n.id;n.note='meine Notiz';data.nodes[7].function='Mein eigener Text.';data.nodes.push({id:'mine',name:'Eigene Struktur',parent:data.nodes[0].id,etymology:'',function:'selbst',note:'',images:[]});index();persist();
      P().cards['n:'+n.id]={st:'review',ivl:9,ease:2.5,step:0,due:Date.now()+9e8,lapses:0,seen:3};P().cards['e:'+data.edges[3].id]={st:'review',ivl:4,ease:2.5,step:0,due:Date.now()+9e8,lapses:0,seen:2};saveProg()}""")
    keep=ev("({id:x,fid:data.nodes[7].id,cnt:data.nodes.length,e:data.edges[3].id,en:data.edges[3].name})"); ev("kvGet('last')"); pg.wait_for_timeout(400)
    # ---- switch
    with pg.expect_navigation(): pg.click('#updn [data-m=lang]') if pg.locator('#updn [data-m=lang]').count() else ev("setLang('de')")
    ready(); check('the button opens the German page','de.html' in pg.url and ev("LANG")=='de' and ev("document.documentElement.lang")=='de')
    pg.wait_for_function("Object.values(lib).filter(x=>(x.data||{}).meta&&x.data.meta.language==='Deutsch').length===%d&&!autoBusy"%len(ALL),timeout=120000); pg.wait_for_timeout(400)
    check('all datasets change to German by themselves',True); ev("t=>switchTo(t)",T); pg.wait_for_function("t=>curTitle===t",arg=T)
    s=ev("k=>({name:N[k.id].name,note:N[k.id].note,own:N[k.fid].function,mine:!!N.mine,n:data.nodes.length,c:P().cards['n:'+k.id].ivl,ec:P().cards['e:'+k.e].ivl,en:E[k.e].en})",keep)
    check('note, own text, own structure and progress stay',s['note']=='meine Notiz' and s['own']=='Mein eigener Text.' and s['mine'] and s['n']==keep['cnt'] and s['c']==9 and s['ec']==4 and s['en']==keep['en'],s)
    ev("kvGet('last')"); pg.wait_for_timeout(300); pg.goto(URL+'index.html'); pg.wait_for_url('**/de.html*'); ready(); check('the choice is remembered',ev("LANG")=='de'); pg.wait_for_timeout(700); check('nothing left to update',ev("catItems.filter(needsUpdate).length")==0)
    fits('Heute')
    check('no undo button after a mere change of language',ev("Object.values(lib).every(x=>!x.old)")); ev("k=>{window.x=k.id}",keep); left_=[]
    # ---- screens
    words=ev("document.querySelector('#detail').innerText"); hit=[w for w in ('Today','Start','Continue','cards','structures','Study') if re.search(r'\b'+w+r'\b',words)]; check('Today is German',not [w for w in hit if w!='Start'],hit)
    ev("k=>selectNode(k.id)",keep); fits('Struktur'); t=pg.inner_text('#detail'); check('structure page shows the English name and German headings','Englisch:' in t and 'wortherkunft' in t.lower(),t[:400].replace('\n',' / '))
    for name,js in (('Fallbeispiele',"showCases()"),('Wortstaemme',"showRoots()"),('Verwechslungen',"showConf()"),('Vorlesen',"showHear()"),('Ueben',"showPractice()"),('Quiz',"quizScope='all';showQuiz()"),('Lernliste',"showStudy()"),('Fortschritt',"showProgress()"),('Lernen',"showLearn()"),('Karten',"showCards()"),('Karte',"showMap(x)"),('Zusammenfassung',"showSummary(data.nodes[0].id)"),('Fall',"showCase('asthma')"),('Themenwechsel',"openTop()"),('Katalog',"openCatalog()"),('Mehr',"showMore()"),('Bilderspeicher',"openImgSt()"),('Sicherung',"MENU.data()"),('Lerneinstellungen',"MENU.srs()"),('Installieren',"showInstall()")):
        ev("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(500); ev("()=>{"+js+"}"); pg.wait_for_timeout(500); fits(name)
    check('catalog shows German names',all(d['de']['label'].replace(' des Menschen','') in pg.inner_text('#catList') for d in CAT['datasets'])); ev("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(500)
    check('word roots know the language',ev("rootsOf(\"Griechisch haima 'Blut' + philos 'liebend'\")")==[{'k':'haima','w':'haima','lang':'griechisch','mean':'Blut'},{'k':'philos','w':'philos','lang':'griechisch','mean':'liebend'}])
    # ---- gap texts, questions, search, typed answers
    leak=ev("""()=>{const r=[],f=s=>s.replace(/\\(.*?\\)/g,' ').trim().toLowerCase();for(const t in lib)for(const n of lib[t].data.nodes){const m=maskPhrase(n).toLowerCase(),w=f(n.name);if(w.length>3&&new RegExp('(?<![\\\\p{L}])'+w.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&')+'(?![\\\\p{L}])','u').test(m))r.push(n.name)}return r}""")
    check('gap texts never show the name',not leak,leak[:8])
    empty=ev("""()=>{const r=[];for(const t in lib)for(const n of lib[t].data.nodes){const m=maskPhrase(n);if((m.match(/_____/g)||[]).length>2||m.replace(/_____/g,'').trim().length<20)r.push(n.name+': '+m)}return r}"""); check('gap texts stay readable',len(empty)<25,(len(empty),empty[:12]))
    ev("k=>selectNode(k.id)",keep)
    hits=ev("""()=>{const o={};for(const q of ['Oberschenkelknochen','femur','oberschenkelknochen','speiche']){o[q]=data.nodes.filter(n=>[n.name,...synOf(n)].some(s=>normTxt(s).includes(normTxt(q)))).map(n=>n.id)}return o}"""); check('search words find German and Latin names',hits['femur']!=[] and hits['Oberschenkelknochen']!=[],hits)
    # ---- and back
    with pg.expect_navigation(): ev("setLang('en')")
    ready(); pg.wait_for_function("Object.values(lib).filter(x=>x.data.meta.language==='English').length===%d&&!autoBusy"%len(ALL),timeout=120000); ev("t=>switchTo(t)",T); pg.wait_for_timeout(300)
    check('back to English: texts, note and progress',ev("k=>N[k.id].name+'|'+N[k.id].note+'|'+P().cards['n:'+k.id].ivl+'|'+E[k.e].name+'|'+N[k.fid].function",keep).endswith('|meine Notiz|9|'+keep['en']+'|Mein eigener Text.'),ev("k=>N[k.id].name",keep))
    check('no page errors',not je,je[:3]); b.close()
srv.shutdown(); print('FAILED:',errs or 'none')
