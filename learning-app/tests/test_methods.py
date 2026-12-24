"""Settings dialog structure and the 'Type the answer' learning method.
Run: python3 tests/test_methods.py"""
import json, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
G={"meta":{"title":"Heart test"},
 "nodes":[{"id":"root","name":"Body","function":"all of the body"},{"id":"a","name":"Pericardium (outer sac)","parent":"root","function":"The pericardium anchors the heart and limits overfilling."},
  {"id":"b","name":"Lungs","parent":"root","function":"gas exchange in the body"},{"id":"c","name":"Liver","parent":"root","function":"makes bile and stores glycogen"}],
 "edges":[{"id":"e1","from":"b","to":"a","name":"Blood vessels","function":"carry blood"}]}
f=Path(tempfile.mkdtemp())/'g.json'; f.write_text(json.dumps(G))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false'); pg.click('[data-wel]'); pg.set_input_files('#file',str(f)); pg.wait_for_function("document.querySelector('#title').textContent==='Heart test'"); pg.wait_for_timeout(800)
    ev=pg.evaluate
    check('typed answers: exact, typo, bracket, wrong',ev("[typedOk('pericardium','Pericardium (outer sac)'),typedOk('pericardum','Pericardium (outer sac)'),typedOk('outer sac','Pericardium (outer sac)'),typedOk('liver','Lungs'),typedOk('','Lungs')]")==[True,True,True,False,False])
    check('name is blanked in the prompt','pericardium' not in ev("maskName(N.a)").lower(),ev("maskName(N.a)"))
    ev("openSrs()"); pg.wait_for_timeout(200)
    check('settings has three labelled groups',pg.locator('.sgrp').count()==3)
    check('advanced timing is collapsed',ev("!document.querySelector('.adv').open"))
    check('text says spacing applies to both','flashcards and questions' in pg.inner_text('#dSrs'))
    check('method list includes type',ev("[...document.querySelectorAll('#s_mode option')].map(o=>o.value)").count('type')==1)
    pg.click('[data-preset=exam]'); check('preset fills the fields',pg.input_value('#s_new')=='40' and pg.input_value('#s_ease')=='200')
    pg.select_option('#s_mode','type'); check('info text changes','type the name' in pg.inner_text('#s_modeinfo').lower() or 'typing' in pg.inner_text('#s_modeinfo').lower())
    pg.click('#bSrs'); pg.wait_for_timeout(500)
    check('settings saved incl. method',ev("srs.newPerDay")==40 and ev("learnMode")=='type')
    ev("FUZZ=false; showLearn()"); pg.wait_for_timeout(500)
    for _ in range(6):
        if ev("ls.step&&ls.step.mode")=='t': break
        ev("ls.queue.push(ls.queue.shift());ls.step=null;drawLearn()")
    check('learn shows the type step',ev("ls.step.mode")=='t' and pg.locator('#ltype').count()==1)
    cur=ev("ls.queue[0].id")
    pg.fill('#ltype',ev("N['"+cur+"'].name")); pg.click('[data-act=ltcheck]')
    check('right typed answer offers Hard/Good/Easy',pg.locator('[data-lrate]').count()==3)
    pg.click('[data-lrate="3"]'); pg.wait_for_timeout(200)
    for _ in range(6):
        if ev("ls.queue.length")==0 or ev("ls.step&&ls.step.mode")=='t': break
        ev("ls.queue.push(ls.queue.shift());ls.step=null;drawLearn()")
    if ev("ls.queue.length")>0:
        pg.fill('#ltype','zzzz'); pg.click('[data-act=ltcheck]')
        check('wrong typed answer shows Next',pg.locator('[data-act=lnext]').count()==1)
        pg.click('[data-act=lnext]')
        check('wrong answer counted in quiz stats',ev("P().quiz.total")>=2)
    check('no JS errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) or 'none')
