"""Spaced repetition (Anki-style scheduler): intervals, learning steps, lapses, daily limits, migration, UI, settings.
Run: python3 tests/test_srs.py"""
import json, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def ready(pg): pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')
def kv(pg,key): return pg.evaluate('kvGet(%s)'%json.dumps(key))
def small(title,n=30):
    nodes=[{"id":"r","name":"Root","function":"top of "+title}]+[{"id":"n%d"%i,"name":"Part %d"%i,"parent":"r","function":"does thing %d"%i} for i in range(n)]
    return {"meta":{"title":title},"nodes":nodes,"edges":[]}
tmp=Path(tempfile.mkdtemp(prefix='wgsrs_'))
fa=tmp/'a.json'; fa.write_text(json.dumps(small('Alpha set')),encoding='utf-8')
M=60000; D=864e5
with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True); pg=ctx.new_page(); je=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); ready(pg)
    pg.evaluate("FUZZ=false")
    N0=pg.evaluate("Date.now()")
    def sch(card,r): return pg.evaluate("schedule(%s,%d,%d)"%(json.dumps(card),r,N0))
    # ---- learning steps (1m, 10m, graduate to 1 day)
    c=sch(None,3); check('new + Good: step 2, due in 10 min',c['st']=='learn' and c['step']==1 and c['due']==N0+10*M,c)
    c1=sch(None,1); check('new + Again: step 1, due in 1 min',c1['st']=='learn' and c1['step']==0 and c1['due']==N0+M)
    ch=sch(None,2); check('new + Hard: average of first two steps (5.5 min)',ch['due']==N0+round(5.5*M),ch)
    g=sch(c,3); check('last step Good: graduates to review with 1 day',g['st']=='review' and g['ivl']==1,g)
    e=sch(None,4); check('new + Easy: review with 4 days',e['st']=='review' and e['ivl']==4,e)
    # ---- review intervals
    r={'st':'review','step':0,'ivl':10,'ease':2.5,'lapses':0,'due':0,'seen':3,'b':4}
    check('review Good: ivl*ease',sch(r,3)['ivl']==25 and sch(r,3)['ease']==2.5)
    check('review Hard: x1.2, ease -0.15',sch(r,2)['ivl']==12 and abs(sch(r,2)['ease']-2.35)<1e-9)
    check('review Easy: x ease x1.3, ease +0.15',sch(r,4)['ivl']==33 and abs(sch(r,4)['ease']-2.65)<1e-9)
    la=sch(r,1); check('review Again: lapse, relearn 10 min, ease -0.2, interval reset to 1',la['st']=='relearn' and la['lapses']==1 and la['due']==N0+10*M and abs(la['ease']-2.3)<1e-9 and la['ivl']==1,la)
    rg=sch(la,3); check('relearn + Good: back in review',rg['st']=='review' and rg['ivl']>=1,rg)
    low={**r,'ease':1.35}; check('ease never falls below 130 %',sch(sch(low,1),1)['ease']>=1.3)
    big={**r,'ivl':3000,'ease':4}; check('interval is capped',sch(big,4)['ivl']<=3650)
    # ---- button labels
    pv=pg.evaluate("previewLabels(null)"); check('preview of a new card: 1m, 5.5m->6m, 10m, 4d',pv[0]=='1m' and pv[2]=='10m' and pv[3]=='4d',pv)
    # ---- migration of Leitner cards
    old=pg.evaluate("normCard({b:4,due:123,seen:6})"); check('old box 4 becomes a 7-day review card',old['st']=='review' and old['ivl']==7 and old['seen']==6,old)
    old1=pg.evaluate("normCard({b:1,due:5,seen:1})"); check('old box 1 becomes a learning card',old1['st']=='learn')
    # ---- UI: import, Today counts, daily limit, four buttons
    pg.click('[data-wel]'); pg.set_input_files('#file',[str(fa)]); pg.wait_for_function("document.querySelector('#title').textContent==='Alpha set'")
    pg.evaluate("srs.newPerDay=5"); pg.click('[data-tab=t]')
    t=pg.locator('.deck').first.inner_text().lower()
    check('Today limits new cards per day (5 new)','5 new' in t and 'to review' not in t,t[:120])
    pg.click('[data-tab=l]'); pg.click('[data-pg=learn]'); pg.wait_for_selector('#lbox .fc')
    check('session holds only the 5 allowed new cards',pg.evaluate("ls.queue.length")==5)
    pg.click('[data-act=lflip]')
    lab=pg.locator('.rt4 button').all_inner_texts()
    check('four rating buttons with times',len(lab)==4 and 'Again' in lab[0] and '1m' in lab[0] and 'Good' in lab[2] and '10m' in lab[2] and '4d' in lab[3],lab)
    pg.click('[data-lrate="4"]')
    c=pg.evaluate("Object.values(P().cards)[0]"); check('Easy in the UI graduates the card (4 days)',c['st']=='review' and c['ivl']==4,c)
    check('new-card counter of the day is kept',pg.evaluate("quota('Alpha set').new")==4,pg.evaluate("quota('Alpha set')"))
    # finish the session with Easy and offer 20 more
    g=0
    while pg.locator('#lbox [data-act=today]').count()==0 and g<30:
        pg.click('[data-act=lflip]'); pg.click('[data-lrate="4"]'); g+=1
    check('session ends after the limit and offers more new cards',pg.locator('[data-act=morenew]').count()==1,g)
    pg.click('[data-act=morenew]'); pg.wait_for_selector('#lbox .fc')
    check('"20 more" adds new cards to today',pg.evaluate("ls.queue.length")>=15,pg.evaluate("ls.queue.length"))
    # ---- review question: wrong answer -> Again at once, right -> Hard/Good/Easy
    pg.evaluate("Object.values(P().cards).forEach(s=>s.due=0);saveProg();startLearn()")
    pg.wait_for_selector('#lbox .fc')
    for _ in range(40):
        if pg.evaluate("ls.step&&ls.step.mode")=='q': break
        pg.click('[data-act=lflip]'); pg.click('[data-lrate="4"]')
    if pg.evaluate("ls.step&&ls.step.mode")=='q':
        k=pg.evaluate("ls.queue[0].key"); ok=pg.evaluate("ls.step.ok")
        wrong=0 if ok!=0 else 1
        pg.click('[data-lopt="%d"]'%wrong)
        c=pg.evaluate("P().cards[%s]"%json.dumps(k))
        check('wrong answer to a review question = Again (relearning, lapse counted)',c['st']=='relearn' and c['lapses']==1,c)
    else: check('a review question appeared',False)
    # ---- learn modes: cards + questions, flashcards only, questions only
    pg.evaluate("Object.keys(P().cards).forEach(k=>delete P().cards[k]);saveProg();showLearn()"); pg.wait_for_selector('#lbox .fc')
    check('mode menu offers the ways to learn',pg.locator('#lmode option').count()==8)
    check('mix: a new card is a flashcard first',pg.evaluate("ls.step.mode")=='c')
    pg.click('[data-act=lflip]'); pg.click('[data-lrate="3"]')
    seen=[]
    for _ in range(12):
        seen.append(pg.evaluate("ls.step.mode+':'+(ls.queue[0].retry?'r':'n')"))
        if pg.evaluate("ls.queue[0].retry"): break
        pg.click('[data-act=lflip]'); pg.click('[data-lrate="4"]')
    check('mix: a card that comes back after a rating is asked as a question',pg.evaluate("ls.queue[0].retry")==False or pg.evaluate("ls.step.mode")=='q',seen)
    pg.select_option('#lmode','quiz'); pg.wait_for_selector('#lbox .fc')
    check('questions only: even a new card is a multiple-choice question',pg.evaluate("ls.step.mode")=='q' and pg.locator('[data-lopt]').count()==4)
    kk=pg.evaluate("ls.queue[0].key"); ok=pg.evaluate("ls.step.ok"); pg.click('[data-lopt="%d"]'%ok)
    check('questions only: right answer offers Hard / Good / Easy',pg.locator('[data-lrate]').count()==3)
    pg.click('[data-lrate="3"]'); check('rating the question schedules the card',pg.evaluate("P().cards[%s].st"%json.dumps(kk)) in ('learn','review'))
    pg.select_option('#lmode','cards'); pg.wait_for_selector('#lbox .fc')
    pg.evaluate("Object.values(P().cards).forEach(s=>{s.st='review';s.ivl=5;s.due=0});saveProg();startLearn()")
    check('flashcards only: even a review card is a flashcard',pg.evaluate("ls.step.mode")=='c' and pg.locator('[data-act=lflip]').count()==1)
    pg.select_option('#lmode','mix')
    # ---- undo the last answer
    pg.evaluate("Object.keys(P().cards).forEach(k=>delete P().cards[k]);P().day=null;saveProg();learnMode='cards';showLearn()"); pg.wait_for_selector('#lbox .fc')
    check('no undo button before the first answer',pg.locator('[data-act=undo]').count()==0)
    k0=pg.evaluate("ls.queue[0].key"); n0=pg.evaluate("ls.queue.length")
    pg.click('[data-act=lflip]'); pg.click('[data-lrate="4"]')
    check('after an answer the card is scheduled and an undo button appears',pg.evaluate("P().cards[%s].st"%json.dumps(k0))=='review' and pg.locator('[data-act=undo]').count()==1)
    pg.click('[data-act=undo]')
    check('undo: card data, day counter, queue and progress are back as before',pg.evaluate("P().cards[%s]"%json.dumps(k0)) is None and pg.evaluate("ls.queue.length")==n0 and pg.evaluate("ls.queue[0].key")==k0 and pg.evaluate("ls.done")==0 and not (pg.evaluate("P().day")or{}).get('n'),pg.evaluate("P().day"))
    check('undo button gone again',pg.locator('[data-act=undo]').count()==0)
    # questions: wrong answer then Next, then undo restores quiz statistics
    pg.evaluate("learnMode='quiz';startLearn()"); pg.wait_for_selector('[data-lopt]')
    q0=pg.evaluate("({...P().quiz})"); kq=pg.evaluate("ls.queue[0].key"); ok=pg.evaluate("ls.step.ok")
    pg.click('[data-lopt="%d"]'%((ok+1)%4)); pg.click('[data-act=lnext]'); pg.wait_for_selector('[data-act=undo]')
    pg.click('[data-act=undo]'); pg.wait_for_selector('[data-lopt]')
    check('undo of a wrong answer restores the card and the quiz statistics',pg.evaluate("P().cards[%s]"%json.dumps(kq)) is None and pg.evaluate("P().quiz.total")==q0['total'] and pg.evaluate("ls.queue[0].key")==kq)
    # flashcard mode (own page of cards)
    pg.evaluate("learnMode='mix';showCards()"); pg.wait_for_selector('#fbox .fc')
    kc=pg.evaluate("cs.queue[0].key"); pg.click('[data-act=cflip]'); pg.click('[data-crate="3"]')
    pg.click('[data-act=undo]')
    check('flashcard page: undo works too',pg.evaluate("cs.queue[0].key")==kc and pg.evaluate("P().cards[%s]"%json.dumps(kc)) is None)
    # ---- progress view
    pg.evaluate("showProgress()")
    pt=pg.inner_text('#detail').lower(); check('progress shows learning/young/mature and lapses','young' in pt and 'mature' in pt and 'lapse' in pt,pt[:200])
    # ---- settings dialog
    pg.evaluate("openSrs()")
    pg.click('dialog[open] .adv>summary'); pg.fill('#s_new','7'); pg.fill('#s_steps','2 20'); pg.fill('#s_grad','2'); pg.click('#bSrs')
    pg.wait_for_timeout(300)
    s=kv(pg,'srs'); check('settings saved',s and s['newPerDay']==7 and s['steps']==[2,20] and s['grad']==2,s)
    pg.evaluate("openSrs()"); pg.click('dialog[open] .adv>summary'); pg.fill('#s_steps','abc'); pg.click('#bSrs')
    check('invalid steps are rejected with a message','minutes' in pg.inner_text('#s_err'))
    pg.evaluate("document.querySelector('#dSrs').close()")
    kv(pg,'last'); pg.wait_for_timeout(500); pg.reload(); ready(pg)
    check('settings survive a restart',pg.evaluate("srs.newPerDay")==7 and pg.evaluate("srs.steps.join(' ')")=='2 20')
    # ---- own times: fixed steps, then again and again (or finished); forgotten cards start again
    pg.evaluate("openSrs()"); pg.select_option('#s_own','1')
    check('own times: rows and units are shown, automatic fine values hidden',pg.locator('#s_times .trow2').count()==6 and not pg.locator('#dSrs .adv').is_visible())
    while pg.locator('#s_times .trow2').count()>2: pg.locator('#s_times .trow2 button').last.click()
    rows=pg.locator('#s_times .trow2')
    rows.nth(0).locator('input').fill('5'); rows.nth(0).locator('select').select_option('60')
    rows.nth(1).locator('input').fill('2'); rows.nth(1).locator('select').select_option('1440')
    pg.locator('#s_cyc input').fill(''); pg.click('#bSrs')
    check('own times: an empty field is reported','whole number' in pg.inner_text('#s_err'))
    pg.locator('#s_cyc input').fill('1'); pg.click('#bSrs'); pg.wait_for_timeout(300)
    s=kv(pg,'srs'); check('own times saved',s['own'] and s['ownSteps']==[300,2880] and s['ownCycle']==43200,s)
    N1=pg.evaluate("Date.now()")
    def own(card,r): return pg.evaluate("schedule(%s,%d,%d)"%(json.dumps(card),r,N1))
    a=own(None,3); check('own: new + Good comes after 5 hours',a['k']==1 and a['due']==N1+300*M and a['st']=='learn',a)
    check('own: a time of hours does not come back in the same session',not pg.evaluate("comesBack(%s)"%json.dumps(a)))
    b2=own(a,3); b3=own(b2,3); b4=own(b3,3)
    check('own: then 2 days, then every month again and again',b2['ivl']==2 and b3['ivl']==30 and b4['ivl']==30 and b4['k']==3,[b2,b3,b4])
    f=own(b4,1); g=own(f,3)
    check('own: forgotten in the repeating stage starts again with the short times',f['k']==0 and f['due']==N1+M and f['lapses']==1 and g['k']==1 and g['due']==N1+300*M,[f,g])
    check('own: forgotten card is shown again at once',pg.evaluate("comesBack({st:'relearn',due:Date.now()+%d})"%M))
    old=own({'st':'review','ivl':45,'ease':2.5,'due':0,'seen':9},3); check('own: a mature automatic card goes to the repeating stage',old['k']==3 and old['ivl']==30,old)
    pg.evaluate("srs.ownCycle=0")
    d=own(b3,3); check('own: without repeating the card is finished',d['due']>=4e15 and pg.evaluate("ivlLabel(%s,0)"%json.dumps(d))=='finished',d)
    # a finished card comes back when repeating is switched on or the automatic times are chosen again
    pg.evaluate("P().cards['n:n3']=%s"%json.dumps(d))
    pg.evaluate("srs.ownCycle=43200;ownPull()"); c=pg.evaluate("P().cards['n:n3']"); check('own: repeating switched on again brings the card back',c['due']<N1+31*D,c)
    pg.evaluate("P().cards['n:n3']=%s;saveProg();openSrs()"%json.dumps(d)); pg.select_option('#s_own',''); pg.click('#bSrs'); pg.wait_for_timeout(300)
    c=pg.evaluate("P().cards['n:n3']"); check('back to automatic: the finished card has a date again',not kv(pg,'srs')['own'] and c['due']<N1+200*D,c)
    a=pg.evaluate("schedule(%s,3)"%json.dumps(c)); check('automatic scheduling drops the own position',a.get('k') is None and a['st']=='review',a)
    # ---- progress merge keeps schedule data
    r=pg.evaluate("mergeProgress({kind:'wg-progress',version:1,progress:{'Alpha set':{cards:{'n:n3':{st:'review',step:0,ivl:40,ease:2.2,lapses:2,due:%d,seen:99,b:5}},quiz:{right:0,total:0}}}})"%(N0+40*D)) if pg.evaluate("typeof mergeProgress")=='function' else None
    c=pg.evaluate("P().cards['n:n3']")
    check('progress import keeps interval, ease and lapses',c and c.get('ivl')==40 and c.get('lapses')==2 and abs(c.get('ease')-2.2)<1e-9,c)
    check('no script errors',not je,je)
    b.close()
print('FAILED:',errs if errs else 'none')
