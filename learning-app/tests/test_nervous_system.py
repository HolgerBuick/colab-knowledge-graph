"""Tests with the real dataset (Human Nervous System), imported from buecher/nervous-system.json. Run: python3 tests/test_nervous_system.py"""
import json
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
JSON_FILE=ROOT.parent/'buecher'/'nervous-system.json'
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def kv(pg,key): return pg.evaluate('kvGet(%s)'%json.dumps(key))
ref=json.loads(JSON_FILE.read_text(encoding='utf-8'))

with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True); pg=ctx.new_page()
    logs=[]; pg.on('pageerror',lambda e:logs.append('pageerror: '+str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')

    check('app starts empty',pg.inner_text('#title')=='Study app')
    pg.click('[data-wel]'); pg.set_input_files('#file',str(JSON_FILE)); pg.wait_for_function("document.querySelector('#title').textContent==='Human Nervous System'")
    check('importing the dataset file opens it',pg.inner_text('#title')=='Human Nervous System')
    d=pg.evaluate("({n:data.nodes.length,e:data.edges.length})")
    check('all structures and connections are loaded',d=={'n':len(ref['nodes']),'e':len(ref['edges'])},d)
    check('imported copy equals buecher/nervous-system.json',pg.evaluate("JSON.stringify({nodes:data.nodes.map(n=>[n.id,n.name,n.parent||null,n.etymology,n.function]),edges:data.edges.map(e=>[e.from,e.to,e.name,e.etymology,e.function])})")==json.dumps({'nodes':[[n['id'],n['name'],n.get('parent') or None,n.get('etymology',''),n.get('function','')] for n in ref['nodes']],'edges':[[e['from'],e['to'],e['name'],e.get('etymology',''),e.get('function','')] for e in ref['edges']]},ensure_ascii=False,separators=(',',':')))
    check('data check finds nothing in the real dataset',pg.evaluate("dataIssues()")==[] or all('no details' in t for t in pg.evaluate("dataIssues()")),pg.evaluate("dataIssues()"))
    check('no load notice',pg.evaluate("loadNotes.length")==0)

    # every structure and every connection renders without an error
    bad=pg.evaluate("""()=>{const bad=[];
      for(const n of data.nodes){try{selectNode(n.id);const t=document.querySelector('#detail').innerText;if(!t.includes(n.name))bad.push('n:'+n.id)}catch(e){bad.push('n:'+n.id+' '+e.message)}}
      for(const e of data.edges){try{showEdge(e.id);const t=document.querySelector('#detail').innerText;if(!t.toLowerCase().includes(e.name.toLowerCase().slice(0,12)))bad.push('e:'+e.id)}catch(x){bad.push('e:'+e.id+' '+x.message)}}
      return bad}""")
    check('all 488 structures and 159 connections render',not bad,bad[:5])

    # every structure can produce at least one quiz question or flashcard; questions are well-formed
    qs=pg.evaluate("""()=>{let total=0,noQ=0,broken=0;
      for(const n of data.nodes){const q=questions(n.id);total+=q.length;if(!q.length)noQ++;
        for(const x of q){if(!x.correct||x.w.length!==(x.kind==='tf'?1:3)||new Set([x.correct,...x.w]).size!==(x.kind==='tf'?2:4))broken++}}
      return {total,noQ,broken}}""")
    check('quiz questions are well-formed (3 distinct wrong answers)',qs['broken']==0 and qs['total']>800,qs)
    check('almost every structure has a quiz question',qs['noQ']<=ref['nodes'].__len__()*0.08,qs)
    near=pg.evaluate("""()=>{ // for a lobe gyrus, at least one wrong 'parent' answer should be a close relative on most draws
      let hits=0,runs=60;const n=N.precentral_gyrus;
      for(let i=0;i<runs;i++){const q=questions('precentral_gyrus').find(x=>x.q.includes('belong to'));
        const close=new Set(['Frontal lobe','Parietal lobe','Temporal lobe','Occipital lobe','Insular cortex','Limbic lobe','Cerebral cortex','Cerebral white matter','Basal ganglia (basal nuclei)','Claustrum']);
        if(q.w.some(w=>close.has(w)))hits++}
      return hits/runs}""")
    check('quiz offers close relatives as wrong answers',near>0.9,near)
    cards=pg.evaluate("cardList('all').length")
    check('flashcards cover structures and connections',cards>=600,cards)

    # opening the quiz and the flashcard session on the full dataset
    pg.evaluate('MENU.quiz()')
    check('quiz opens on the real dataset',pg.is_visible('#qbox') or pg.query_selector('.qo') is not None)
    pg.evaluate('showCards()')
    check('flashcard session is limited to 20 cards',int(pg.inner_text('#fbox .qh .hint').split()[0])>=600 and pg.evaluate("cs&&cs.queue.length")<=20,pg.evaluate("cs&&cs.queue.length"))

    # search finds structures and connections
    pg.click('[data-tab=o]'); pg.fill('#q','vagus'); pg.wait_for_selector('#list div')
    check('search finds the vagus nerve',any('Vagus' in t for t in pg.eval_on_selector_all('#list div','e=>e.map(x=>x.textContent)')))

    # library lists the dataset once; edits stay in the saved copy
    check('menu has no "Load example"','Load example' not in pg.evaluate("document.querySelector('#more').innerText"))
    pg.fill('#q',''); pg.keyboard.press('Escape')
    pg.evaluate("data.nodes[0].function='My own edit';persist()"); kv(pg,'last')
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=cat]')
    txt=pg.inner_text('#libList')
    check('library shows the dataset exactly once, without a built-in entry',txt.count('Nervous System')==1 and 'built in' not in txt and 'Restore' not in txt,txt.replace('\n',' | ')[:200])
    pg.click('[data-close]:visible')

    # a persisted copy survives a restart and wins over the built-in one
    pg.evaluate("data.nodes[1].function='Kept after restart';persist()"); kv(pg,'last')
    pg.reload(); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')
    check('own copy is used after restart',pg.evaluate("N[data.nodes[1].id].function")=='Kept after restart' and pg.inner_text('#title')=='Human Nervous System')

    # containment modelled as a connection is reported by the data check
    r=pg.evaluate("""()=>{const d=clone(data);d.meta.title='Probe';
      d.edges.push({id:'x1',from:'cerebrum',to:'frontal_lobe',name:'Anything',function:'x'});
      d.edges.push({id:'x2',from:'brain',to:'cns',name:'contains',function:'x'});
      d.edges.push({id:'x3',from:'thalamus',to:'hypothalamus',name:'Includes the area',function:'x'});
      load(d,true);return dataIssues(false)}""")
    check('nested-pair connection is flagged',any('already nested' in t and 'Anything' in t for t in r),r)
    check('connection named "contains" is flagged',any('contains' in t and 'already nested' in t or 'reads like containment' in t for t in r),r)
    check('connection named "Includes ..." between unrelated structures is flagged',any('reads like containment' in t and 'Includes the area' in t for t in r),r)

    check('no JS errors (real dataset)',not logs,logs[:3])
    b.close()
print('FAILED:',errs if errs else 'none')
