"""Icon markup must never show up as written text (select options, plain-text messages, links).
Run: python3 tests/test_plaintext.py"""
import json,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
G={"meta":{"title":"Big test"},"nodes":[{"id":"r","name":"Root","function":"Top of the tree"}]+
   [{"id":"n%d"%i,"name":"Part %d"%i,"parent":"r","function":"Does thing number %d in the body"%i} for i in range(70)],
   "edges":[{"id":"e%d"%i,"from":"n%d"%i,"to":"n%d"%(i+1),"name":"link %d"%i,"function":"x"} for i in range(30)]}
f=Path(tempfile.mkdtemp())/'g.json'; f.write_text(json.dumps(G))
# every text that reaches the page is looked at, also the one that is replaced again
WATCH="""window.bad=[];new MutationObserver(()=>{const w=document.createTreeWalker(document.documentElement,NodeFilter.SHOW_TEXT);let t;
while(t=w.nextNode())if(t.data.includes('<hb-z')&&!t.parentElement.closest('script,style'))bad.push(t.data.slice(0,80))}).observe(document,{subtree:true,childList:true,characterData:true})"""
with sync_playwright() as p:
    b=p.chromium.launch()
    for page in ('index.html','de.html'):
        g=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]
        g.on('pageerror',lambda e:je.append(str(e))); g.add_init_script(WATCH); g.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")
        g.goto((ROOT/page).as_uri()); g.wait_for_selector('html[data-ready]'); g.click('[data-wel]'); g.set_input_files('#file',str(f))
        g.wait_for_function("document.querySelector('#title').textContent.includes('Big test')")
        g.click('[data-tab=l]'); g.wait_for_selector('#pscope')
        opt=g.locator('#pscope option[value=core]').inner_text()
        check(page+': the essentials option is plain text','<' not in opt and '(' in opt,opt)
        for m in ('cards','quiz','hear','study','data'):
            g.evaluate("m=>document.querySelector('[data-m=\"'+m+'\"]')?.click()",m); g.wait_for_timeout(150)
        g.evaluate("warn('x');saveFail(new Error('x'));$('#detail').innerHTML=link('n1','Part 1','buch')")
        g.wait_for_timeout(200)
        check(page+': the link keeps its sign',g.locator('#detail .lk svg.hb-z').count()==1)
        check(page+': no written-out markup anywhere',not g.evaluate('bad'),g.evaluate('bad.slice(0,3)'))
        check(page+': no errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
