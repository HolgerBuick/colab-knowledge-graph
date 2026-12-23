"""Mix-ups, comparing two structures, word roots, reading aloud.
Run: python3 tests/test_roots_mixups_listen.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def ds(n): return json.loads((ROOT/'datasets'/(n+'.json')).read_text(encoding='utf-8'))
URO,HEART=ds('urinary-system'),ds('cardiovascular-system')
# a fake voice: keeps what was spoken, ends after a moment
VOICE="""window.spoken=[];window.SpeechSynthesisUtterance=function(t){this.text=t};
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{t:0,speak(u){spoken.push(u.text);this.t=setTimeout(()=>u.onend&&u.onend(),20)},cancel(){clearTimeout(this.t)},getVoices(){return[]}}});"""
with sync_playwright() as pw:
    b=pw.chromium.launch(); cx=b.new_context(viewport={'width':390,'height':800}); cx.add_init_script(VOICE); pg=cx.new_page(); je=[]; pg.on('pageerror',lambda e:je.append(str(e)))
    ev=pg.evaluate; txt=lambda:pg.inner_text('#detail'); fit=lambda:ev("$('#pDetail').scrollWidth<=390")
    def boot(): pg.goto((ROOT/'index.html').as_uri()); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    boot(); ev("async([a,b])=>{await addDataset(a);await addDataset(b);load(clone(lib['Human Urinary System'].data),true)}",[URO,HEART])
    # ---- mix-ups are remembered
    ev("showConf()"); check('empty page explains itself','Nothing here yet' in txt())
    pick="(()=>{for(let k=0;k<400;k++){nextQ();if(curQ.q.t==='name')return curQ.opts.findIndex((o,i)=>i!==curQ.ok)}})()"
    ev("showQuiz()"); w=ev(pick); names=ev("[curQ.correct,curQ.opts[%d]]"%w); pg.click(f'[data-opt="{w}"]')
    c=ev("confAll()"); check('a wrong quiz answer is kept as a pair',len(c)==1 and {c[0]['na'],c[0]['nb']}==set(names),c)
    ev(pick); pg.click('[data-opt="%d"]'%ev("curQ.ok")); check('a right answer is not',ev("confAll().length")==1)
    ev("learnMode='quiz';showLearn(false,'',true)"); ev("ls.step.q=questions(ls.queue[0].id).find(q=>q.t==='name'),ls.step.opts=optsOf(ls.step.q),ls.step.ok=ls.step.opts.indexOf(ls.step.q.correct),drawLearn()")
    pg.click('[data-lopt="%d"]'%ev("ls.step.opts.findIndex((o,i)=>i!==ls.step.ok)")); n=ev("confAll().length"); check('so is one in Learn',n==2,n)
    pg.click('#lbox .why [data-cmp]'); check('compare opens from the wrong answer',ev("curView.k")=='v' and pg.locator('.cmp h3').count()==2); pg.go_back(); pg.wait_for_timeout(300)
    check('and back continues the session',pg.locator('#lbox .why').count()==1); pg.click('[data-act=lnext]'); pg.click('[data-act=undo]'); check('undo takes the pair back',ev("confAll().length")==1); ev("learnMode='mix'")
    ev("showPractice('test',10)"); ev("pg_.qs.forEach(x=>x.picked=(x.ok+1)%x.opts.length)"); exp=ev("new Set(pg_.qs.map(x=>confPair(x.q,x.opts[x.picked],x.id)).filter(Boolean).map(p=>confKey(...p))).size"); ev("endTest()")
    n=ev("confAll().length"); check('and wrong answers in a test',exp>0 and n>=exp,[exp,n])
    bad=ev("(()=>{let n=0,m=0;for(const x of data.nodes)for(const q of questions(x.id))for(const w of q.w){const p=confPair(q,w,x.id);if(!p)continue;n++;if(N[p[0]].name!==(q.kind==='rev'?x.name:q.correct)&&q.t!=='desc')m++}return[n,m]})()"); check('pairs always hold the right and the picked structure',bad[0]>1000 and bad[1]==0,bad)
    ev("showToday()"); check('Today offers them',pg.locator('#confBox').count()==1)
    # ---- telling them apart
    ev("prog={};confAdd('ureter','urethra');confAdd('ureter','urethra')"); ev("load(clone(lib['Human Cardiovascular System'].data),true)")
    pg.click('#bMenu'); pg.click('[data-m=practice]'); pg.click('[data-m=conf]'); check('pairs of other datasets are listed','Ureter ⇄ Urethra' in txt() and 'mixed up 2×' in txt(),txt()[-160:])
    def rnd(right=True):
        n=0
        while pg.locator('#rnd').count():
            i=ev("r=>{const c=pg_.qs[pg_.i];return c.opts.findIndex(o=>(o[0]===c.ok)===r)}",right); pg.click(f'#rnd [data-i="{i}"]'); pg.click('[data-pg=rn]'); n+=1
        return n
    pg.click('[data-pg0=pair]'); check('only the two names are offered',pg.locator('#rnd .qo').count()==2 and set(pg.locator('#rnd .qo').all_inner_texts())=={'Ureter','Urethra'})
    n=rnd(); x=ev("confAll()[0]"); check('a clean round counts once, comes back tomorrow',n>=2 and x['ok']==1 and x['due']>ev("Date.now()") and f'{n} of {n} right' in txt(),[n,x])
    pg.click('[data-pg0=pair]'); rnd(); check('a second round on the same day does not count',ev("confAll()[0].ok")==1)
    for _ in range(2): ev("Object.values(prog['Human Urinary System'].conf)[0].due=0;showConf()"); pg.click('[data-pg0=pair]'); rnd()
    ev("showConf()"); check('after three days it is done',ev("confAll().length")==0 and '1 pair told apart' in txt())
    ev("withDeck('Human Urinary System',()=>confAdd('ureter','urethra'))"); ev("showConf()"); pg.click('[data-pg0=pair]'); rnd(False); check('mistakes start again',ev("confAll()[0].ok")==0 and 'LOOK AT THESE AGAIN' in txt().upper())
    q=ev("(()=>{let bad=0,n=0;load(clone(lib['Human Urinary System'].data),true);const l=data.nodes;for(let i=0;i<l.length;i++)for(const y of [l[(i+1)%l.length],l[(i*7+3)%l.length]]){if(y===l[i]||y.name===l[i].name)continue;for(const q of pairQs(l[i].id,y.id)){n++;if(q.main){if(q.q.toLowerCase().includes('<blockquote>'+N[q.ok].name.toLowerCase()))bad++}}}return[n,bad]})()"); check('questions for any two structures',q[0]>600 and q[1]==0,q)
    # ---- compare
    ev("selectNode('ureter')"); pg.click('#detail [data-cmp=ureter]'); check('first choose the second one','with …' in txt() and pg.locator('.cmp').count()==0)
    pg.fill('#cmp2_t','urethra'); pg.locator('#cmp2_w button[data-v="urethra"]').click(); t=txt(); check('side by side',pg.locator('.cmp h3').count()==2 and 'WHAT IT DOES' in t.upper() and 'ORIGIN OF THE NAME' in t.upper(),t[:200]); check('fits the page',fit())
    pg.click('[data-pg0=pair]'); check('test me on these two',set(pg.locator('#rnd .qo').all_inner_texts())=={'Ureter','Urethra'})
    ev("l=>{for(const n of data.nodes.slice(0,120))showCmp(n.id,data.nodes[Math.random()*data.nodes.length|0].id)}",0); check('any two can be compared',ev("curView.k")=='v')
    # ---- word roots
    p=ev("t=>rootsOf(t).map(r=>[r.k,r.lang,r.mean])","Greek haima 'blood' + philos 'loving'"); check('origin is read',p==[['haima','Greek','blood'],['philos','Greek','loving']],p)
    check('phrases and names are no roots',ev("rootsOf(\"Latin digitus minimus 'smallest finger'\").length+rootsOf('after the German anatomist Franz von Leydig').length+rootsOf(\"Latin 'black substance'\").length")==0)
    check('language changes inside a text',ev("rootsOf(\"Latin ilium 'flank' + Greek psoa 'loin muscle'\").map(r=>r.lang).join()")=='Latin,Greek')
    h=ev("[['kytos','Leucocyte'],['haima','Hemoglobin'],['nephros','Nephron'],['kardia','Myocardium'],['ren','Heart']].map(([w,n])=>{const h=rootHit(w,n);return h?n.slice(h[0],h[0]+h[1]):''})"); check('root is found in the term',[x.lower() for x in h]==['cyt','hem','nephro','cardi',''],h)
    ev("selectNode('nephron')"); pg.click('#nroots [data-root=nephros]'); check('from a structure to all terms of its root','kidney' in txt() and pg.locator('#detail mark').count()>2 and pg.locator('#detail [data-xgo]').count()>2)
    pg.locator('#detail [data-xt="Human Cardiovascular System"], #detail [data-xgo]').first.click(); check('and on to a term',ev("curView.k")=='n'); pg.go_back(); pg.wait_for_timeout(300); check('back returns to the root',ev("curView.k+curView.id")=='wnephros')
    pg.click('#crumbs [data-act=roots]'); pg.fill('#rootq','kidney'); check('search by meaning',pg.locator('#rootl [data-root=ren]').count()==1 and pg.locator('#rootl [data-root=nephros]').count()==1); pg.fill('#rootq',''); check('list fits',fit() and pg.locator('#rootl .cr').count()>40)
    cl=ev("(()=>{let n=0,bad=0;for(let i=0;i<15;i++){rootProg={};const g=newRoot();for(const q of g.qs){n++;const m=q.opts.map(o=>o[1]);if(new Set(m).size!==4||q.opts.filter(o=>o[0]===q.ok).length!==1)bad++;for(const o of q.opts)if(o[0]!==q.ok&&rootClash(rootMap().get(o[0]),rootMap().get(q.ok)))bad++}}return[n,bad]})()"); check('four different meanings, one right',cl[0]==150 and cl[1]==0,cl)
    pg.click('[data-pg0=root]'); rnd(); check('a round of ten',ev("Object.values(rootProg).length")==10 and '10 of 10 right' in txt())
    ev("Object.values(rootProg).forEach(v=>v.due=0)"); ks=ev("Object.keys(rootProg).sort()"); pg.click('[data-pg0=root]'); check('due ones come first',ev("pg_.qs.map(q=>q.k).sort()")==ks); rnd(); ev("showRoots()"); check('twice right on different days = known','10 of ' in txt())
    # ---- kept: restart, backup, merge
    bk=ev("backupText()"); ev("kvGet('last')"); pg.wait_for_timeout(300); boot(); check('kept after a restart',ev("Object.keys(rootProg).length")==10 and ev("confAll().length")==1)
    r=ev("t=>{prog={};rootProg={};mergeProgress(JSON.parse(t));return[Object.keys(rootProg).length,confAll().length]}",bk); check('part of the backup',r==[10,1],r)
    r=ev("t=>{Object.assign(prog['Human Urinary System'].conf['ureter|urethra'],{ok:3,d:Date.now()+5});mergeProgress(JSON.parse(t));return confAll().length}",bk); check('an older backup does not bring a solved pair back',r==0,r)
    r=ev("()=>{mergeProgress({progress:{X:{conf:{q:{a:1},z:null,y:{a:'a',b:'a',n:1,d:1}}}},roots:{'<b>':{b:1,due:1},ok:{b:'x'}}});return[Object.keys((prog.X||{}).conf||{}).length,Object.keys(rootProg).length]}"); check('damaged entries are ignored',r==[0,10],r)
    # ---- listen
    pg.click('#bMenu'); pg.click('#dMenu [data-m=practice]'); pg.click('.ways [data-m=hear]'); check('quiet until Play',ev("spoken.length")==0 and pg.locator('[data-hear=play]').count()==1)
    ev("hp.gap=.05"); first=ev("N[he.ids[0]]"); pg.click('[data-hear=play]'); pg.wait_for_function("he.i>=1",timeout=8000); s=ev("spoken"); clean=lambda t:' '.join(t.split())
    check('name first, then the whole description',s[0] in first['name'] and clean(first['function'])==clean(' '.join(s[1:1+ev("hearCut(%s).length"%json.dumps(first['function']))])),s[:3])
    pg.click('[data-hear=play]'); n=ev("spoken.length"); pg.wait_for_timeout(1500); check('pause is quiet',ev("spoken.length")==n and ev("he.on")==False)
    pg.click('[data-hear=play]'); pg.click('[data-tab=t]'); n=ev("spoken.length"); pg.wait_for_timeout(1500); check('leaving the page stops it',ev("spoken.length")==n and not ev("he.on"))
    ev("showHear()"); i=ev("he.i"); pg.click('[data-hear=next]'); check('next',ev("he.i")==i+1); pg.click('[data-hear=star]'); check('add to the study list',ev("studySet().has(he.ids[he.i])"))
    pg.click('#pDetail summary'); pg.select_option('#hdir','fn'); check('description first hides the name',ev("(()=>{he.on=true;hearDraw();const r=!$('#hear').innerText.includes(N[he.ids[he.i]].name);he.on=false;return r})()")); check('page fits',fit())
    ev("hp.gap=.05;spoken.length=0;he.i=he.ids.length-1;hearPlay()"); pg.wait_for_function("!he.on",timeout=20000); check('ends by itself','heard ✓' in txt())
    check('no JS errors',not je,je[:3]); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
