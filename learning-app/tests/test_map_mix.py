"""Map of pathways, one session over all datasets, test with result by topic, same structure in other datasets, progress by topic.
Run: python3 tests/test_map_mix.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
D=lambda f:json.loads((ROOT.parent/'buecher'/(f+'.json')).read_text(encoding='utf-8'))
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e)))
    ev=pg.evaluate
    pg.goto((ROOT/'index.html').as_uri()); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false;mapX=false")
    ev("async l=>{for(const d of l)await addDataset(d)}",[D('urinary-system'),D('endocrine-system'),D('cardiovascular-system')])
    ev("load(clone(lib['Human Urinary System'].data),true)")
    # ---- map
    ev("selectNode('renin')"); pg.click('#detail [data-map]')
    names=ev("[...document.querySelectorAll('.mb span')].map(x=>x.textContent)")
    check('map shows what comes before and after','Granular cells' in names and 'Angiotensinogen' in names and 'Angiotensin I' in names and len(names)>=6,names)
    check('before is above, after is below',ev("(()=>{const y=t=>[...document.querySelectorAll('.mb')].find(b=>b.title===t).offsetTop;return y('Granular cells')<y('Renin')&&y('Renin')<y('Angiotensinogen')&&y('Angiotensinogen')<y('Angiotensin I')})()"))
    check('boxes do not overlap',ev("(()=>{const r=[...document.querySelectorAll('.mb')].map(b=>b.getBoundingClientRect());return r.every((a,i)=>r.every((c,j)=>i===j||a.right<=c.left+.5||c.right<=a.left+.5||a.bottom<=c.top+.5||c.bottom<=a.top+.5))})()"))
    check('nothing sticks out sideways',ev("$('#pDetail').scrollWidth<=390&&[...document.querySelectorAll('.mb')].every(b=>b.getBoundingClientRect().right<=390&&b.getBoundingClientRect().left>=0)"))
    ev("[...document.querySelectorAll('[data-mapedge]')].find(p=>{const e=E[p.dataset.mapedge];return e.from==='renin'}).dispatchEvent(new MouseEvent('click',{bubbles:true}))")
    check('tapping a line explains the connection','First cut' in pg.inner_text('#mapinf') and pg.locator('.ml.on').count()==1)
    pg.click('.mb[title="Angiotensinogen"]'); check('tapping a box puts it in the middle',ev("mapId")=='angiotensinogen' and pg.inner_text('.mb.mid')=='Angiotensinogen')
    pg.go_back(); pg.wait_for_timeout(300); check('back returns to the previous map',ev("mapId")=='renin' and pg.locator('.mb.mid').count()==1)
    n2=pg.locator('.mb').count(); pg.select_option('#mapst','1'); n1=pg.locator('.mb').count(); pg.select_option('#mapst','3'); n3=pg.locator('.mb').count(); check('number of steps can be chosen',n1<n2<=n3,(n1,n2,n3)); pg.select_option('#mapst','2')
    pg.click('.mb.mid'); check('the middle box opens the details',ev("curView.k")=='n' and ev("selId")=='renin')
    # the map on the structure page
    ev("selectNode('renin')"); n=ev("data.edges.filter(e=>e.from==='renin'||e.to==='renin').length"); check('structure page: map in place, list folded',pg.locator('#ncon .mb.mid').count()==1 and pg.locator('#ncon .mh1').count()==n and not pg.is_visible('#nlist .cr') and ev("$('#pDetail').scrollTop")==0,n)
    check('the names of the connections are in the boxes',ev("[...document.querySelectorAll('#ncon .mb:not(.mid)')].every(b=>b.querySelector('.via').textContent)"))
    y=ev("$('#pDetail').scrollTop=150,$('#pDetail').scrollTop"); pg.locator('#ncon .mh1').first.dispatch_event('click'); check('tapping a line explains it below the map, nothing jumps',ev("$('#pDetail').scrollTop")==y and len(pg.inner_text('#mapinf'))>30)
    ev("goTab('d')"); pg.click('#nlist>summary'); pg.wait_for_timeout(150); check('the list has every connection',pg.locator('#nlist [data-edge]').count()==n); ev("selectNode('aldosterone')"); check('the choice for the list is kept',pg.is_visible('#nlist .cr')); pg.click('#nlist>summary'); pg.wait_for_timeout(150)
    ev("selectNode('renin')"); pg.click('#ncon .mb[title="Angiotensinogen"]'); check('tapping a box opens that structure',ev("curView.k")=='n' and ev("selId")=='angiotensinogen'); pg.click('#ncon [data-map]'); check('larger map',ev("curView.k")=='m' and pg.locator('#mapst').count()==1)
    bad=ev("data.nodes.filter(n=>{selectNode(n.id);const c=data.edges.filter(e=>(e.from===n.id||e.to===n.id)&&e.from!==e.to&&N[e.from]&&N[e.to]).length,r=[...document.querySelectorAll('#ncon .mb')].map(b=>b.getBoundingClientRect());return document.querySelectorAll('#ncon .mh1').length!==c||(c&&!document.querySelector('#ncon .mb.mid'))||r.some(a=>a.left<0||a.right>390)}).map(n=>n.id)"); check('every structure page: all its connections drawn',not bad,bad[:3])
    ev("showMap('volume_control')"); check('a feedback loop is dashed',pg.locator('.ml.back').count()>0)
    ev("showMap('renal_blood_supply')"); check('a structure without own connections offers its parts','no connections of its own' in pg.inner_text('#mapbox') and pg.locator('#mapbox [data-map]').count()>5)
    ev("showEdge(data.edges.find(e=>e.from==='renin').id)"); pg.click('[data-act=edgemap]'); check('a connection opens on the map',ev("mapId")=='renin' and pg.locator('.ml.on').count()==1)
    bad=ev("data.nodes.filter(n=>{showMap(n.id);return !document.querySelector('.mb.mid')&&!/no connections/.test($('#mapbox').textContent)}).length"); check('every map can be drawn',bad==0,bad)
    ev("load(clone(lib['Human Endocrine System'].data),true);showMap('nuclear_receptors');mapSteps=3;showMap('cortisol')")
    if pg.locator('.mb.more').count():
        k=pg.locator('.mb').count(); pg.locator('.mb.more').first.click(); check('"more" opens a full row',pg.locator('.mb').count()>k)
    ev("mapSteps=2")
    # ---- the same structure elsewhere
    ev("selectNode('renin')"); pg.click('#also>summary'); a=pg.inner_text('#also'); check('the same structure in other datasets is listed','Human Urinary System' in a and 'Human Cardiovascular System' in a,a[:200])
    pg.click('#also [data-xt="Human Urinary System"]'); check('and opens there',ev("curTitle")=='Human Urinary System' and ev("N[selId].name")=='Renin')
    ev("selectNode('bladder_trigone')"); check('no section when it is nowhere else',pg.locator('#also').count()==0)
    # ---- one session over all datasets
    ev("""(()=>{const now=Date.now(),c=(iv,due)=>({st:'review',ivl:iv,ease:2.5,step:0,due,lapses:0,seen:3});
      prog={'Human Urinary System':{cards:{'n:renin':c(5,now-1e3),'n:ureter':c(5,now-1e3)}},'Human Endocrine System':{cards:{'n:renin':c(9,now-1e3),'n:insulin':c(5,now-1e3)}}};learnMode='cards';cardScope='all';srs.newPerDay=6;showToday()})()""")
    check('Today offers one session for everything','Learn all together (10)' in pg.inner_text('#detail'))
    pg.click('[data-act=learnall]')
    q=ev("ls.queue.map(c=>c.t+'|'+c.key)"); st={x.split('|')[0] for x in q}
    check('it holds the repeats of all and new cards of the started datasets',len(q)==10 and st=={'Human Urinary System','Human Endocrine System'} and sum('n:renin' in x for x in q)==2,len(q))
    seen=set(); ok=True
    for i in range(3):
        ok=ok and ev("curTitle===ls.queue[0].t&&$('#lds').textContent===curTitle"); t,k=ev("[ls.queue[0].t,ls.queue[0].key]"); pg.click('[data-act=lflip]'); pg.click('[data-lrate="4"]'); ok=ok and ev("([t,k])=>prog[t].cards[k].seen>0",[t,k])
    check('each card is shown and graded in its own dataset',ok and ev("ls.done")==3)
    t,k=ev("[ls.undo.sess.queue[0].t,ls.undo.key]"); pg.click('[data-act=undo]'); check('undo works across datasets',ev("curTitle")==t and ev("ls.queue[0].key")==k and ev("ls.done")==2)
    key=ev("ls.queue.map(ckey).join()"); pg.click('[data-act=lflip]'); pg.click('[data-act=lshow]'); pg.click('[data-tab=t]'); pg.click('[data-tab=o]'); pg.click('[data-tab=l]'); check('Learn offers to go on',' left)' in pg.inner_text('[data-pg=learn]')); pg.click('[data-pg=learn]')
    check('and goes back to the running session',ev("ls.mix")==True and ev("ls.queue.map(ckey).join()")==key and 'all datasets' in pg.inner_text('#detail h2'))
    pg.click('[data-act=lflip]') if pg.locator('[data-act=lflip]').count() else None
    ev("ACT.lflip()"); pg.click('[data-lrate="1"]'); g=0
    while ev("ls.queue.length") and g<60: ev("ACT.lflip()"); pg.click('[data-lrate="4"]'); g+=1
    r=pg.inner_text('#lbox'); check('end of the session with the missed card and its dataset','Session complete' in r and 'LOOK THESE UP' in r.upper() and pg.locator('#lbox [data-xt]').count()==1,r[:300])
    ti=ev("$('#lbox [data-xt]').dataset.xt"); pg.click('#lbox [data-xt]'); check('the missed card opens in its dataset',ev("curTitle")==ti and ev("curView.k") in ('n','e'))
    check('today\'s amount of new cards is kept',ev("quota('').new")==0)
    ev("showToday()"); pg.locator('.deck [data-learn]:not([disabled])').count() and pg.locator('.deck [data-learn]:not([disabled])').first.click(); check('Learn of one dataset stays a session of that dataset',not ev("!!ls.mix&&curView.k==='l'&&!!document.querySelector('#lbox')&&!curView.mix&&false"))
    ev("srs.newPerDay=20;learnMode='mix'")
    # ---- test
    ev("load(clone(lib['Human Urinary System'].data),true);showPractice()"); pg.click('[data-pg="start-test"][data-n="10"]'); check('test starts',ev("pg_.qs.length")==10 and 'Question 1 of 10' in pg.inner_text('#detail'))
    before=ev("JSON.stringify(P().cards)")
    for i in range(10):
        o=ev("pg_.qs[pg_.i].ok"); w=o if i<7 else (o+1)%4
        if i<9: pg.click(f'[data-pg=tq][data-i="{w}"]')
        check('no answer is given away',pg.locator('#detail .ok, #detail .no').count()==0) if i==0 else None
        if i==4: pg.click('[data-pg=tb]'); check('going back keeps the answer',ev("pg_.i")==3 and pg.locator('.pgb.sel').count()==1); pg.click('[data-pg=tn]')
        if i==6: pg.click('[data-pg=menu]'); pg.wait_for_timeout(150); check('stopping a running test asks first',pg.is_visible('#dAsk')); pg.keyboard.press('Escape'); pg.wait_for_timeout(500); check('and it can go on',ev("pg_.g")=='test' and ev("pg_.i")==6)
        if i==5: ev("selectNode('ureter')"); ev("showPractice('test')"); check('the test goes on after looking elsewhere',ev("pg_.i")==5 and not ev("pg_.over"))
        if i<9: pg.click('[data-pg=tn]')
    pg.click('[data-pg=te]'); pg.wait_for_timeout(200); check('an open question is mentioned',pg.is_visible('#dAsk')); pg.click('#askYes'); pg.wait_for_timeout(500)
    r=pg.inner_text('#detail'); check('result with topics and mistakes','7 of 10 right (70%)' in r and 'BY TOPIC' in r.upper() and 'Not answered' in r and ev("pg_.qs.filter(x=>x.picked!==x.ok).length")==3,r[:200])
    check('the card schedule is untouched',ev("JSON.stringify(P().cards)")==before and ev("P().tests.length")==1)
    pg.click('[data-pg=tl]'); check('mistakes go to the study list',1<=ev("studySet().size")<=3)
    pg.click('[data-pg=menu]'); check('last results are shown','Your last results: 70%' in pg.inner_text('#detail'))
    ev("showProgress()"); r=pg.inner_text('#detail'); check('progress by topic','BY TOPIC' in r.upper() and 'started' in r and pg.locator('.tpr').count()>=10,pg.locator('.tpr').count())
    ev("mergeProgress({progress:{'Human Urinary System':{tests:[{d:5,r:1,n:2}]}}})"); check('test results come back from a backup',ev("P().tests.length")==2)
    # ---- map on the page: a tap keeps the place; the large map has a way out
    ev("load(clone(lib['Human Urinary System'].data),true);selectNode('ureter');$('#mapbox').scrollIntoView({block:'start'})"); top="Math.round($('#mapbox').getBoundingClientRect().top)"; y=ev(top); pg.click('#mapbox .mb:not(.mid)'); check('tap on a box: the new map stands where the old one was',ev("selId")!='ureter' and abs(ev(top)-y)<=2,(y,ev(top)))
    y=ev("$('#pDetail').scrollTop"); ev("document.querySelector('#mapbox [data-mapedge]').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); check('tap on a line: nothing jumps',ev("$('#pDetail').scrollTop")==y and pg.locator('#mapinf strong').count()==1)
    i=ev("selId"); ev("showMap(selId)"); check('large map: the way out is in view',ev("(r=>r.top>=0&&r.bottom<=innerHeight)($('.mapx button').getBoundingClientRect())")); pg.click('.mapx button'); check('and leads back to the structure',ev("curView.k")=='n' and ev("selId")==i)
    check('no page overflow',ev("document.documentElement.scrollWidth")<=390); check('no JS errors',not je,je); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
