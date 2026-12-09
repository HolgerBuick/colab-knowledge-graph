"""Managing the study list: list page, remove single items, clear, outline filter 'only my list'.
Run: python3 tests/test_study_manage.py"""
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
 "nodes":[{"id":"root","name":"Body","function":"all of it"},{"id":"a","name":"Heart","parent":"root","function":"pumps"},
  {"id":"a1","name":"Atrium","parent":"a","function":"receives blood"},{"id":"a2","name":"Ventricle","parent":"a","function":"ejects blood"},
  {"id":"b","name":"Lungs","parent":"root","function":"gas exchange"},{"id":"c","name":"Liver","parent":"root","function":"makes bile"}],"edges":[]}
f=Path(tempfile.mkdtemp())/'g.json'; f.write_text(json.dumps(G))
ev=lambda pg,js:pg.evaluate(js)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.click('[data-wel]'); pg.set_input_files('#file',str(f)); pg.wait_for_function("document.querySelector('#title').textContent==='Heart test'")
    pg.click('[data-tab=o]')
    pg.click('#bStar'); check('empty list: star button only explains',ev(pg,"treeOnly")==False and 'empty' in pg.inner_text('#toast').lower())
    pg.evaluate("openMenu&&0") if False else None
    pg.evaluate("showStudy()"); check('empty list page explains how to choose','empty' in pg.inner_text('#detail').lower() and pg.locator('[data-act=studyedit]').count()==1)
    pg.click('[data-tab=o]')
    pg.evaluate("document.querySelector('#bOpen').click()"); pg.click('#bSel'); pg.click('.tr[data-go=a]'); check('a tap chooses only the structure itself',sorted(pg.evaluate('[...studySet()]'))==['a']); pg.click('[data-branch=a]'); pg.click('.tr[data-go=c]'); pg.click('[data-act=studymgr]')
    t=pg.inner_text('#detail'); check('list page shows the chosen structures (heart branch + liver)',all(x in t for x in ['Heart','Atrium','Ventricle','Liver']) and 'Lungs' not in t,t[:200])
    check('selection mode left when the list opens',ev(pg,"selMode")==False)
    pg.click('[data-unstudy="a1"]')
    s=sorted(ev(pg,"[...studySet()]")); check('✕ removes only that structure',s==['a','a2','c'],s)
    check('page updated',pg.locator('[data-unstudy]').count()==3 and 'Atrium' not in pg.inner_text('#detail'))
    # outline filter
    pg.click('[data-act=studytree]'); pg.wait_for_selector('#tree .tr')
    names=pg.locator('#tree .tl').all_inner_texts()
    check('outline shows only the list and the path to it',sorted(''.join(ch for ch in n if not ch.isdigit()).replace('★','').strip() for n in names)==['Body','Heart','Liver','Ventricle'],names)
    check('star button is highlighted',pg.evaluate("document.querySelector('#bStar').classList.contains('on')"))
    pg.click('#bStar'); names=pg.locator('#tree .tl').all_inner_texts()
    check('star button switches the filter off again',len(names)>=4 and any('Lungs' in n for n in pg.locator('#tree .tl').all_inner_texts()) or ev(pg,"treeOnly")==False)
    # persistence + scope
    pg.evaluate("kvGet('last')"); 
    check('list is stored with progress',ev(pg,"P().study.ids.length")==3)
    pg.evaluate("showStudy()"); pg.click('[data-act=studylearn]'); pg.wait_for_selector('#lbox')
    check('"Learn this list" uses the list scope',ev(pg,"cardScopeNow()")=='list')
    # clear
    pg.evaluate("showStudy()"); pg.click('[data-act=studyclear]'); pg.wait_for_selector('#dAsk[open]'); pg.click('#askYes'); pg.wait_for_timeout(300)
    check('clear empties the list and resets the scope',ev(pg,"studySet().size")==0 and ev(pg,"cardScopeNow()")=='all' and 'empty' in pg.inner_text('#detail').lower())
    pg.evaluate("studySet().size||0"); 
    pg.evaluate("P().study={ids:['c']};saveProg();selectNode('c');void delNode()"); pg.click('#askYes'); pg.wait_for_timeout(300)
    check('deleting a structure removes it from the study list and the list counts as empty',pg.evaluate("P().study.ids.length")==0 and pg.evaluate("hasList(curTitle)")==False,pg.evaluate("[P().study.ids,hasList(curTitle)]"))
    check('no script errors',not je,je)
    b.close()
print('FAILED:',errs if errs else 'none')
