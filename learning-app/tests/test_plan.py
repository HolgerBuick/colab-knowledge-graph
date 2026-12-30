"""Plan up to a date: amount of new cards per day, several simulated days, essentials first, dialog, settings, German page.
Run: python3 tests/test_plan.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
J=lambda n:json.loads((APP.parent/('buecher/%s.json'%n)).read_text(encoding='utf-8'))
DS=[J(n) for n in ('skeletal-system','cell-biology','immune-system','endocrine-system','urinary-system')]
SK,CB='Human Skeletal System','Cell Biology'
with sync_playwright() as pw:
    b=pw.chromium.launch(); cx=b.new_context(viewport={'width':390,'height':800}); pg=cx.new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    pg.clock.install(time='2026-03-02T10:00:00'); pg.clock.resume()
    pg.goto((APP/'index.html').as_uri()); pg.wait_for_selector('html[data-ready]')
    for d in DS: ev("d=>addDataset(d)",d)
    ev("t=>load(clone(lib[t].data),true)",SK); ev("showToday()")
    check('no plan: nothing changes',ev("newAmt()")==20 and pg.locator('#planLn').count()==0)
    # the first tap of a visit opens a window: closing it leaves Today on screen
    pg.click('[data-m=plan]'); pg.click('#dPlan [data-close]'); pg.wait_for_timeout(600); check('closing a window stays on Today',ev('curView.k')=='t' and pg.is_visible('#detail h2') and pg.inner_text('#detail h2')=='Today')
    # dialog
    pg.click('[data-m=plan]'); pg.wait_for_selector('#dPlan[open]')
    check('without a date nothing can be saved',pg.is_disabled('#p_ok') and 'Choose a date' in pg.inner_text('#p_info')); check('the open dataset is chosen',ev("planForm()")is None and pg.inner_text('#p_sum')=='Datasets: Skeletal System',pg.inner_text('#p_sum'))
    pg.fill('#p_date','2026-03-02'); check('today is too late',pg.is_disabled('#p_ok'))
    pg.fill('#p_date','2026-04-11'); f=ev("planForm()"); c=ev("planCalc(planForm())"); tot=ev("t=>deckKeys(t,'all').length",SK)
    check('40 days, the last six for repeating',c['days']==40 and c['rest']==6 and f['until']=='2026-04-05',(c,f['until'])); check('amount per day',c['left']==tot and c['per']==-(-tot//34),c['per'])
    pg.click('#p_sum'); pg.locator('#p_ds input').evaluate_all("l=>l.forEach(x=>{if(!x.checked)x.click()})"); check('too much is said, with the amount for the essentials','That is a lot' in pg.inner_text('#p_info') and 'essentials it would be' in pg.inner_text('#p_info'),pg.inner_text('#p_info'))
    pg.locator('#p_ds input').evaluate_all("(l,k)=>l.forEach(x=>{if(x.checked!==k.includes(x.value))x.click()})",[SK,CB])
    pg.check('#p_core'); per=ev("planCalc(planForm()).per"); pg.screenshot(path='/tmp/plan.png'); check('dialog fits',ev("document.querySelector('#dPlan').scrollWidth<=document.querySelector('#dPlan').clientWidth+1"))
    pg.click('#p_ok'); pg.wait_for_selector('#planLn'); pg.wait_for_timeout(500)
    check('Today shows the plan',"40 days left" in pg.inner_text('#planLn') and str(per)+' new today' in pg.inner_text('#detail'),pg.inner_text('#planLn')); check('button gone, the line takes its place',pg.locator('[data-m=plan]').count()==1)
    check('a chosen dataset is not under "not started"',ev("[...document.querySelectorAll('#unstarted [data-learn]')].map(x=>x.dataset.learn)").count(CB)==0); check('learning together takes the new cards of the plan',sorted(ev("mixPlan().src.map(i=>i.title)"))==sorted([SK,CB]))
    check('essentials come first',ev("cardPools(cardList('all')).f.every(c=>new Set(deckKeys(curTitle,'core')).has(c.key))"))
    # learn like a diligent person, with two days off; every card started in time, amount within a day stays the same
    r=ev("""async ()=>{const out=[],real=Date.now;let off=0;Date.now=()=>real()+off*DAY;const tick=()=>new Promise(r=>r());FUZZ=false;
      for(let d=0;d<40;d++){await tick();await tick();const p=planNow(),want=quota('').new;let got=0,same=true;
        if(d!==5&&d!==6)for(let g=0;g<200;g++){await tick();await tick();if(newAmt()!==p.per&&planNow().left)same=false;const m=mixPlan();if(!m.fresh)break;
          const t=m.src[0].title;withDeck(t,()=>{const c=cardPools(cardList('all')).f[0];P().cards[c.key]=schedule(null,4);dayRec(P()).n++});got++}
        out.push([p.days,p.left,want,got,same]);off++}
      Date.now=real;return out}""")
    left0=[i for i,x in enumerate(r) if x[1]==0]
    check('all cards are started before the last days',left0 and left0[0]<=34,left0[:1]); check('the amount stays the same during a day',all(x[4] for x in r)); check('after two days off a little more a day',r[4][2]<=r[7][2]<=r[4][2]+3,(r[4],r[7])); check('never more than the amount',all(x[3]<=x[2] for x in r),[x for x in r if x[3]>x[2] or not x[4]])
    # one learning day left
    ev("P().cards={};P().day=null;prog['Cell Biology'].cards={};prog['Cell Biology'].day=null;srs.plan={date:'2026-03-03',until:'2026-03-03',core:false,titles:['Cell Biology']};planC=undefined"); a=ev("newAmt()")
    ev("withDeck('Cell Biology',()=>{cardList('all').slice(0,30).forEach(c=>{P().cards[c.key]=schedule(null,4);dayRec(P()).n++})});planC=undefined"); check('last day: the rest stays available',ev("quota('').new")==a-30,(a,ev("quota('').new")))
    # settings keep the plan
    ev("openSrs()"); check('settings: number is set by the plan',pg.is_disabled('#s_new') and pg.is_visible('#s_plan') and ('a day: %s'%ev('newAmt()')) in pg.inner_text('#s_plan')); pg.click('#bSrs'); pg.wait_for_timeout(500); check('saving settings keeps plan and own number',ev("srs.plan.titles[0]")==CB and ev("srs.newPerDay")==20)
    # the day itself, afterwards, end, restart
    for date,t in (('2026-03-02','Today is the day'),('2026-02-20','has passed')):
        ev("d=>{srs.plan={date:d,until:d,core:false,titles:['Cell Biology']};planC=undefined;showToday()}",date); check('line: '+t,t in pg.inner_text('#planLn') and ev("newAmt()")==20)
    pg.click('#planLn'); pg.fill('#p_date','2026-05-01'); pg.click('#p_ok'); pg.wait_for_timeout(500); ev("kvGet('srs')"); pg.reload(); pg.wait_for_selector('html[data-ready]'); check('plan survives a restart',ev("srs.plan&&srs.plan.date")=='2026-05-01')
    ev("showToday()"); pg.click('#planLn'); pg.click('#p_end'); pg.wait_for_timeout(500); check('plan ended',ev("srs.plan")is None and pg.locator('#planLn').count()==0 and ev("newAmt()")==20)
    check('damaged plans are ignored',ev("[{date:'x'},{date:'2026-01-01',until:'2026-01-01'},5].every(p=>!sanitizeSrs({plan:p}).plan)")); check('a plan for datasets that are gone does nothing',ev("(srs.plan={date:'2026-05-01',until:'2026-05-01',core:false,titles:['Gone']},planC=undefined,newAmt()===20&&planLine()==='')"))
    # German
    g=cx.new_page(); g.on('pageerror',lambda e:je.append(str(e))); g.goto((APP/'de.html').as_uri()); g.wait_for_selector('html[data-ready]'); g.evaluate("d=>{addDataset(d);load(clone(lib[d.meta.title].data),true)}",json.loads((APP.parent/'buecher/de/skeletal-system.json').read_text(encoding='utf-8'))); g.evaluate("openPlan()"); g.fill('#p_date','2030-01-01')
    x=g.inner_text('#dPlan'); check('German dialog','Neue Karten am Tag' in x and 'Datensätze: Skelet' in x and not any(w in x for w in ('Date\n',' the ','cards')),x)
    g.click('#p_ok'); g.wait_for_timeout(300); g.evaluate("showToday()"); check('German line',g.inner_text('#planLn').strip().startswith('Noch ') and 'noch neu' in g.inner_text('#planLn'),g.inner_text('#planLn'))
    g.screenshot(path='/tmp/plan_de.png'); g.evaluate("openPlan()"); g.screenshot(path='/tmp/plan_de2.png')
    check('no page errors',not je,je); b.close()
print('FAILED:',errs if errs else 'none')
