"""Tests: easier navigation along connections, study list (choose what to learn), links between outline and learning.
Run: python3 tests/test_study.py"""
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
def ev(pg,js): return pg.evaluate(js)
G={"meta":{"title":"Heart test"},
 "nodes":[{"id":"root","name":"Body","function":"all of it"},
  {"id":"a","name":"Heart","parent":"root","function":"pumps"},
  {"id":"a1","name":"Atrium","parent":"a","function":"receives blood"},
  {"id":"a2","name":"Ventricle","parent":"a","function":"ejects blood"},
  {"id":"b","name":"Lungs","parent":"root","function":"gas exchange"},
  {"id":"c","name":"Liver","parent":"root","function":"makes bile"}],
 "edges":[{"id":"e1","from":"a1","to":"a2","name":"fills","function":"atrium to ventricle"},
  {"id":"e2","from":"a2","to":"b","name":"ejects to","function":"ventricle to lungs"},
  {"id":"e3","from":"b","to":"a1","name":"returns to","function":"lungs to atrium"}]}
tmp=Path(tempfile.mkdtemp(prefix='wgstudy_')); f=tmp/'g.json'; f.write_text(json.dumps(G),encoding='utf-8')
def keys(pg,scope): return sorted(pg.evaluate("cardList(%s).map(c=>c.key)"%json.dumps(scope)))

