"""Tidy screens: short menu with a second page, choices above the cards folded into one line, structure page starts with the text.
Run: python3 tests/test_tidy.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
sk=json.loads((APP/'datasets/skeletal-system.json').read_text(encoding='utf-8')); cb=json.loads((APP/'datasets/cell-biology.json').read_text(encoding='utf-8'))
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate
    pg.goto((APP/'index.html').as_uri()); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false")
    for d in (sk,cb): ev("d=>addDataset(d)",d)
    ev("load(clone(lib['Human Skeletal System'].data),true)"); ev("showToday()")
    # menu
    vis="[...document.querySelectorAll('#dMenu [data-m]')].filter(x=>x.offsetParent).map(x=>x.dataset.m)"
    pg.click('#bMenu'); one=ev(vis); check('first page of the menu is short',len(one)<=14 and 'practice' in one and 'chk' not in one,len(one)); check('it fits without scrolling',ev("dlg.menu.scrollHeight<=dlg.menu.clientHeight+1"))
    pg.click('[data-mp="2"]'); two=ev(vis); check('second page has the rare things',set(two)>={'addN','addE','prompt','chk','exp','copy','link','img','imgst','imgclear','fresh'} and not set(one)&set(two),two)
    pg.click('[data-mp="1"]'); check('back to the first page',ev(vis)==one); pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    every=set(ev("Object.keys(MENU)")); ev("showPractice()"); ways=set(ev("[...document.querySelectorAll('.ways [data-m]')].map(x=>x.dataset.m)"))
    hid=set(ev("[...document.querySelectorAll('#dMenu [data-m]')].map(x=>x.dataset.m)")); check('nothing got lost: every action is in the menu or on the page of ways',every==hid|ways,every^(hid|ways))
    # one line instead of five fields
    for fn,sel in (("showLearn()",'#lscope'),("showCards()",'#cscope'),("quizScope='all';showQuiz()",'#qscope'),("showPractice()",'#pscope')):
        ev(fn); pg.wait_for_timeout(150); check(fn+': choices are folded, one line tells them',not pg.is_visible(sel) and not pg.is_visible('#sb_ds') and 'Skeletal' in pg.inner_text('#sbTx'),pg.inner_text('#sbTx'))
    ev("showLearn()"); pg.click('#sbTog'); check('a tap opens them',pg.is_visible('#lscope') and pg.is_visible('#sb_ds') and pg.is_visible('#lmode'))
    pg.select_option('#lmode','cards'); pg.wait_for_timeout(150); check('the line follows the choice','Flashcards only' in pg.inner_text('#sbTx') and pg.is_visible('#lmode'),pg.inner_text('#sbTx'))
    pg.fill('#sb_t','humerus'); pg.click('#sb_l [data-sbpick=humerus]'); pg.wait_for_timeout(200); check('a chosen structure is named, only one line',pg.locator('#sbTog').count()==1 and 'Humerus' in pg.inner_text('#sbTx'),pg.inner_text('#sbTx'))
    pg.click('#sbTog'); check('a second tap folds them',not pg.is_visible('#lmode')); check('the card is in the upper half',ev("document.querySelector('#lbox .fc').getBoundingClientRect().top")<300)
    pg.click('.sbt [data-m=practice]'); check('🎮 leads to all ways',ev("curView.k")=='g')
    # structure page
    ev("selectNode('humerus')"); y=ev("(()=>{const s=[...document.querySelectorAll('#detail .sec')].find(x=>x.textContent.startsWith('Function'));return s.getBoundingClientRect().top})()"); check('description is near the top',y<330,y)
    check('summary, map and compare are at their sections',all(pg.is_visible(x) for x in ('details [data-act=sum]','details [data-act=study-branch]','details [data-cmp]')))
    pg.click('[data-act=study-branch]'); check('all substructures join the study list',ev("studySet().size")==ev("branchIds('humerus').length"))
    ev("showToday()"); check('title is not shown twice',not pg.is_visible('#crumbs')); ev("selectNode('humerus')"); check('path to a structure stays',pg.is_visible('#crumbs'))
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390); check('no JS errors',not je,je); b.close()
print('FAILED:',errs or 'none'); raise SystemExit(1 if errs else 0)
