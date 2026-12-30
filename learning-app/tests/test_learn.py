"""Phase 2 tests: Today start page, bottom navigation, unified learn session (cards and quiz questions together).
Run: python3 tests/test_learn.py"""
import json, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
BRAIN=ROOT/'tests'/'fixtures'/'brain_example.json'
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def ready(pg): pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')
def kv(pg,key): return pg.evaluate('kvGet(%s)'%json.dumps(key))
def small(title,n=8):
    nodes=[{"id":"r","name":"Root","function":"top of "+title}]+[{"id":"n%d"%i,"name":"Part %d of %s"%(i,title),"parent":"r","function":"does thing %d"%i,"etymology":"Latin word %d"%i} for i in range(n)]
    edges=[{"id":"e%d"%i,"from":"n%d"%i,"to":"n%d"%(i+1),"name":"link %d"%i,"function":"carries %d"%i} for i in range(n-1)]
    return {"meta":{"title":title},"nodes":nodes,"edges":edges}
tmp=Path(tempfile.mkdtemp(prefix='wglearn_'))
fa=tmp/'a.json'; fa.write_text(json.dumps(small('Alpha set')),encoding='utf-8')
fb=tmp/'b.json'; fb.write_text(json.dumps(small('Beta set',5)),encoding='utf-8')

