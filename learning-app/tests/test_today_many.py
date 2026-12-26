"""Several datasets at once: one daily amount of new cards for all, order on Today, next dataset after a session, order in the catalog.
Run: python3 tests/test_today_many.py"""
from pathlib import Path
from playwright.sync_api import sync_playwright
URL=(Path(__file__).resolve().parent.parent/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def ds(t): return {'meta':{'title':t,'language':'English'},'nodes':[dict(id='r',name=t+' root',parent='',etymology='x',function='Root of the set.',images=[])]+[dict(id='n%d'%i,name='%s part %d'%(t,i),parent='r',etymology='x%d'%i,function='Does job %d in %s.'%(i,t),images=[]) for i in range(29)],'edges':[]}
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e)))
    ev=pg.evaluate
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    for t in ('Aaa','Bbb','Ccc','Ddd'): ev("d=>addDataset(d)",ds(t))
    ev("load(clone(lib.Aaa.data),true)"); ev("showToday()")
    t=pg.inner_text('#detail'); check('four datasets still give 20 new cards a day, not 80','20 new today' in t and 'to repeat' not in t,t[:120])
    # learn 15 cards in Aaa: 5 are left for every dataset
    ev("startCards()"); ev("(()=>{const c=cardList?1:0;const r=dayRec(P());r.n=15;saveProg();showToday()})()")
    check('what is learned in one dataset counts for all',ev("['Aaa','Bbb','Ddd'].map(t=>quota(t).new)")==[5,5,5] and '5 new today' in pg.inner_text('#detail'))
    # Ccc has cards to repeat, Ddd is started without any due
    ev("""(()=>{const now=Date.now(),c=(iv,due)=>({st:'review',ivl:iv,ease:2.5,step:0,due,lapses:0,seen:3});prog.Ccc={cards:{'n:n1':c(5,now-1000),'n:n2':c(5,now-1000)},quiz:{right:0,total:0}};prog.Ddd={cards:{'n:n1':c(9,now+9*864e5)},quiz:{right:0,total:0}};showToday()})()""")
    od=ev("[...document.querySelectorAll('.deck h3')].map(x=>x.firstChild.textContent.trim())")
    check('order: open, cards to repeat, started, new',od==['Aaa','Ccc','Ddd','Bbb'],od)
    check('header counts repeats and new cards','2 to repeat · 5 new today' in pg.inner_text('#detail'))
    # limit used up: other datasets can still get more on request
    ev("dayRec(P()).n=20;saveProg();showToday()")
    check('limit reached: header counts only repeats','2 to repeat · 0 new today' in pg.inner_text('#detail'))
    check('limit reached: a new dataset offers 20 more',pg.locator('[data-more="Bbb"]').count()==1 and 'Daily limit reached' in pg.locator('.deck').nth(3).text_content() and pg.locator('[data-more="Ccc"]').count()==0)
    # an empty session in Aaa leads to the dataset with repeats
    ev("showLearn(false)"); check('after a session the next dataset is offered','Next: Ccc (2 to repeat)' in pg.inner_text('#lbox'),pg.inner_text('#lbox')[:200])
    pg.click('#lbox [data-learn="Ccc"]'); check('the button opens it and starts',ev("curTitle")=='Ccc' and ev("ls.queue.length")==2)
    ev("showToday()"); check('datasets not started yet are folded away',not pg.is_visible('[data-more="Bbb"]')); pg.click('#unstarted summary'); pg.click('[data-more="Bbb"]'); check('20 more new cards start in the chosen dataset',ev("curTitle")=='Bbb' and ev("ls.queue.length")==20)
    ev("(async()=>{dlg.cat.showModal();catItems=[{title:'Aaa',file:'a.json'},{title:'Zzz',file:'z.json'}].map(e=>({...e,sub:subOf(null,'x')}));renderCatalog()})()")
    c=pg.locator('#catList .li').all_inner_texts(); check('catalog: what is not in the library comes first, button still belongs to its dataset','Zzz' in c[0] and pg.locator('#catList .li').nth(0).locator('[data-cadd="1"]').count()==1)
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390); check('no JS errors',not je,je); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
