"""Browser tests for the learning app (Playwright, Chromium). Run: python3 tests/test_app.py"""
import json
from playwright.sync_api import sync_playwright
from pathlib import Path
URL=(Path(__file__).resolve().parent.parent/'index.html').as_uri()
errs=[]
FIXTURE=(Path(__file__).resolve().parent/'fixtures'/'brain_example.json').read_text(encoding='utf-8')
def fixture(pg):
    """The small 11-card test graph (the app itself starts with the built-in nervous system)."""
    pg.evaluate("load(JSON.parse(%s))"%json.dumps(FIXTURE))
def kv(pg,key):
    return pg.evaluate('kvGet(%s)'%json.dumps(key))   # also acts as a flush barrier for pending saves
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True)
    pg=ctx.new_page()
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    logs=[]
    pg.on('pageerror',lambda e:logs.append('pageerror: '+str(e)))
    pg.on('console',lambda m:logs.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')
    check('app starts empty with an import button',pg.inner_text('#title')=='Study app' and pg.is_visible('[data-wel]'),pg.inner_text('#title'))
    check('no sample-loading button in the menu',pg.evaluate("!document.querySelector('[data-m=reset]')"))
    fixture(pg)
    check('test graph loaded',pg.inner_text('#title')=='Brain – Example',pg.inner_text('#title'))
    pg.evaluate('showCards()')
    check('cards view shows header',pg.inner_text('#detail h2')=='Flashcards' and pg.inner_text('#crumbs')=='‹ Learn')
    txt=pg.inner_text('#fbox')
    check('11 cards counted',('11 cards' in txt),txt[:60])
    check('answer hidden first','function' not in pg.inner_text('.fc').lower())
    pg.screenshot(path='/tmp/card_front.png')
    pg.click('[data-act=cflip]')
    check('answer shown after flip','function' in pg.inner_text('.fc').lower())
    pg.screenshot(path='/tmp/card_back.png')
    # first card wrong -> requeued
    left0=int(pg.inner_text('#fbox p.hint').split()[0])
    pg.click('[data-crate="1"]')
    left1=int(pg.inner_text('#fbox p.hint').split()[0])
    check('wrong card requeued (queue length unchanged)',left0==left1,(left0,left1))
    n=0
    while pg.query_selector('[data-act=cflip]') and n<60:
        pg.click('[data-act=cflip]');pg.click('[data-crate="3"]');n+=1
    check('session completes',pg.query_selector('[data-act=crestart]') is not None,n)
    saved=kv(pg,'prog')
    cards=saved['Brain – Example']['cards']
    check('11 cards saved',len(cards)==11,len(cards))
    boxes=sorted({c['b'] for c in cards.values()})
    check('cards are in learning or already graduated',all(c['st'] in ('learn','review') for c in cards.values()),boxes)
    # reload: nothing due
    kv(pg,'last'); pg.reload(); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')
    check('after reload the app starts on Today',pg.inner_text('#crumbs')=='Today')
    pg.evaluate('showCards()')
    check('after reload nothing due','Nothing due' in pg.inner_text('#fbox'),pg.inner_text('#fbox')[:80])
    # quiz answer persisted
    pg.click('[data-tab=o]'); pg.click('#tree .tr >> nth=0')
    pg.click('.qo >> nth=0')
    q=kv(pg,'prog')['Brain – Example']['quiz']
    check('quiz answer persisted',q['total']==1,q)
    # progress view
    pg.click('[data-tab=l]'); pg.click('#detail [data-m=prog]')
    pt=pg.inner_text('#detail')
    check('progress view shows boxes and quiz','learning' in pt.lower() and 'mature' in pt.lower() and 'answers correct' in pt,pt.replace('\n',' | ')[:160])
    pg.screenshot(path='/tmp/progress.png')
    # scope select with selected node: branch
    pg.click('[data-tab=o]'); pg.click('#tree .tr >> nth=0'); pg.evaluate('showCards()')
    opts=pg.eval_on_selector_all('#cscope option','o=>o.map(x=>x.value)')
    check('scope options include branch/node',opts==['all','branch','node'],opts)
    pg.select_option('#cscope','branch')
    check('branch has fewer cards than 11',int(pg.inner_text('#fbox .qh .hint').split()[0])<11,pg.inner_text('#fbox .qh .hint'))
    # reset progress
    pg.click('[data-tab=l]'); pg.click('#detail [data-m=prog]'); pg.click('[data-act=preset]')
    check('reset asks in-page',pg.is_visible('#dAsk'))
    pg.click('#askYes')
    check('reset clears',not (kv(pg,'prog').get('Brain – Example') or {}).get('cards') and not (kv(pg,'prog').get('Brain – Example') or {}).get('quiz'))
    # delete a node through the in-page dialog (cancel first, then confirm)
    pg.click('[data-tab=o]'); pg.click('#tree [data-go=lgn]')
    pg.click('.dsec.ed>summary'); pg.click('[data-act=edit-n]'); pg.click('[data-act=del-n]')
    check('delete asks first',pg.is_visible('#dAsk'))
    pg.click('#askNo')
    check('cancel keeps node',pg.evaluate("data.nodes.some(n=>n.id==='lgn')"))
    pg.click('[data-act=del-n]'); pg.click('#askYes')
    check('confirm deletes node and its edge',pg.evaluate("!data.nodes.some(n=>n.id==='lgn') && !data.edges.some(e=>e.id==='e1')"))
    # importing a dataset with an existing title asks what to do (details: test_library.py)
    ds=pg.evaluate("JSON.stringify(data)"); nn=pg.evaluate("data.nodes.length")
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.fill('#paste',ds); pg.click('#bLoad')
    check('same title asks',pg.is_visible('#dDup'))
    pg.click('[data-dup=skip]')
    check('skipping leaves the dialog and the graph as they were',pg.is_visible('#dData') and pg.evaluate("data.nodes.length")==nn)
    pg.click('#bLoad'); pg.click('[data-dup=replace]'); pg.wait_for_selector('#dData',state='hidden')
    check('replacing imports and closes the dialog',not pg.is_visible('#dData'))
    # copy JSON
    ctx.grant_permissions(['clipboard-read','clipboard-write'])
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=copy]')
    clip=pg.evaluate("navigator.clipboard.readText()")
    check('copy JSON puts the graph on the clipboard','"nodes"' in clip,clip[:40])
    # desktop layout
    pg2=b.new_context(viewport={'width':1200,'height':800}).new_page()
    pg2.on('pageerror',lambda e:logs.append('pageerror2: '+str(e)))
    pg2.goto(URL); pg2.wait_for_selector('html[data-ready]'); check('desktop: empty start shows the welcome text, no tools',pg2.is_visible('[data-wel]') and not pg2.is_visible('#bCards'))
    # the picture site is not reachable here; the browser words that in different ways
    blocked=lambda l:l.startswith('console.error') and ('ERR_TUNNEL_CONNECTION_FAILED' in l or 'net::ERR_FAILED' in l or ('commons.wikimedia.org' in l and 'CORS policy' in l))
    logs=[l for l in logs if not blocked(l)]
    check('no JS errors',not logs,logs)
    b.close()
print('FAILED:',errs if errs else 'none')