with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True); pg=ctx.new_page(); je=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); ready(pg)
    check('four places: Today, Learn, Browse below, More at the top',pg.locator('.tabs button span').all_inner_texts()==['Today','Learn','Browse'] and pg.is_visible('.top .hb-mehr'))
    pg.click('[data-tab=l]'); check('empty start: Learn asks for a dataset first',pg.is_visible('#toast') and 'Import a dataset' in pg.inner_text('#toast'))
    pg.click('[data-wel]'); pg.set_input_files('#file',[str(fa),str(fb)]); pg.wait_for_function("document.querySelector('#title').textContent==='Alpha set'")
    pg.wait_for_function("Object.keys(lib).length===2")

    # ---- Today
    pg.click('[data-tab=t]')
    check('Today page shows both datasets',pg.inner_text('#crumbs')=='Today' and pg.locator('.deck').count()==2)
    check('current dataset is first and marked open','open' in pg.locator('.deck').first.inner_text() and 'Alpha set' in pg.locator('.deck').first.inner_text())
    info=pg.evaluate("deckInfo('Alpha set')")
    check('card counts of a saved dataset equal the live card list',info['total']==pg.evaluate("cardList('all').length") and info['fresh']==info['total'] and info['due']==info['total'],info)
    check('Today: bottom bar highlights Today',pg.evaluate("document.querySelector('.tabs button.on').dataset.tab")=='t')
    check('Today: the Learn button names the number of cards (at most 20)',pg.locator('[data-learn="Alpha set"]').inner_text().endswith('(%d)'%min(20,info['total'])),pg.locator('[data-learn="Alpha set"]').inner_text())
    # starting from the second deck opens that dataset
    pg.click('[data-learn="Beta set"]'); pg.wait_for_selector('#lbox .fc')
    check('Learn from another deck opens it',pg.inner_text('#title')=='Beta set' and 'Beta set' in pg.inner_text('#lbox'))

    # ---- Learn, new cards: flashcard mode
    pg.click('[data-tab=t]'); pg.click('[data-learn="Alpha set"]'); pg.wait_for_selector('#lbox .fc')
    check('Learn: bottom bar highlights Learn',pg.evaluate("document.querySelector('.tabs button.on').dataset.tab")=='l')
    st=pg.evaluate("({n:ls.queue.length,modes:ls.queue.map(c=>!!P().cards[c.key])})")
    check('new cards: all in the session, none seen before',st['n']==pg.evaluate("Math.min(20,deckInfo('Alpha set').total)") and not any(st['modes']),st)
    check('new card is a flashcard (Show answer)',pg.locator('[data-act=lflip]').count()==1)
    pg.click('[data-act=lflip]'); check('answer is shown with rating buttons',pg.locator('[data-lrate="3"]').count()==1 and pg.locator('[data-lrate="1"]').count()==1)
    before=pg.evaluate("ls.queue.length"); key=pg.evaluate("ls.queue[0].key")
    pg.click('[data-lrate="3"]')
    c=pg.evaluate("P().cards[%s]"%json.dumps(key))
    check('Good on a new card: next learning step (10 min), comes back this session',c['st']=='learn' and c['step']==1 and c['seen']==1 and 5*6e4<c['due']-pg.evaluate("Date.now()")<=10*6e4+2000 and pg.evaluate("ls.queue.length")==before and pg.evaluate("ls.done")==0 and pg.evaluate("ls.queue.some(c=>c.key==%s&&c.retry)"%json.dumps(key)),c)
    key2=pg.evaluate("ls.queue[0].key")
    pg.click('[data-act=lflip]'); pg.click('[data-lrate="1"]')
    c2=pg.evaluate("P().cards[%s]"%json.dumps(key2))
    check("Again on a new card: back to step 1 (1 min), comes back this session",c2['st']=='learn' and c2['step']==0 and pg.evaluate("ls.queue.some(c=>c.key==%s&&c.retry)"%json.dumps(key2)) and pg.evaluate("ls.done")==0,c2)
    check('progress is saved',kv(pg,'prog') is not None)

    # ---- make everything due, then learn: seen cards come as questions
    pg.evaluate("Object.values(P().cards).forEach(s=>s.due=0);saveProg()")
    pg.click('[data-tab=t]'); pg.click('[data-learn="Alpha set"]'); pg.wait_for_selector('#lbox .fc')
    modes=pg.evaluate("ls.queue.map(c=>!!P().cards[c.key])")
    check('session mixes seen cards (as questions) and new cards (as flashcards)',any(modes) and not all(modes),modes)
    # walk through the session, answering questions right or wrong on purpose
    quiz0=pg.evaluate("({...P().quiz})"); right=wrong=cards=0; guard=0
    while pg.locator('#lbox [data-act=today]').count()==0 and guard<80:
        guard+=1
        if pg.locator('[data-lopt]').count():
            ok=pg.evaluate("ls.step.ok"); k=pg.evaluate("ls.queue[0].key"); b0=pg.evaluate("P().cards[%s].b"%json.dumps(k))
            if guard%3==0:      # wrong on purpose
                pick=(ok+1)%pg.locator('[data-lopt]').count(); pg.click('[data-lopt="%d"]'%pick); wrong+=1
                check('wrong answer: red/green feedback and explanation shown',pg.locator('.qo.no').count()==1 and pg.locator('.qo.ok').count()==1 and pg.locator('.fdb.no').count()==1)
                check('wrong answer: card falls back to box 1',pg.evaluate("P().cards[%s].b"%json.dumps(k))==1)
            else:
                pg.click('[data-lopt="%d"]'%ok); right+=1
                if right==1: check('right answer: green feedback and Hard/Good/Easy to choose',pg.locator('.fdb.ok').count()==1 and pg.locator('[data-lrate]').count()==3)
            if not pg.locator('[data-lopt]').first.is_disabled(): check('options locked after answering',False)
            if guard%3==0: pg.click('[data-act=lnext]')
            else: pg.click('[data-lrate="3"]')
        elif pg.locator('[data-act=lflip]').count():
            pg.click('[data-act=lflip]'); pg.click('[data-lrate="3"]'); cards+=1
    check('session finishes',pg.locator('#lbox [data-act=today]').count()==1 and guard<80,guard)
    qz=pg.evaluate("P().quiz")
    check('quiz statistics count the answers from the session',qz['total']-quiz0['total']==right+wrong and qz['right']-quiz0['right']==right,(qz,quiz0,right,wrong))
    check('summary names the number of studied cards','studied' in pg.inner_text('#lbox'),pg.inner_text('#lbox')[:120])
    done=pg.evaluate("ls.done"); check('every card of the session is done',done==pg.evaluate("ls.total"),done)

    # ---- after the session nothing of Alpha is due
    info=pg.evaluate("deckInfo('Alpha set')")
    check('Today after the session: counts consistent',info['due']==info['total']-sum(1 for k,v in pg.evaluate("P().cards").items() if v['due']>pg.evaluate("Date.now()")),info)
    pg.click('[data-act=today]')
    check('Today button in the summary opens Today',pg.inner_text('#crumbs')=='Today')
    # fully learned deck shows caught-up state
    pg.evaluate("Object.values(P().cards).forEach(s=>{s.st='review';s.ivl=30;s.ease=2.5;s.step=0;s.due=Date.now()+5*864e5;s.b=5});saveProg();showToday()")
    t=pg.locator('.deck').first.inner_text()
    check('caught-up deck: no Learn button, shows mastered and next time','All caught up' in t and pg.locator('[data-learn="Alpha set"]').is_disabled() and 'mature' in t and 'next card in' in t,t[:200])

    # ---- Today is the start page after a restart; back button restores views
    kv(pg,'last'); pg.reload(); ready(pg)
    check('restart: starts on Today',pg.inner_text('#crumbs')=='Today' and pg.evaluate("document.querySelector('.tabs button.on').dataset.tab")=='t')
    check('restart: the outline is one tap away',(pg.click('[data-tab=o]') or True) and pg.is_visible('#tree .tr'))
    check('restart: progress persisted',pg.evaluate("deckInfo('Alpha set').mastered")>0)

    # ---- scope select in Learn
    pg.click('[data-tab=o]'); pg.click('#tree .tr >> nth=0'); pg.click('[data-tab=l]'); pg.click('[data-pg=learn]'); pg.wait_for_selector('#lscope')
    check('Learn offers a scope when an item is selected',pg.locator('#lscope option').count()==3)
    pg.select_option('#lscope','node'); pg.wait_for_selector('#lbox')
    check('scope "this item only" limits the session',pg.evaluate("ls.all")<=2,pg.evaluate("ls.all"))
    check('no JS errors',not je,je)
    ctx.close()

    # ---- desktop: header buttons instead of the bottom bar
    ctx=b.new_context(viewport={'width':1100,'height':800}); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); ready(pg); pg.click('[data-wel]'); pg.set_input_files('#file',str(BRAIN)); pg.wait_for_function("document.querySelector('#title').textContent.length>0&&document.querySelector('#title').textContent!=='Study app'")
    check('desktop: the four places are at the top',pg.is_visible('.tabs') and pg.evaluate("document.querySelector('.tabs').getBoundingClientRect().bottom<=document.querySelector('#panes').getBoundingClientRect().top"))
    pg.click('[data-tab=t]'); check('desktop: Today has the page to itself, the outline belongs to Browse',pg.inner_text('#crumbs')=='Today' and not pg.is_visible('#tree'))
    pg.click('[data-tab=l]'); pg.click('[data-pg=learn]'); pg.wait_for_selector('#lbox'); check('desktop: Learn opens',pg.inner_text('#detail h2')=='Study round')
    pg.click('[data-tab=o]'); check('desktop: Browse leaves the learning page',pg.locator('#lbox').count()==0 and pg.is_visible('#tree'))
    check('desktop: no JS errors',not je,je)
    ctx.close(); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
raise SystemExit(1 if errs else 0)
