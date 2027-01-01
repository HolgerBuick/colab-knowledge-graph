"""Sounds: files with source and licence, playing on the page of an entry, in cases, as a question, offline.
Run: python3 tests/test_sounds.py"""
import functools, http.server, json, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
load=lambda f:json.loads((APP.parent/'buecher'/f).read_text(encoding='utf-8'))
S=APP.parent/'buecher/sounds'; rows=[[x.strip() for x in l.split('|')] for l in (S/'sources.txt').read_text(encoding='utf-8').splitlines() if l and l[0]!='#']
files={p.name for p in S.glob('*.mp3')}; check('every file has author, licence and source',files=={r[0] for r in rows} and all(len(r) in (6,7) and r[2] and r[3].startswith(('CC','Public')) and r[4].startswith(('commons.wikimedia.org/wiki/File:','doi.org/')) for r in rows),len(files))
check('files stay small',sum(p.stat().st_size for p in S.glob('*.mp3'))<4e6 and all(3e4<p.stat().st_size<3e5 for p in S.glob('*.mp3')))
used=set()
for f in ('common-diseases.json','respiratory-system.json'):
    a,b=[{n['id']:n['sounds'] for n in load(x)['nodes'] if 'sounds' in n} for x in (f,'de/'+f)]
    check(f+': same sounds in both languages, with credit',a and a.keys()==b.keys() and all([x['url'] for x in a[i]]==[x['url'] for x in b[i]] and all(x['caption'] and x['credit'] for x in a[i]+b[i]) for i in a),len(a)); used|={x['url'][7:] for l in a.values() for x in l}
