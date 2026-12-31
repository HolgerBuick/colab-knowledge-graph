"""Movements: short films of an entry, on its page, in comparisons, as a question, as a round, offline.
Run: python3 tests/test_moves.py"""
import functools, http.server, json, os, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; BILD=os.environ.get('BILDER')
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
load=lambda f:json.loads((APP.parent/'buecher'/f).read_text(encoding='utf-8'))
M=load('moves/index.json'); files={p.stem for p in (APP.parent/'buecher/moves').glob('*.webm')}
check('every film has a line and the other way round',files==set(M),files^set(M)); check('films stay small',all(p.stat().st_size<4e5 for p in (APP.parent/'buecher/moves').glob('*.webm')))
a,b=[{n['id']:n['moves'] for n in load(x+'common-diseases.json')['nodes'] if 'moves' in n} for x in ('','de/')]
check('same films in both languages, with name, signs and credit',len(a)>=14 and a.keys()==b.keys() and all([x['url'] for x in a[i]]==[x['url'] for x in b[i]] and all(x['caption'] and x['credit'] and ('cmp' in x or x['text']) for x in a[i]+b[i]) for i in a),len(a))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
RUN="[...document.querySelectorAll('%s [data-mv] video')].every(v=>!v.paused&&v.currentTime>0.1)"
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    def bild(n):
        if BILD: pg.screenshot(path=f'{BILD}/{n}.png')
    pg.goto('http://127.0.0.1:%d/learning-app/de.html'%srv.server_address[1]); pg.wait_for_selector('html[data-ready]'); pg.wait_for_function("catItems.length>0"); ev("extraQ=true;FUZZ=false")
    ev("(async()=>{const e=catItems.find(x=>x.title==='Common Diseases'),j=parseDataset(await fetchDataset(e));j.meta.title=e.title;await addDataset(j,e.sha1);load(clone(lib[e.title].data),true);selectNode('parkinson')})()")
    B=pg.locator('#nmov [data-mv]'); pg.wait_for_function("document.querySelectorAll('#nmov video').length===2&&"+RUN%'#nmov'); check('page shows the movement by itself, next to normal walking',B.count()==2 and 'Parkinson-Gang' in pg.inner_text('#nmov') and 'Zum Vergleich' in pg.inner_text('#nmov'))
    check('signs and source','schlurfende' in pg.inner_text('#nmov') and 'Nicht zur Diagnose' in pg.text_content('#nmov .sndc')); pg.locator('#nmov').scroll_into_view_if_needed(); bild('seite')
    B.nth(0).click(); check('a tap stops it',ev("document.querySelector('#nmov video').paused") and B.nth(0).get_attribute('aria-pressed')=='false'); bild('angehalten'); B.nth(0).click(); pg.wait_for_function("!document.querySelector('#nmov video').paused"); check('a second tap lets it go on',True)
    q=ev("()=>data.nodes.filter(n=>n.moves).map(n=>{const x=questions(n.id,true).filter(q=>q.t==='mov');return x.length===1&&x[0].correct===n.name&&new Set([x[0].correct,...x[0].w]).size===4&&!x[0].q.includes('figcaption')&&!x[0].q.includes(esc(n.moves[0].caption))})"); check('a question for each, without giving the answer away',len(q)>=14 and all(q),q)
    check('similar movements are not set against each other',ev("[...Array(20)].every(()=>data.nodes.filter(n=>n.moves).every(n=>{const x=questions(n.id,true).find(q=>q.t==='mov');return x.w.every(w=>{const m=data.nodes.find(y=>y.name===w);return m.moves&&!sndLike(m.moves[0],n.moves[0])})}))"))
    check('card back names it',ev("cardBack(cardList('all').find(c=>c.key==='n:parkinson')).includes('Parkinson-Gang')"))
    # study round, wrong and right
    ev("learnMode='pic';showLearn();ls.queue=[cardList('all').find(c=>c.key==='n:huntington')].map(c=>({...c,t:curTitle}));ls.total=1;const q0=questions('huntington',true).find(q=>q.t==='mov');ls.step={mode:'q',q:q0,opts:[q0.correct,...q0.w],ok:0,picked:-1};drawLearn()"); pg.wait_for_function(RUN%'#lbox'); check('study round asks with the film alone','Wozu passt diese Bewegung?' in pg.inner_text('#lbox') and 'Chorea-Gang' not in pg.text_content('#lbox') and pg.locator('#lbox [data-mv]').count()==1); bild('frage')
    pg.locator('#lbox .qo').nth(1).click(); pg.wait_for_function("document.querySelectorAll('#lbox video').length===2&&"+RUN%'#lbox'); check('after a mistake: the name, the signs and the film of the wrong choice','Chorea-Gang' in pg.inner_text('#lbox') and pg.locator('#lbox .why [data-mv]').count()==1); bild('falsch')
    # round
    pg.click('[data-tab=l]'); ev("showPractice()"); pg.locator('#detail [data-pg0=mov]').scroll_into_view_if_needed(); bild('kacheln'); pg.click('#detail [data-pg0=mov]'); pg.wait_for_function(RUN%'#rnd'); check('round: ten questions, four clear answers, nothing similar, no comparison',ev("pg_.qs.length===10&&pg_.qs.every(c=>{const o=c.opts.map(o=>medAll('mov').find(x=>x.s.url===o[0]).s);return o.length===4&&o.every((a,i)=>o.every((b,j)=>i===j||!sndLike(a,b)))&&o.every(x=>!/Vergleich/.test(x.caption))})"))
    check('nothing gives it away',ev("(()=>{const c=pg_.qs[0];return !document.querySelector('#rnd p').textContent.includes(c.x.s.caption)&&!document.querySelector('.earw,#rnd figcaption')&&!document.querySelector('#rnd p').innerHTML.includes('aria-label=\"'+c.x.s.caption)})()")); bild('runde')
    pg.locator('#rnd .qo').nth(ev("pg_.qs[0].opts.findIndex(o=>o[0]===pg_.qs[0].ok)")).click(); check('right: signs and the entry behind it',pg.locator('#rnd .fdb.ok figcaption').count()==1 and pg.locator('.earw [data-xgo]').count()==1); bild('richtig'); pg.click('[data-pg=rn]')
    pg.locator('#rnd .qo').nth(ev("pg_.qs[1].opts.findIndex(o=>o[0]!==pg_.qs[1].ok)")).click(); check('wrong: the chosen one runs next to it',pg.locator('#rnd .why [data-mv]').count()==1); bild('runde-falsch'); ev("pg_.i=pg_.qs.length;pg_.picked=-1;drawPractice()"); check('end: what was wrong can be seen again','1 von 10' in pg.inner_text('#detail') and pg.locator('#detail [data-mv]').count()==1)
    ev("showCmp('parkinson','huntington')"); check('two side by side',pg.locator('.cmp [data-mv]').count()==2); pg.wait_for_function(RUN%'.cmp'); bild('vergleich')
    ev("goTab('o')"); pg.click('#bFlt'); check('filter: with movement',pg.inner_text('[data-tf=mov]').endswith(str(len(a)))); pg.click('[data-tf=mov]'); check('outline shows only those',pg.inner_text('#tcount').startswith(str(len(a))+' '))
    ev("(async()=>{const c=await dstore();await c.put(sndAbs('moves/alt.webm'),new Response('x'));await sndKeep()})()"); check('films are kept on the device, unused ones go',ev("async()=>{const c=await dstore(),k=(await c.keys()).map(r=>r.url).filter(u=>u.includes('/moves/'));return !k.some(u=>u.endsWith('alt.webm'))&&k.length}")==len(files))
    ctx.set_offline(True); ev("sndBlob.clear();selectNode('stroke')"); pg.wait_for_function("document.querySelectorAll('#nmov video').length===2&&"+RUN%'#nmov'); check('and run without internet',True); ctx.set_offline(False)
    r=ev("()=>{const d={nodes:[{id:'a',name:'A',moves:[{url:'javascript:x'},{url:'moves/../x.webm'},{url:'moves/x.exe'},5]},{id:'b',name:'B',moves:'x'}],edges:[]};validate(d);return d.nodes.some(n=>'moves' in n)}"); check('damaged entries of a foreign file do no harm',r is False)
    pg.emulate_media(reduced_motion='reduce'); ev("selectNode('ataxia_x')||selectNode('multiple_sclerosis')"); pg.wait_for_function("[...document.querySelectorAll('#nmov video')].every(v=>v.readyState>1)"); pg.wait_for_timeout(200); check('who wants less motion starts it by hand',ev("[...document.querySelectorAll('#nmov video')].every(v=>v.paused)")); pg.locator('#nmov [data-mv]').first.click(); pg.wait_for_function("!document.querySelector('#nmov video').paused")
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390)
    if BILD: pg.emulate_media(reduced_motion='no-preference'); pg.set_viewport_size({'width':1300,'height':850}); ev("selectNode('stroke')"); pg.wait_for_timeout(700); bild('rechner')
    check('no script errors',not je,je[:3]); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
raise SystemExit(1 if errs else 0)
