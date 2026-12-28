"""What a wrong answer really is, the way between two structures, summary page of a topic.
Run: python3 tests/test_route_summary.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
D=json.loads((ROOT.parent/'buecher'/'urinary-system.json').read_text(encoding='utf-8'))
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e)))
    ev=pg.evaluate
    pg.goto((ROOT/'index.html').as_uri()); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false"); ev("d=>addDataset(d)",D); ev("load(clone(lib['Human Urinary System'].data),true)")
    # ---- wrong answers are explained
    bad=ev("(()=>{let n=0,m=0;extraQ=true;for(const x of data.nodes)for(const q of questions(x.id)){if(q.kind==='tf'||q.kind==='gap'){if(whyNot(q,q.w[0]))m++;continue}for(const w of q.w){n++;if(!whyNot(q,w))m++}if(whyNot(q,q.correct))m++}extraQ=false;return[n,m]})()")
    check('every wrong option can be explained, the right one is not',bad[0]>2000 and bad[1]==0,bad)
    ev("showQuiz()"); w=ev("curQ.opts.findIndex((o,i)=>i!==curQ.ok)"); name=ev("curQ.opts[%d]"%w); pg.click(f'[data-opt="{w}"]'); check('quiz says what was picked',pg.locator('.why').count()==1 and name[:40] in pg.inner_text('.why'),pg.inner_text('.why')[:90])
    ev("nextQ()"); pg.click('[data-opt="%d"]'%ev("curQ.ok")); check('nothing extra after a right answer',pg.locator('.why').count()==0)
    ev("learnMode='quiz';showLearn(false,'',true)"); w=ev("ls.step.opts.findIndex((o,i)=>i!==ls.step.ok)"); pg.click(f'[data-lopt="{w}"]'); check('Learn says what was picked',pg.locator('#lbox .why').count()==1); ev("learnMode='mix'")
    # ---- way between two structures
    ev("showMap('renin')"); pg.click('[data-act=route]'); pg.fill('#r_b_t','Aldosterone'); pg.locator('#r_b_w button[data-v="aldosterone"]').click()
    r=pg.inner_text('#route'); check('way from renin to aldosterone','Angiotensinogen' in r and 'Angiotensin II' in r and r.index('Angiotensin I')<r.index('Aldosterone') and 'steps' in r,r[:160])
    ok=ev("(()=>{const s=routeOf('renin','aldosterone');let c='renin';return s.every(x=>{const k=x.e.from===c&&x.e.to===x.to;c=x.to;return k})&&c==='aldosterone'})()"); check('every step follows an arrow',ok)
    pg.click('[data-act=rswap]'); check('swapping changes the direction',pg.input_value('#r_a')=='aldosterone' and pg.input_value('#r_b')=='renin')
    pg.go_back(); pg.wait_for_timeout(300); check('back returns to the previous way',pg.input_value('#r_a')=='renin' and 'Angiotensin II' in pg.inner_text('#route'))
    ow=ev("(()=>{for(const a of data.nodes)for(const c of data.nodes){if(a!==c&&!routeOf(a.id,c.id)&&!routeOf(c.id,a.id)&&routeOf(a.id,c.id,true))return[a.id,c.id]}})()")
    ev("([a,c])=>showRoute(a,c)",ow); check('a link against the arrows is marked','↑' in pg.inner_text('#route'),ow)
    ev("(()=>{const e=data.edges.find(e=>!routeOf(e.to,e.from));showRoute(e.to,e.from)})()"); check('only the way back exists: it is offered','other way round' in pg.inner_text('#route')); pg.click('#route [data-act=rswap]'); check('and shown','1 step' in pg.inner_text('#route'))
    ev("showRoute('bladder_trigone','renin')"); check('missing link is said openly','not connected' in pg.inner_text('#route') or pg.locator('.rst').count()>0)
    check('ways fit the page',ev("$('#pDetail').scrollWidth<=390"))
    # ---- summary
    top=ev("kids[data.nodes.find(n=>!n.parent).id][0]"); ev("i=>selectNode(i)",top); pg.click('[data-act=sum]'); n=ev("i=>branchIds(i).length",top)
    check('summary holds the whole topic',pg.locator('.su').count()==n and n>5,n)
    pg.click('[data-act=sumhide]'); c=lambda:ev("getComputedStyle(document.querySelector('.su .st')).color"); check('descriptions can be covered',c()=='rgba(0, 0, 0, 0)',c())
    pg.locator('.su .st').first.click(); check('a tap uncovers one',c()!='rgba(0, 0, 0, 0)' and pg.locator('.st.open').count()==1)
    pg.click('[data-act=sumhide]'); check('and all can be shown again',pg.locator('#sum.cov').count()==0)
    pg.emulate_media(media='print'); vis=ev("['.tabs','.top','#pOutline','#crumbs','.noprint'].every(s=>getComputedStyle(document.querySelector(s)).display==='none')&&document.documentElement.scrollHeight>800"); pdf=pg.pdf(); check('print shows only the text, over several pages',vis and pdf.count(b'/Type /Page')>2,pdf.count(b'/Type /Page')); pg.emulate_media(media='screen')
    pg.locator('.su [data-go]').nth(2).click(); pg.go_back(); pg.wait_for_timeout(300); check('back returns to the summary',ev("curView.k")=='u' and pg.locator('.su').count()==n)
    ev("showSummary(data.nodes.find(n=>!n.parent).id)"); check('works for a whole dataset',pg.locator('.su').count()==len(D['nodes'])); check('no page overflow',ev("$('#pDetail').scrollWidth<=390"))
    check('no JS errors',not je,je); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