cs=[(c['id'],e[2][7:]) for c in load('zugaben/beispiele-patientenfaelle-en.json')['cases'] for e in c['ex'] if len(e)>2]; used|={x for _,x in cs}; check('cases with something to hear',len(cs)>=10,len(cs)); check('no unused or missing file',used==files,used^files)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--autoplay-policy=user-gesture-required']); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    pg.goto('http://127.0.0.1:%d/learning-app/de.html'%srv.server_address[1]); pg.wait_for_selector('html[data-ready]'); pg.wait_for_function("catItems.length>0"); ev("extraQ=true;FUZZ=false")
    ev("(async()=>{for(const t of ['Common Diseases','Human Cardiovascular System']){const e=catItems.find(x=>x.title===t),j=parseDataset(await fetchDataset(e));j.meta.title=t;await addDataset(j,e.sha1)}load(clone(lib['Common Diseases'].data),true);await loadCases();selectNode('pneumonia')})()")
    B=pg.locator('#nsnd [data-snd]'); check('page shows the sound, a healthy one to compare, and who recorded it',B.count()==2 and 'Zum Vergleich' in B.nth(1).inner_text() and 'CC BY-SA' in pg.text_content('#nsnd .sndc'))
    pg.wait_for_function("sndBlob.size>=2"); B.nth(0).click(); pg.wait_for_function("sndEl&&!sndEl.paused&&sndEl.currentTime>0.1"); check('a tap plays it',B.nth(0).get_attribute('aria-pressed')=='true' and ev("sndEl.duration")>3)
    B.nth(1).click(); pg.wait_for_function("!sndEl.paused&&sndEl.currentTime>0.05"); check('only one at a time',B.nth(0).get_attribute('aria-pressed')=='false' and B.nth(1).get_attribute('aria-pressed')=='true'); B.nth(1).click(); check('a second tap stops it',ev("sndEl.paused"))
    B.nth(0).click(); pg.wait_for_function("!sndEl.paused"); ev("showToday()"); pg.wait_for_timeout(100); check('leaving the page stops it',ev("sndEl.paused"))
    q=ev("""()=>{const o=[];for(const n of data.nodes.filter(n=>n.sounds)){const x=questions(n.id,true).filter(q=>q.t==='snd');o.push(x.length===1&&new Set([x[0].correct,...x[0].w]).size===4&&!x[0].q.includes(esc(n.sounds[0].caption))&&!x[0].q.includes('<small>'))}return o}"""); check('question by ear, without giving the answer away',len(q)>=5 and all(q),q)
    check('similar sounds are not set against each other',ev("!questions('pulmonary_fibrosis',true).concat(questions('pneumonia',true)).filter(q=>q.t==='snd').some(q=>[q.correct,...q.w].filter(x=>x===N.pneumonia.name||x===N.pulmonary_fibrosis.name).length>1)")); ev("selectNode('pulmonary_fibrosis')"); check('a manikin is named as such','Übungspuppe' in pg.text_content('#nsnd'))
    pk=ev("async fs=>{const c=new OfflineAudioContext(1,44100,44100),o={};for(const f of fs){const b=await c.decodeAudioData(await (await fetch('../buecher/sounds/'+f)).arrayBuffer());let m=0;for(const v of b.getChannelData(0))m=Math.max(m,Math.abs(v));o[f]=Math.round(m*100)/100}return o}",sorted(files)); check('no file is silent',all(v>.25 for v in pk.values()),min(pk.items(),key=lambda x:x[1]))
    check('card back names every sound',ev("(()=>{const h=cardBack(cardList('all').find(c=>c.key==='n:croup'));return h.includes('Bellender Husten')&&h.includes('Raues Geräusch')})()"))
    # by ear
    pg.click('[data-tab=l]'); pg.click('#detail [data-pg0=ear]'); pg.wait_for_function("sndEl&&!sndEl.paused&&sndEl.currentTime>0.05"); check('by ear: starts with the tap',True)
    check('up to ten questions, four clear answers, nothing similar together',ev("pg_.qs.length===Math.min(10,earAll().length)&&pg_.qs.length>=5&&pg_.qs.every(c=>{const o=c.opts.map(o=>earAll().find(x=>x.s.url===o[0]).s);return o.length===4&&new Set(o.map(x=>x.caption)).size===4&&o.every((a,i)=>o.every((b,j)=>i===j||!sndLike(a,b)))})"))
    check('no comparison is an answer',ev("!earAll().some(x=>/Vergleich/.test(x.s.caption))&&earAll().length>=5"))   # without the respiratory system
    check('nothing gives it away',ev("(()=>{const c=pg_.qs[0];return !document.querySelector('#rnd p').textContent.includes(c.x.s.caption)&&!document.querySelector('.earw')})()"))
    ev("sndEl.currentTime=1"); pg.locator('#rnd .qo').nth(ev("pg_.qs[0].opts.findIndex(o=>o[0]===pg_.qs[0].ok)")).click(); check('right answer, the entry behind it, the sound goes on',pg.locator('#rnd .fdb.ok').count()==1 and pg.locator('.earw [data-xgo]').count()==1 and not ev("sndEl.paused"))
    u=ev("sndNow"); pg.click('[data-pg=rn]'); pg.wait_for_function("sndNow&&!sndEl.paused"); check('the next one starts by itself',ev("sndNow")!=u)
    pg.locator('#rnd .qo').nth(ev("pg_.qs[1].opts.findIndex(o=>o[0]!==pg_.qs[1].ok)")).click(); ev("pg_.i=pg_.qs.length;pg_.picked=-1;drawPractice()"); check('end: what was wrong can be heard again','1 von %d'%ev("pg_.qs.length") in pg.inner_text('#detail') and pg.locator('#detail [data-snd]').count()==1)
    ev("(async()=>{const c=await dstore();await c.put(sndAbs('sounds/alt.mp3'),new Response('x'));await sndKeep()})()"); check('unused recordings are removed, the others stay',ev("(async()=>{const c=await dstore(),k=(await c.keys()).map(r=>r.url).filter(u=>/sounds/.test(u));return !k.some(u=>u.endsWith('alt.mp3'))&&k.length>=8})()"))
    ev("goTab('o')"); pg.click('#bFlt'); n=ev("data.nodes.filter(n=>n.sounds).length"); check('filter: with sound, with its number, no filter that finds nothing',pg.locator('[data-tf=noety]').count()==(1 if ev("data.nodes.some(n=>!n.etymology)") else 0) and pg.inner_text('[data-tf=snd]').endswith(str(n))); pg.click('[data-tf=snd]'); check('outline shows only those',pg.inner_text('#tcount').startswith(str(n)+' ') and pg.locator('#tree [data-go=croup]').count()==1 and pg.locator('#tree [data-go=migraine]').count()==0)
    pg.click('[data-tf=noimg]'); check('the filter button lights up, not the study list',ev("bFlt.classList.contains('on')&&!bStar.classList.contains('on')")); check('filters combine',pg.locator('#tfs [aria-pressed=true]').count()==2); ev("(()=>{N.croup.images=[{url:'https://x.test/a.png',caption:'',credit:''}];renderTree()})()"); pg.click('[data-tf=img]'); check('with and without image exclude each other',pg.get_attribute('[data-tf=noimg]','aria-pressed')=='false' and pg.inner_text('#tcount').startswith('1 ')); ev("N.croup.images=[]"); pg.click('#bFlt'); check('closing the filter shows everything again',pg.inner_text('#tcount')=='')
    ev("showCase('nightbark',true)"); pg.click('[data-cex="0"]'); check('in a case the examination can be heard',pg.locator('#cex [data-snd]').count()>=1); pg.locator('#cex [data-snd]').first.click(); pg.wait_for_function("!sndEl.paused&&sndEl.currentTime>0.05"); pg.click('[data-cex="1"]'); check('it goes on while the next examination opens',ev("!sndEl.paused") and pg.locator('#cex [data-snd]').first.get_attribute('aria-pressed')=='true'); ev("sndStop()")
    ev("sndKeep()"); n=len({x['url'] for t in ('common-diseases.json','cardiovascular-system.json') for d in load(t)['nodes'] for x in d.get('sounds',[])}); ok=ev("async()=>{const c=await dstore();return c?(await c.keys()).filter(r=>r.url.includes('/sounds/')).length:-1}"); check('recordings are kept on the device',ok>=n,(ok,n))
    ctx.set_offline(True); ev("sndBlob.clear();sndStop();selectNode('croup')"); pg.wait_for_function("sndBlob.size>=2"); pg.locator('#nsnd [data-snd]').first.click(); pg.wait_for_function("!sndEl.paused&&sndEl.currentTime>0.05"); check('and play without internet',True); ctx.set_offline(False)
    r=ev("()=>{const d={nodes:[{id:'a',name:'A',sounds:[{url:'javascript:x'},{url:'sounds/../x.mp3'},{url:'https://x.test/\"><img src=1>'},5]},{id:'b',name:'B',sounds:'x'}],edges:[]};validate(d);const n=d.nodes[0];return [n.sounds?n.sounds.length:0,(()=>{const e=document.createElement('div');e.innerHTML=n.sounds?n.sounds.map(x=>sndBtn(x)).join(''):'';return e.querySelectorAll('img').length})(),'sounds' in d.nodes[1]]}"); check('damaged entries of a foreign file do no harm',r[0]==0 and r[1]==0 and r[2] is False,r)
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390); check('no script errors',not je,je[:3]); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
raise SystemExit(1 if errs else 0)
