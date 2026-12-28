"""Learn session: Next after a wrong typed answer, look-alike names, order of new cards, session goes on after looking something up,
names hidden in questions, unsaved edit text, outline filter, backup reminder. Run: python3 tests/test_session.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
with sync_playwright() as pw:
    b=pw.chromium.launch(); pg=b.new_context(viewport={'width':390,'height':800}).new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e)))
    ev=pg.evaluate
    def boot(): pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    pg.goto((ROOT/'index.html').as_uri()); boot()
    ev("d=>load(d)",json.loads((ROOT.parent/'buecher/muscular-system.json').read_text()))
    # new cards: overview first
    ev("learnMode='mix';showLearn(false)")
    dep="(()=>{const d=i=>{let k=0;for(let p=N[i].parent;p;p=N[p].parent)k++;return k};return Math.max(...ls.queue.filter(c=>c.kind==='n').map(c=>d(c.id)))})()"
    check('new cards start with the overview',ev(dep)<=2 and ev("ls.queue.some(c=>c.id==='muscular_system')"),ev(dep))
    check('a connection comes after both its ends',ev("(()=>{const o=overviewOrder(cardList('all')),p={};o.forEach((c,i)=>p[c.key]=i);return data.edges.every(e=>p['e:'+e.id]>p['n:'+e.from]&&p['e:'+e.id]>p['n:'+e.to])&&o.length===cardList('all').length})()"))
    ev("srs.mixNew=true;showLearn(false)"); check('"Mixed" order is still possible',ev(dep)>=3 or ev("ls.queue.some(c=>c.kind==='e')")); ev("srs.mixNew=false")
    ev("openSrs()"); pg.select_option('#s_ord','1'); pg.click('#bSrs'); pg.wait_for_timeout(500); check('order setting is saved',ev("srs.mixNew")==True and ev("sanitizeSrs({mixNew:true}).mixNew") and not ev("sanitizeSrs({}).mixNew")); ev("srs.mixNew=false")
    # typed answers
    ev("learnMode='type';showLearn(false)"); check('typed question is shown',ev("ls.step.mode")=='t')
    k=ev("ls.queue[0].key"); pg.click('[data-act=ltskip]'); pg.click('[data-act=lnext]'); check('Next works after a wrong typed answer',ev("ls.queue[0].key")!=k and ev("ls.missed.size")==1)
    n=ev("N[ls.queue[0].id].name.replace(/\\(.*?\\)/g,'').trim()"); pg.fill('#ltype',n); pg.keyboard.press('Enter'); check('right typed answer',ev("ls.step.right")==True); ev("ACT.lnext()"); check('Next is not possible after a right one before rating',ev("ls.step&&ls.step.picked")==0); pg.click('[data-lrate="4"]')
    ty=lambda s,i:ev("([s,i])=>typedRight(s,i)",[s,i])
    check('the name of another structure is no typing slip',not ty('adductor hallucis','abductor_hallucis') and not ty('Internal intercostals','external_intercostals') and not ty('perimysium','epimysium') and not ty('Type II fibres','type_1_fibres'))
    check('real slips and other names are still accepted',ty('gastrocnemus','gastrocnemius') and ty('abducter hallucis','abductor_hallucis') and ty('quads','quadriceps_femoris') and ty('muscle cell','muscle_fibre') and ty('supraspinatis','supraspinatus'))
    c=ev("(()=>{let c=[];data.nodes.forEach(a=>data.nodes.forEach(b=>{if(a!==b&&typedRight(b.name,a.id))c.push([a.name,b.name])}));return c})()"); check('no structure name counts for another structure',not c,c[:5])
    # session goes on
    done=ev("ls.done"); key=ev("ls.queue.map(c=>c.key).join()"); pg.click('[data-tab=o]'); ev("selectNode('masseter')"); pg.click('[data-tab=l]'); pg.click('[data-pg=learn]')
    check('looking something up does not restart the session',ev("ls.done")==done and ev("ls.queue.map(c=>c.key).join()")==key and done>=1,done)
    ev("cardScope='branch';selId='deltoid';selectNode('rotator_cuff');ACT['learn-here']()"); q=ev("ls.queue.length"); ev("learnMode='mix';startLearn();ACT.lflip()"); pg.click('[data-lrate="4"]'); ev("ACT.lshow()"); pg.click('[data-tab=l]'); pg.click('[data-pg=learn]')
    check('the chosen branch stays the scope after "In outline"',ev("selId")=='rotator_cuff' and ev("ls.done")==1 and ev("ls.queue.length")==q-1,(ev("selId"),q))
    ev("selectNode('masseter');ACT['learn-here']()"); check('"Learn this" always starts a new session',ev("selId")=='masseter' and ev("ls.done")==0)
    ev("cardScope='all';startLearn();ACT.lflip()"); pg.click('[data-lrate="4"]'); ev("P().cards[ls.queue[0].key]={st:'review',ivl:5,ease:2.5,step:0,due:Date.now()+9e8,lapses:0,seen:1};showLearn(false)"); check('a card graded elsewhere starts a new session',ev("ls.done")==0)
    # questions hide the name
    ev("N.deltoid.function='The deltoid, or delta muscle, lifts the arm. Deltoids tire.'"); check('name and other names are hidden in the question',ev("maskPhrase(N.deltoid)")=='The _____, or _____, lifts the arm. Deltoids tire.' and 'delta muscle' not in ev("maskName(N.deltoid)"),ev("maskPhrase(N.deltoid)"))
    # unsaved text
    ev("selectNode('soleus');editNode(N.soleus)"); pg.fill('#f_note','my half finished note'); pg.click('[data-tab=o]'); ev("selectNode('masseter');editNode(N.masseter)"); check('another structure does not get the text',pg.input_value('#f_note')=='')
    ev("selectNode('soleus');editNode(N.soleus)"); check('unsaved text comes back',pg.input_value('#f_note')=='my half finished note' and not ev("N.soleus.note"))
    pg.click('[data-act=cancel]'); ev("editNode(N.soleus)"); check('Cancel discards it',pg.input_value('#f_note')==''); pg.fill('#f_note','saved'); pg.click('[data-act=save-n]'); check('Save keeps it',ev("N.soleus.note")=='saved' and ev("draft")is None)
    # outline filter, reminder
    pg.click('[data-tab=o]'); pg.click('#bFlt'); pg.fill('#tq','six-pack'); pg.wait_for_timeout(350); check('outline filter finds other names','Rectus abdominis' in pg.inner_text('#tree')); pg.fill('#tq','')
    ev("lastExport=0;copyJSON()"); pg.wait_for_timeout(200); check('exporting one dataset does not count as a backup',ev("lastExport")==0); ev("document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(500)
    # more new cards, reset, odd files, linked file
    ev("cardScope='all';learnMode='mix';P().cards={};saveProg();showLearn(false,'review')"); ev("ACT.morenew()"); check('"20 more new" really gives new cards',ev("ls.queue.length")>=20,ev("ls.queue.length"))
    ev("saveStudy(new Set(['soleus','masseter']));P().cards['n:soleus']={st:'learn',due:1,seen:1,step:0,ivl:0,ease:2.5,lapses:0};saveProg();showProgress()"); pg.click('[data-act=preset]'); pg.click('#askYes'); pg.wait_for_timeout(500)
    check('reset clears the cards but keeps the study list',ev("Object.keys(P().cards).length")==0 and ev("studySet().size")==2)
    ev("""()=>{window.__w=[];const D=data;fh={name:'x.json',queryPermission:async()=>'granted',createWritable:async()=>({write:async s=>__w.push(JSON.parse(s).meta.title),close:async()=>{}})};N.soleus.note='late';persist();
      load({meta:{title:'Odd'},nodes:[{id:'a',name:'A',function:12,etymology:7}],edges:[]})}"""); pg.wait_for_timeout(500)
    check('a change made just before switching still reaches its linked file',ev("__w")==['Human Muscular System'],ev("__w"))
    ev("selectNode('a');questions('a');showLearn(false)"); check('numbers in an imported file are turned into text',ev("N.a.function")=='12')
    check('no JS errors',not je,je); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
