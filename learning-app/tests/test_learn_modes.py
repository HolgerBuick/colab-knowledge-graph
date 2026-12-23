"""The question-based learning methods: Name the structure, Describe it, Relations, Pictures only. Run: python3 tests/test_learn_modes.py"""
import json
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
FIXTURE=(ROOT/'tests'/'fixtures'/'brain_example.json').read_text(encoding='utf-8')
fails=[]
def check(n,c,x=''):
    print(('PASS ' if c else 'FAIL ')+n+(' '+str(x) if x!='' else ''))
    if not c: fails.append(n)
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); errs=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',lambda r: r.abort() if r.request.url.startswith('http') else r.continue_())
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    pg.evaluate("extraQ=false;FUZZ=false;load(JSON.parse(%s))"%json.dumps(FIXTURE)); pg.wait_for_timeout(300)
    pg.evaluate("showLearn()"); pg.wait_for_selector('#lbox')
    check('eight ways to learn offered',pg.locator('#lmode option').count()==8)
    def mode(m):
        pg.evaluate("Object.keys(P().cards).forEach(k=>delete P().cards[k]);saveProg()")
        pg.select_option('#lmode',m); pg.wait_for_timeout(200)
    def steps(n=25):
        out=[]
        for _ in range(n):
            if not pg.evaluate("ls.queue.length"): break
            out.append(pg.evaluate("({m:ls.step.mode,q:ls.step.q&&ls.step.q.t,k:ls.queue[0].kind,text:ls.step.q&&ls.step.q.q})"))
            if out[-1]['m']=='q': pg.click('[data-lopt="%d"]'%pg.evaluate("ls.step.ok")); pg.click('[data-lrate="3"]')
            else: pg.click('[data-act=lflip]'); pg.click('[data-lrate="3"]')
        return out
    mode('pic'); st=steps()
    check('pictures: only the 2 structures with a picture, all as image questions',pg.evaluate("ls.total")==2 and st and all(s['m']=='q' and s['q']=='img' for s in st),st[:3])
    mode('name'); st=steps()
    check('name: questions are name questions (image / function / origin)',st and all(s['m']=='q' and s['q'] in('img','name') for s in st),[s['q'] for s in st][:8])
    check('name: no connection cards',all(s['k']=='n' for s in st))
    mode('desc'); st=steps()
    check('desc: works although extra question kinds are off',st and all(s['m']=='q' and s['q']=='desc' for s in st),[s['q'] for s in st][:8])
    check('desc: question asks for the description',all('Which description fits' in s['text'] for s in st if s['m']=='q'))
    mode('rel'); st=steps(40)
    check('rel: only relation questions',st and all(s['m']=='q' and s['q']=='rel' for s in st if s['m']=='q'),[s['q'] for s in st][:10])
    check('rel: connections are included',any(s['k']=='e' for s in st),[s['k'] for s in st][:12])
    # a scope without pictures: friendly message
    pg.evaluate("Object.keys(P().cards).forEach(k=>delete P().cards[k]);saveProg();selId='frontal';cardScope='node';startLearn()")
    pg.select_option('#lmode','pic'); pg.wait_for_timeout(200)
    check('pictures with a picture-less scope: message, no crash','No cards for this way of learning' in pg.inner_text('#lbox'),pg.inner_text('#lbox')[:120])
    pg.select_option('#lmode','mix')
    check('no JS errors',not errs,errs)
    b.close()
print('FAILED:',fails or 'none')
