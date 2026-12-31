"""Tidy screens: short menu with a second page, choices above the cards folded into one line, structure page starts with the text.
Run: python3 tests/test_tidy.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
sk=json.loads((APP.parent/'buecher/skeletal-system.json').read_text(encoding='utf-8')); cb=json.loads((APP.parent/'buecher/cell-biology.json').read_text(encoding='utf-8'))
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    pg.goto((APP/'index.html').as_uri()); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false")
    for d in (sk,cb): ev("d=>addDataset(d)",d)
    ev("load(clone(lib['Human Skeletal System'].data),true)"); ev("showToday()")
    # menu
    vis="[...document.querySelectorAll('#more [data-m]')].filter(x=>x.checkVisibility({contentVisibilityAuto:true})&&!x.closest('details:not([open])')&&x.offsetParent).map(x=>x.dataset.m)"
    pg.click('[data-tab=m]'); one=ev(vis); check('More: the usual things first, rare ones folded',len(one)<=11 and {'cat','save','prompt'}<=set(one) and not {'lib','data','chk'}&set(one),one)
    pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); two=ev(vis); check('the folded part has the rare things',set(two)-set(one)>={'data','addN','addE','chk','exp','copy','link','img','imgst','imgclear','fresh'},two)
    # where am I: every page belongs to one of four places and has a way up
    ev("ACT.helpok();showToday()"); check('the explanation goes away for good',pg.locator('#helpBox').count()==0)
    for js,tab,up in (("showToday()",'t',''),("showPractice()",'l',''),("showMore()",'m',''),("showLearn()",'l','‹ Learn'),("showCards()",'l','‹ Learn'),("showQuiz()",'l','‹ Learn'),("showStudy()",'l','‹ Learn'),("showProgress()",'l','‹ Learn'),("showCases()",'l','‹ Learn'),("showRoots()",'l','‹ Learn'),("showConf()",'l','‹ Learn'),("showHear()",'l','‹ Learn'),("showPractice('speed')",'l','‹ Learn'),("selectNode('humerus')",'o','‹ Browse'),("showMap('humerus')",'o','‹ Humerus'),("showRoute('humerus')",'o','‹ Humerus'),("showSummary('humerus')",'o','‹ Humerus'),("showCmp('humerus')",'o','‹ Humerus'),("showEdge(data.edges[0].id)",'o','‹ ')):
        ev(js); on=ev("[...document.querySelectorAll('.tabs .on,.top .on')].map(x=>x.dataset.tab).join()"); c=pg.inner_text('#crumbs') if pg.is_visible('#crumbs') else ''
        check('place and way up: '+js,on==tab and (c.startswith(up) if up else c==''),(on,c))
    ev("showMore()"); ev("saveEntry(curTitle,lib[curTitle])"); check('an update in the background does not leave the page More',ev("curView.k")=='a' and pg.is_visible('#more'))
    ev("showCards()"); pg.click('#crumbs .lk'); check('the line on top leads to the start page of Learn',ev("curView.k")=='g'); ev("selectNode('humerus')"); pg.click('#crumbs .root'); check('or to the outline, structure still marked',ev("curView.k")=='o' and pg.is_visible('.tr.sel'))
    every=set(ev("Object.keys(MENU)")); ev("showPractice()"); ways=set(ev("[...document.querySelectorAll('#detail .ways [data-m]')].map(x=>x.dataset.m)"))
    hid=set(ev("[...document.querySelectorAll('#more [data-m]')].map(x=>x.dataset.m)")); check('nothing got lost: every action is on the page More or Learn',every-{'more','practice','backup','share','restore','geraete'}==hid|ways,every^(hid|ways))
    # one line instead of five fields
    for fn,sel in (("showLearn()",'#lscope'),("showCards()",'#cscope'),("quizScope='all';showQuiz()",'#qscope'),("showPractice()",'#pscope')):
        ev(fn); pg.wait_for_timeout(150); check(fn+': choices are folded, one line tells them',not pg.is_visible(sel) and not pg.is_visible('#sb_ds') and 'Skeletal' in pg.inner_text('#sbTx'),pg.inner_text('#sbTx'))
    ev("showLearn()"); pg.click('#sbTog'); check('a tap opens them',pg.is_visible('#lscope') and pg.is_visible('#sb_ds') and pg.is_visible('#lmode'))
    pg.select_option('#lmode','cards'); pg.wait_for_timeout(150); check('the line follows the choice','Flashcards only' in pg.inner_text('#sbTx') and pg.is_visible('#lmode'),pg.inner_text('#sbTx'))
    pg.fill('#sb_t','humerus'); pg.click('#sb_l [data-sbpick=humerus]'); pg.wait_for_timeout(200); check('a chosen structure is named, only one line',pg.locator('#sbTog').count()==1 and 'Humerus' in pg.inner_text('#sbTx'),pg.inner_text('#sbTx'))
    pg.click('#sbTog'); check('a second tap folds them',not pg.is_visible('#lmode')); check('the card is in the upper half',ev("document.querySelector('#lbox .fc').getBoundingClientRect().top")<300)
    pg.click('#crumbs [data-m=practice]'); check('the way up leads to all ways',ev("curView.k")=='g')
    # structure page
    ev("selectNode('humerus')"); y=ev("(()=>{const s=[...document.querySelectorAll('#detail .sec')].find(x=>x.textContent.startsWith('Function'));return s.getBoundingClientRect().top})()"); check('description is near the top',y<330,y)
    check('summary, map and compare are at their sections',all(pg.is_visible(x) for x in ('details [data-act=sum]','details [data-act=study-branch]','#detail [data-cmp]')))
    pg.click('[data-act=study-branch]'); check('all substructures join the study list',ev("studySet().size")==ev("branchIds('humerus').length"))
    ev("showToday()"); check('title is not shown twice',not pg.is_visible('#crumbs')); ev("selectNode('humerus')"); check('path to a structure stays',pg.is_visible('#crumbs'))
    # questions on a structure page
    first=set(); near=set(ev("(selectNode('humerus'),nearIds())"))
    for _ in range(12): ev("selectNode('humerus')"); first.add(ev("curQ.id"))
    check('first question is about the structure itself',first=={'humerus'},first); ids=set(ev("Array.from({length:40},()=>pickQ().id)")); check('then about its parts',ids<=near and len(ids)>3,len(ids))
    leaf=ev("data.nodes.find(n=>!(kids[n.id]||[]).length&&(kids[n.parent]||[]).length>3).id"); ev("i=>selectNode(i)",leaf); check('without parts: the neighbours join in',ev("nearIds().length")>3)
    pg.select_option('#qscope','all'); check('another choice counts only on structure pages',ev("nodeScope")=='all' and ev("quizScope")!='near'); ev("showQuiz()"); check('the quiz page has its own choice',ev("curScope()")!='near' and pg.locator('#qscope option[value=near]').count()==0); ev("nodeScope='near'")
    # way: examples
    a=ev("(()=>{const X=netAll();return Object.keys(X.N).find(i=>N[i]&&reachFrom(i,X).length>1)})()"); ev("i=>showRoute(i)",a); n=pg.locator('[data-rto]').count(); check('way: places to go to are offered',n>1,n); pg.click('[data-rto] >> nth=0'); check('and lead to a way along the arrows',pg.locator('#route .rst').count()>=3 and '↑' not in pg.inner_text('#route'))
    # text size
    size="s=>parseFloat(getComputedStyle(document.querySelector(s)).fontSize)"; sel=['#sbTog','#detail .ways b','#detail .ways small','#detail .sec>b']; ev("showPractice()"); s0=[ev(size,x) for x in sel]
    ev("fz='1.27';applyFz()"); s1=[ev(size,x) for x in sel]; check('larger text reaches menu, labels and lists',all(abs(y/x-1.27)<.02 for x,y in zip(s0,s1)),list(zip(s0,s1)))
    for v in ("showToday()","showPractice()","showLearn()","selectNode('humerus')","showCases()","showRoots()"): ev(v); pg.wait_for_timeout(80); check('larger text fits: '+v,ev("document.documentElement.scrollWidth")<=390)
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390); check('no JS errors',not je,je); b.close()
print('FAILED:',errs or 'none'); raise SystemExit(1 if errs else 0)
