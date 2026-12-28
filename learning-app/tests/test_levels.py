"""Four levels (thing, connection, pattern, example) without a subject: the bicycle dataset must work with the same code as medicine.
Run: python3 tests/test_levels.py"""
import functools, http.server, json, re, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
src=(APP/'index.html').read_text(encoding='utf-8'); code=src[src.index('<script>\n'):]
bad=re.findall(r'(?i)\b(?:diseases?|patients?|diagnosis|treatment|danger signs|krankheit\w*|warnzeichen|fahrrad|bicycle)\b',re.sub(r'/\*.*?\*/','',code,flags=re.S))
check('no words of a subject in the program',not bad,bad[:5])
BIKE=(APP/'tests/fixtures/fahrrad.json').read_text(encoding='utf-8'); D=json.loads(BIKE); C=D['cases']['list']
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
BASE='http://127.0.0.1:%d/learning-app/'%srv.server_address[1]; SHOT=Path(sys.argv[1]) if len(sys.argv)>1 else None
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block',device_scale_factor=1); je=[]
    pg=ctx.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate; txt=lambda:pg.inner_text('#detail')
    shot=lambda n:SHOT and pg.screenshot(path=str(SHOT/(n+'.png')))
    ctx.route('**/buecher/index.json',lambda r:r.abort())   # no catalog: the bicycle is all there is
    def boot(p='de.html'): pg.goto(BASE+p); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    boot(); ev("t=>importTexts([{name:'x',text:t}])",BIKE); pg.wait_for_function("curTitle==='Fahrrad'")
    pg.click('[data-tab=l]'); check('the tile takes the words of the dataset','Pannen & Fälle' in txt() and 'Krankheiten' not in txt()); shot('1')
    pg.click('#detail [data-m=cases]'); check('page: patterns to look up and all cases','Nachschlagen: Pannen (6)' in pg.text_content('#detail') and pg.locator('.patbox [data-xgo]').count()==6 and pg.locator('.cgo[data-case]').count()==len(C)); shot('2')
    pg.click('.patbox [data-xgo=kettenverschleiss]'); p=pg.locator('#detail .fnp').all_inner_texts(); check('pattern with its own parts and what it affects',len(p)==3 and p[1].startswith('Abhilfe:') and pg.locator('.fnp[data-warn]').count()==1 and 'Betroffene Teile'.lower() in pg.inner_text('#nrefs').lower()); shot('3')
    pg.click('#nrefs [data-xgo=kette]'); check('the thing names its patterns and cases','Pannen (2)' in pg.locator('.npat').text_content() and pg.locator('#ncases [data-case]').count()==1)
    pg.click('#ncases summary'); pg.click('#ncases [data-case]'); check('case: the four steps carry the words of the subject','Beobachten' in txt() and 'Prüfen' in txt() and 'Anamnese' not in txt()); pg.click('[data-cex="0"]'); shot('4')
    pg.click('[data-csus="1"]'); ev("(()=>{const c=caseOf(cr.id);for(const q of c.qs){casePick(0);caseNext()}for(let i=0;i<c.chain.length-1;i++)caseOrder(i)})()")
    check('solution: cause, repair, why nothing else','Ursache' in pg.inner_text('#cdx') and 'Reparatur' in pg.inner_text('#cact') and pg.locator('#cwhy .exr').count()==3 and pg.locator('#cdx [data-xgo=kettenverschleiss]').count()==1); pg.locator('#cdx').scroll_into_view_if_needed(); shot('5')
    ev("kvGet('last')"); ev("persist()"); pg.wait_for_timeout(300); ex=ev("JSON.stringify(data)"); check('export carries the cases',len(json.loads(ex)['cases']['list'])==len(C))
    boot(); check('everything is still there after a restart',ev("allCases().length")==len(C) and ev("Object.keys(caseProg).length")==1 and ev("!!caseProg[allCases()[0].id]"))
    ev("async t=>{const d=JSON.parse(t);d.meta.title='Rad 2';await addDataset(d)}",BIKE); check('the same dataset under another title keeps its links',ev("allCases().filter(c=>c.systems[0]==='Rad 2').every(c=>c.dis[0]==='Rad 2')") and ev("allCases().length")==2*len(C))
    r=ev("""()=>{const d={meta:{title:'X',pattern:{name:'<img src=x onerror=1>',parts:['A(+',3],warn:'x'}},nodes:[{id:'a',name:'A',function:'Text. A(+: more',refs:[['','b','B']]},{id:'b',name:'B',function:'thing'}],edges:[],
      cases:{words:{steps:['1']},list:[{id:'ok',title:'T',story:'S',qs:[{q:'q',o:[['a','b'],['c','d']],refs:[]}],chain:[[['','a','A'],'one'],[['','b','B'],'two']],dx:['only']},{id:'bad id',title:'T'},null,7]}};
      validate(d);lib.X={data:d};load(JSON.parse(JSON.stringify(d)),true);selectNode('a');const a=document.querySelectorAll('#detail .fnp').length,img=document.querySelectorAll('#detail img[onerror]').length;selectNode('b');const n=document.querySelector('.npat').textContent;showCases();const c=allCases().find(c=>c.systems[0]==='X');showCase(c.id,true);return [d.cases.list.length,'dx' in d.cases.list[0],a,img+document.querySelectorAll('#detail img[onerror]').length,n.includes('<img'),c.w.steps.length,document.querySelectorAll('#cq0').length]}""")
    check('a foreign file with damaged parts does no harm',r==[1,False,1,0,True,4,1],r)
    ctx.unroute('**/buecher/index.json'); ctx2=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx2.new_page(); pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    boot(); pg.wait_for_function("catItems.length>0"); ev("t=>importTexts([{name:'x',text:t}])",BIKE); pg.wait_for_function("curTitle==='Fahrrad'"); ev("async()=>{await loadCases(true);showCases()}"); check('two subjects side by side: neutral title, both kinds of cases',pg.inner_text('#detail h2').endswith('Fälle') and 'Krankheiten' not in pg.inner_text('#detail h2') and ev("caseAll().areas.length")==2 and pg.locator('[data-act=patget]').count()==1 and pg.locator('.cgo[data-case]').count()==len(C)+len(json.loads((APP.parent/'buecher/zugaben/beispiele-patientenfaelle-de.json').read_text())['cases']))
    pg.click('[data-act=patget]'); pg.wait_for_function("document.querySelectorAll('.patbox').length===2&&!document.querySelector('[data-act=patget]')"); check('the medical patterns come as a second box','Nachschlagen: Krankheiten (275)' in pg.text_content('#detail')); shot('6')
    ev("(async()=>{const c=allCases().find(c=>c.id==='infarct');showCase(c.id,true);caseSus(0);for(const q of c.qs){casePick(0);caseNext()}for(let i=0;i<c.chain.length-1;i++)caseOrder(i)})()"); check('medicine keeps its own steps',all(w in pg.inner_text('#detail') for w in ('Anamnese','Untersuchung','Diagnose','Therapie'))); shot('7')
    pg.locator('#cdx').scroll_into_view_if_needed(); shot('8'); check('no page overflow',ev("document.documentElement.scrollWidth")<=390)
    check('no script errors',not je,je[:3]); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
raise SystemExit(1 if errs else 0)
