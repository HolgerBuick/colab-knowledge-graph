"""Practice games (match pairs, order the path) and the name-to-description question.
Run: python3 tests/test_practice.py"""
import json, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
G={"meta":{"title":"Path test"},
 "nodes":[{"id":"r","name":"Root","function":"Top of the tree for everything else in here"},
  {"id":"a","name":"Retina","parent":"r","function":"Light-sensitive layer at the back of the eye converting photons into signals"},
  {"id":"b","name":"Optic nerve","parent":"r","function":"Carries visual signals from the retina towards the brain"},
  {"id":"c","name":"Thalamus relay","parent":"r","function":"Relays sensory information on its way to the cerebral cortex"},
  {"id":"d","name":"Visual cortex","parent":"r","function":"Cortical region in the occipital lobe that processes visual signals"},
  {"id":"e","name":"Motor cortex","parent":"r","function":"Cortical strip in the frontal lobe that plans voluntary movement"}],
 "edges":[{"id":"e1","from":"a","to":"b","name":"retinal fibres","function":"x"},{"id":"e2","from":"b","to":"c","name":"optic tract","function":"x"},{"id":"e3","from":"c","to":"d","name":"optic radiation","function":"x"}]}
f=Path(tempfile.mkdtemp())/'g.json'; f.write_text(json.dumps(G))
ev=lambda pg,js:pg.evaluate(js)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=true'); pg.click('[data-wel]'); pg.set_input_files('#file',str(f)); pg.wait_for_function("document.querySelector('#title').textContent==='Path test'")
    # reverse question
    rv=pg.evaluate("(()=>{const o=[];for(let i=0;i<30;i++)questions('a').forEach(q=>{if(q.kind==='rev')o.push(q)});return o})()")
    check('name-to-description question exists with 3 distinct wrong answers',rv and all(len(q['w'])==3 and q['correct'] not in q['w'] and 'Retina' in q['q'] for q in rv),rv[:1])
    # menu
    pg.click('[data-tab=l]'); pg.wait_for_selector('[data-pg=start-match]')
    check('the page shows every way to learn and the test',pg.locator('#detail .ways button').count()==13 and pg.locator('[data-pg=start-test]').count()==3)
    pg.click('[data-pg=start-match]'); pg.wait_for_selector('[data-pg=m]')
    check('match: 5 pairs shown as names and descriptions',pg.locator('[data-pg=m][data-side=l]').count()==5 and pg.locator('[data-pg=m][data-side=r]').count()==5)
    check('descriptions do not contain the name of the structure',all('Retina' not in t for t in pg.locator('[data-side=r]').all_inner_texts()))
    # wrong pair first
    ids=pg.evaluate("pg_.ids")
    wrong=ids[0]; other=ids[1]
    pg.click('[data-side=l][data-id=%s]'%wrong); pg.click('[data-side=r][data-id=%s]'%other)
    check('wrong pair counts a mistake',pg.evaluate("pg_.miss")==1)
    pg.wait_for_timeout(700)
    for i in ids:
        pg.click('[data-side=l][data-id=%s]'%i); pg.click('[data-side=r][data-id=%s]'%i)
    check('all matched ends the round',pg.evaluate("pg_.done.size")==5 and 'All matched' in pg.inner_text('#detail'))
    # path
    pg.click('[data-pg=menu]'); pg.click('[data-pg=start-path]'); pg.wait_for_selector('[data-pg=p]')
    ch=pg.evaluate("pg_.ch"); check('path is a real chain of at least 3 connected structures',len(ch)>=3 and ch[0]=='a',ch)
    check('shown in shuffled order',pg.evaluate("pg_.order.join()!==pg_.ch.join()"))
    wrongid=[i for i in pg.evaluate("pg_.order") if i!=ch[0]][0]
    pg.click('[data-pg=p][data-id=%s]'%wrongid); check('wrong tap counts a mistake',pg.evaluate("pg_.miss")==1)
    pg.wait_for_timeout(700)
    for i in ch: pg.click('[data-pg=p][data-id=%s]'%i)
    t=pg.inner_text('#detail')
    check('finished: edge names shown between the steps','Correct order' in t and 'retinal fibres' in t and 'optic tract' in t,t[:300])
    pg.click('[data-pg=menu]'); check('back to the game menu',pg.locator('[data-pg=start-path]').count()==1)
    # scope without chains
    pg.evaluate("cardScope='node';selectNode('e');showPractice('path')")
    check('no chain in scope: friendly message, no crash',pg.locator('[data-pg=start-path]').count()==1 or 'path' in pg.inner_text('#detail').lower())
    # choose the item inside the practice page, no need to go back to the outline
    pg.evaluate("selId=null;cardScope='all';showPractice()")
    check('picker is on the practice page',pg.locator('#sb_t').count()==1 and pg.input_value('#sb_t')=='')
    pg.click('#sb_t'); pg.fill('#sb_t','visual'); pg.click('#sb_l [data-sbpick=d]')
    check('picking sets the item and switches the scope to item + substructures',pg.evaluate("selId")=='d' and pg.evaluate("cardScope")=='branch' and pg.input_value('#sb_t')=='Visual cortex')
    labs=pg.locator('#pscope option').all_inner_texts()
    check('scope options name the item',any('Visual cortex' in x for x in labs),labs)
    pg.click('#sb_t'); pg.fill('#sb_t','retina'); pg.click('#sb_l [data-sbpick=a]')
    check('the item can be changed again',pg.evaluate("selId")=='a' and pg.input_value('#sb_t')=='Retina')
    pg.evaluate("showPractice('path')"); check('item is kept when a game starts',pg.input_value('#sb_t')=='Retina')
    pg.evaluate('showPractice("test",10)'); pg.locator('[data-pg=tq]').first.click(); pg.click('[data-tab=l]'); check('a running test is not dropped without asking',pg.is_visible('#askYes')); pg.click('#askYes'); pg.wait_for_timeout(500); check('then Learn opens',pg.locator('[data-pg=start-match]').count()==1)
    check('no script errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
