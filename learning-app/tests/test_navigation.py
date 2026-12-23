"""Choosing dataset and structure from every learning page, deck buttons on Today, and the Back button.
Run: python3 tests/test_navigation.py"""
import json, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def G(title,pre):
    ns=[{"id":"r","name":pre+" root","function":"Top of the tree for everything inside this dataset"}]
    for i in range(1,7): ns.append({"id":"n%d"%i,"name":"%s part %d"%(pre,i),"parent":"r","function":"Does something rather specific number %d inside the %s system"%(i,pre)})
    return {"meta":{"title":title},"nodes":ns,"edges":[]}
d=Path(tempfile.mkdtemp())
(d/'a.json').write_text(json.dumps(G('Alpha set','Alpha'))); (d/'b.json').write_text(json.dumps(G('Beta set','Beta')))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')
    pg.click('[data-wel]'); pg.set_input_files('#file',[str(d/'a.json'),str(d/'b.json')]); pg.wait_for_timeout(1500)
    pg.evaluate("showToday()"); pg.wait_for_selector('[data-deckact]')
    check('each deck on Today leads to all ways to learn',pg.locator('[data-deckact$="|practice"]').count()==2)
    # Practice of the dataset that is NOT open, straight from Today
    other=[t for t in ['Alpha set','Beta set'] if t!=pg.evaluate("curTitle")][0]
    pg.click('[data-deckact="%s|practice"]'%other); pg.wait_for_selector('[data-pg=start-match]')
    check('deck button opens that dataset and its practice page',pg.evaluate("curTitle")==other and 'All ways to learn' in pg.inner_text('#detail'))
    check('dataset chooser on the page',pg.locator('#sb_ds').count()==1 and pg.input_value('#sb_ds')==other)
    # choose a structure on the page
    pg.click('#sb_t'); pg.fill('#sb_t','part 3'); pg.click('#sb_l [data-sbpick=n3]')
    check('structure chosen on the page, no need for the outline',pg.evaluate("selId")=='n3' and pg.input_value('#sb_t').endswith('part 3'))
    check('scope options name it',any('part 3' in x for x in pg.locator('#pscope option').all_inner_texts()))
    pg.click('#sb_x'); check('✕ goes back to the whole dataset',pg.evaluate("selId")is None and pg.input_value('#sb_t')=='')
    # switch dataset on the page
    first=[t for t in ['Alpha set','Beta set'] if t!=other][0]
    pg.select_option('#sb_ds',first); pg.wait_for_timeout(300)
    check('switching dataset keeps the practice page',pg.evaluate("curTitle")==first and pg.locator('[data-pg=start-match]').count()==1)
    # same bar on the other pages
    for fn,name in [("showLearn()",'Learn'),("showCards()",'Flashcards'),("showQuiz()",'Quiz')]:
        pg.evaluate(fn); pg.wait_for_timeout(200)
        check(name+' has the dataset and structure chooser',pg.locator('#sb_ds').count()==1 and pg.locator('#sb_t').count()==1)
    pg.evaluate("showLearn()"); pg.click('#sb_t'); pg.fill('#sb_t','part 2'); pg.click('#sb_l [data-sbpick=n2]')
    check('Learn: choosing a structure restricts the session to it',pg.evaluate("cardScopeNow()")=='branch' and pg.evaluate("ls&&ls.all")==1,pg.evaluate("ls&&ls.all"))
    # header title opens the library
    pg.evaluate("goTab('o')"); pg.click('#title'); check('title opens the library',pg.locator('dialog#dLib[open], dialog[open]').count()>=1); pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    # Back button: Today -> Learn of a deck -> Back returns to Today, not to the outline
    pg.evaluate("showToday()"); pg.wait_for_timeout(200)
    pg.click('[data-learn="%s"]'%other); pg.wait_for_timeout(400)
    check('Learn from a deck shows the Learn page',pg.evaluate("curView.k")=='l' and pg.evaluate("curTitle")==other)
    pg.go_back(); pg.wait_for_timeout(500)
    check('Back returns to Today',pg.evaluate("curView.k")=='t',pg.evaluate("curView.k"))
    pg.click('[data-deckact="%s|practice"]'%first); pg.click('#detail [data-m=quiz]'); pg.wait_for_timeout(300)
    pg.go_back(); pg.wait_for_timeout(500); check('Back from a quiz leads to the list of ways',pg.evaluate("curView.k")=='g'); pg.go_back(); pg.wait_for_timeout(500)
    check('Back from a quiz opened on Today returns to Today',pg.evaluate("curView.k")=='t')
    # Back across a dataset switch restores the earlier dataset
    pg.evaluate("showPractice()"); pg.wait_for_timeout(200)
    t1=pg.evaluate("curTitle"); t2=[t for t in ['Alpha set','Beta set'] if t!=t1][0]
    pg.select_option('#sb_ds',t2); pg.wait_for_timeout(400)
    pg.go_back(); pg.wait_for_timeout(500)
    check('Back after switching dataset returns to the previous dataset',pg.evaluate("curTitle")==t1 and pg.evaluate("curView.k")=='g',(pg.evaluate("curTitle"),t1))
    check('no script errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