with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True); pg=ctx.new_page(); je=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); ready(pg); pg.click('[data-wel]'); pg.set_input_files('#file',str(f)); pg.wait_for_function("document.querySelector('#title').textContent==='Heart test'")

    pg.wait_for_timeout(800)
    # ---- connections: one tap to the structure at the other end
    pg.evaluate("selectNode('a1')")
    pg.click('#nlist>summary'); txt=pg.inner_text('#detail')
    check('node page groups connections: Leads to / Comes from','leads to' in txt.lower() and 'comes from' in txt.lower(),txt[-260:])
    check('a connection row names the target and the connection',pg.locator('#nlist .cgo[data-go="a2"]').inner_text().replace('\n',' ')=='Ventricle fills',pg.locator('.cgo[data-go="a2"]').inner_text())
    pg.click('.cgo[data-go="a2"]')
    check('one tap goes straight to the structure at the other end',ev(pg,"selId")=='a2' and 'Ventricle' in pg.inner_text('#detail h2'))
    pg.evaluate("selectNode('a1')"); pg.click('.cinfo[data-edge="e1"]')
    check('the ⓘ button opens the connection itself',ev(pg,"selE")=='e1' and pg.inner_text('#detail h2')=='fills')
    check('connection page: big buttons for both ends',pg.locator('.cgo[data-go="a1"]').count()==1 and pg.locator('.cgo[data-go="a2"]').count()==1)
    check('connection page: "Follow the path" offers the next step',pg.locator('.cgo[data-edge="e2"]').count()==1 and 'ejects to' in pg.inner_text('#detail'),pg.inner_text('#detail')[-200:])
    check('connection page: and the step before',pg.locator('.cgo[data-edge="e3"]').count()==1)
    pg.click('.cgo[data-edge="e2"]'); check('tapping a next step walks along the path',ev(pg,"selE")=='e2' and pg.inner_text('#detail h2')=='ejects to')
    pg.click('.cgo[data-go="b"]'); check('and a structure button leaves the path',ev(pg,"selId")=='b')

    # ---- choose what to learn
    pg.click('[data-tab=o]'); pg.click('#bSel')
    check('choose mode: bar with hint, boxes in the outline',pg.is_visible('#selbar') and pg.locator('.ck').count()>=4 and 'Tap a structure' in pg.inner_text('#selTx'))
    pg.click('#tree .tr[data-go="a"]')
    s=sorted(pg.evaluate("[...studySet()]"))
    check('tapping a structure chooses only that structure',s==['a'],s)
    check('a structure with parts offers a plus button with the number inside','＋2' in pg.locator('#tree .tr[data-go="a"] .inc').inner_text(),pg.locator('#tree .tr[data-go="a"] .inc').inner_text())
    pg.click('#tree [data-branch="a"]')
    s=sorted(pg.evaluate("[...studySet()]"))
    check('the plus button chooses it with everything below it',s==['a','a1','a2'],s)
    check('bar shows the number of structures and cards','3 structures' in pg.inner_text('#selTx') and '4 cards' in pg.inner_text('#selTx'),pg.inner_text('#selTx'))
    check('choosing does not open the structure',ev(pg,"selId")=='b')
    pg.click('#tree .tr[data-go="a1"]')
    check('tapping a chosen structure removes only it; the parent stays chosen and offers ＋ again',sorted(pg.evaluate("[...studySet()]"))==['a','a2'] and pg.locator('#tree .tr[data-go="a"] .ck hb-z[n=pruefen]').count()==1 and '＋' in pg.locator('#tree .tr[data-go="a"] .inc').inner_text())
    check('the list is saved with the progress at once',sorted(ev(pg,"prog['Heart test'].study.ids"))==['a','a2'])
    pg.click('[data-act=seldone]')
    check('Done leaves the mode and makes the list the scope',not pg.is_visible('#selbar') and ev(pg,"cardScopeNow()")=='list')
    check('stars mark chosen structures in the outline',pg.locator('#tree .tr[data-go="a"] .star').count()==1 and pg.locator('#tree .tr[data-go="a1"] .star').count()==0)
    check('cards of the list: its structures only; a pathway needs both ends chosen',keys(pg,'list')==['n:a','n:a2'],keys(pg,'list'))
    pg.click('[data-tab=t]')
    check('Today shows the study list and its smaller card count','study list' in pg.locator('.deck').first.inner_text() and ev(pg,"deckInfo('Heart test').total")==2 and ev(pg,"deckInfo('Heart test').listed"))
    pg.click('[data-learn]'); pg.wait_for_selector('#lbox .fc')
    q=sorted(pg.evaluate("ls.queue.map(c=>c.key)"))
    check('Learn uses the list',q==['n:a','n:a2'],q)
    opts=pg.locator('#lscope option').all_inner_texts()
    check('scope list offers "My study list"',any('My study list (2)' in o for o in opts),opts)
    pg.select_option('#lscope','all'); pg.wait_for_selector('#lbox .fc')
    check('switching the scope to the whole graph widens the session',pg.evaluate("ls.queue.length")==9 or pg.evaluate("ls.queue.length")>=8,ev(pg,"ls.queue.length"))
    pg.select_option('#lscope','list'); pg.wait_for_selector('#lbox .fc')
    # quiz scope
    pg.evaluate('MENU.quiz()'); pg.wait_for_selector('#qscope')
    check('quiz also offers the study list',any('study list' in o for o in pg.locator('#qscope option').all_inner_texts()))

    # ---- node page buttons
    pg.evaluate("selectNode('a1')")
    check('node page: add button for a structure outside the list','Study list' in pg.inner_text('[data-act=study-toggle]') and pg.locator('[data-act=study-toggle] hb-z[n=stern]').count()==1)
    pg.click('[data-act=study-toggle]')
    check('node page: adding works and the button flips',ev(pg,"studySet().has('a1')") and 'In study list' in pg.inner_text('[data-act=study-toggle]') and pg.locator('[data-act=study-toggle] hb-z[n=stern-voll]').count()==1)
    pg.click('[data-act=study-toggle]'); check('node page: removing works',not ev(pg,"studySet().has('a1')"))
    pg.evaluate("selectNode('c')"); pg.click('[data-act=learn-here]'); pg.wait_for_selector('#lbox .fc')
    check('"Learn this" opens a session for this structure and what is below it',ev(pg,"cardScopeNow()")=='branch' and sorted(pg.evaluate("ls.queue.map(c=>c.key)"))==['n:c'],pg.evaluate("ls.queue.map(c=>c.key)"))

    # ---- learning back to the outline
    pg.evaluate("cardScope='all'")
    pg.click('[data-tab=t]'); pg.click('[data-learn]'); pg.wait_for_selector('#lbox .fc')
    first=pg.evaluate("ls.queue[0]")
    pg.click('[data-act=lflip]'); check('flashcard offers "Show in outline"',pg.locator('[data-act=lshow]').count()==1)
    pg.click('[data-act=lshow]')
    check('"Show in outline" opens that structure or connection',(ev(pg,"selId")==first['id'] if first['kind']=='n' else ev(pg,"selE")==first['id']))
    # miss one card, finish the session, see the look-up list
    pg.click('[data-tab=l]'); pg.click('[data-pg=learn]'); pg.wait_for_selector('#lbox .fc')
    first=pg.evaluate("ls.queue[0].key"); guard=0; missed_done=False
    while pg.locator('#lbox [data-act=today]').count()==0 and guard<60:
        guard+=1
        if pg.locator('[data-lopt]').count():
            pg.click('[data-lopt="%d"]'%ev(pg,"ls.step.ok")); pg.click('[data-lrate="3"]')
        elif pg.locator('[data-act=lflip]').count():
            pg.click('[data-act=lflip]')
            if not missed_done: pg.click('[data-lrate="1"]'); missed_done=True
            else: pg.click('[data-lrate="3"]')
    check('the missed card comes back and the summary lists what to look up','look these up' in pg.inner_text('#lbox').lower() and pg.locator('#lbox .lk').count()>=1,pg.inner_text('#lbox')[-300:])
    pg.locator('#lbox .lk').first.click()
    check('a look-up link opens the structure',ev(pg,"selId") is not None or ev(pg,"selE") is not None)

    # ---- the list travels with exported progress
    txt=ev(pg,"JSON.stringify({type:'wg-progress',version:1,progress:prog,history:hist,cases:caseProg,roots:rootProg,settings:{srs,learnMode,extraQ}})")
    check('exported progress contains the study list','"study"' in txt and '"ids"' in txt)
    check('clearing the list falls back to everything',(pg.click('[data-tab=o]') or True) and (pg.click('#bSel') or True) and (pg.click('[data-act=selnone]') or True) and ev(pg,"cardScopeNow()")=='all' and not ev(pg,"hasList('Heart test')"))
    pg.click('[data-act=seldone]')
    pg.evaluate("mergeProgress(%s)"%txt.replace('\n',''))
    check('importing progress brings the list back when this device has none',sorted(ev(pg,"prog['Heart test'].study.ids"))==['a','a2'])
    check('no JS errors',not je,je)
    ctx.close(); b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
raise SystemExit(1 if errs else 0)
