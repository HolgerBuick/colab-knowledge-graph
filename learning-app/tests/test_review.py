"""Review round of 2026-12-11: safe scope menus, Today counts, study days, quiz feedback, search, full backup and restore,
keyboard, text size, status-bar colour, pronunciation, progress forecast and hardest cards, speed round, storage line,
clean-up of progress when something is deleted. Run: python3 tests/test_review.py"""
import json, tempfile
from finder import find, FIELD, LIST, HIT
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
fails=[]
def check(n,c,x=''):
    print(('PASS ' if c else 'FAIL ')+n+(' '+str(x) if x!='' else ''))
    if not c: fails.append(n)
TITLE='Review <test>'
G={"meta":{"title":TITLE},
 "nodes":[
  {"id":"root","name":"Heart","function":"Pumps blood through the body."},
  {"id":"ra","name":"Right atrium","parent":"root","function":"Receives venous blood from the body."},
  {"id":"rv","name":"Right ventricle","parent":"root","function":"Pumps blood into the pulmonary trunk."},
  {"id":"la","name":"Left atrium","parent":"root","function":"Receives oxygenated blood from the lungs."},
  {"id":"lv","name":"Left ventricle <LV>","parent":"root","function":"Pumps blood into the aorta at high pressure."},
  {"id":"pic","name":"Apex","parent":"root","images":[{"url":"https://example.org/apex.png"}]},
  {"id":"nt","name":"Crista terminalis","parent":"ra","note":"Ridge inside the right atrium (my note)."},
  {"id":"cafe","name":"Café node","parent":"root","function":"A name with an accent, for the search."},
  {"id":"dup","name":"Apex","parent":"la","function":"A second structure with the same name, for the data check."}],
 "edges":[
  {"id":"e1","from":"ra","to":"rv","name":"Tricuspid flow","function":"Blood passes through the tricuspid valve."},
  {"id":"e2","from":"rv","to":"la","name":"Pulmonary circuit","function":"Blood goes through the lungs."},
  {"id":"e3","from":"la","to":"lv","name":"Mitral flow","function":"Blood passes through the mitral valve."}]}
tmp=Path(tempfile.mkdtemp()); gf=tmp/'g.json'; gf.write_text(json.dumps(G))
def start(b,mobile=True):
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=mobile,accept_downloads=True); pg=ctx.new_page(); errs=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.route('**/*',lambda r: r.abort() if r.request.url.startswith('http') else r.continue_())
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false;FUZZ=false')
    return ctx,pg,errs
def imp(pg,path):
    pg.evaluate("$('#err').textContent='';dlg.data.showModal()"); pg.set_input_files('#file',str(path)); pg.wait_for_timeout(700)
ev=lambda pg,js:pg.evaluate(js)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx,pg,errs=start(b)
    imp(pg,gf); pg.wait_for_function("curTitle===%s"%json.dumps(TITLE))
    # ---- scope menus show names with "<" safely
    ev(pg,"selId='lv';cardScope='branch';showLearn()"); pg.wait_for_selector('#lscope')
    opts=pg.locator('#lscope option').all_inner_texts()
    check('scope menu shows a name with "<" as text',any('Left ventricle <LV>' in o for o in opts) and len(opts)==3,opts)
    # ---- the structure field names a structure only while it is the scope
    check('structure field shows the structure that is the scope',pg.input_value('#sb_t')=='Left ventricle <LV>' and pg.is_visible('#sb_x'),pg.input_value('#sb_t'))
    pg.select_option('#lscope','all')
    check('whole dataset as scope: the structure field is empty',pg.input_value('#sb_t')=='' and not pg.is_visible('#sb_x'),pg.input_value('#sb_t'))
    pg.select_option('#lscope','branch')
    check('structure as scope again: its name is back',pg.input_value('#sb_t')=='Left ventricle <LV>')
    ev(pg,"selId='lv';quizScope='all';showQuiz()"); pg.wait_for_selector('#qscope')
    check('quiz: whole dataset as scope leaves the field empty',pg.input_value('#sb_t')=='',pg.input_value('#sb_t'))
    pg.select_option('#qscope','branch')
    check('quiz: structure as scope shows its name',pg.input_value('#sb_t')=='Left ventricle <LV>',pg.input_value('#sb_t'))
    ev(pg,"showPractice()"); check('practice scope menu too',any('<LV>' in o for o in pg.locator('#pscope option').all_inner_texts()))
    # ---- Today counts the same cards as the sessions (note-only and picture-only structures included)
    check('Today counts every card the sessions use',ev(pg,"cardList('all').length===deckInfo(curTitle).total"),ev(pg,"[cardList('all').length,deckInfo(curTitle).total]"))
    check('a note alone and a picture alone make a card',ev(pg,"cardList('all').some(c=>c.id==='nt')&&cardList('all').some(c=>c.id==='pic')"))
    # ---- study days by the calendar
    ev(pg,"hist={};hist[dayKeyAgo(0)]=3;hist[dayKeyAgo(1)]=2;hist[dayKeyAgo(2)]=4")
    check('streak counts days in a row',ev(pg,"streakDays()")==3)
    ev(pg,"delete hist[dayKeyAgo(0)]"); check('streak stays alive while today is still empty',ev(pg,"streakDays()")==2)
    check('day keys step back one calendar day at a time',ev(pg,"(()=>{const k=[0,1,2,3,40,200].map(dayKeyAgo);return new Set(k).size===6&&k[0]===dayKey()})()"))
    # ---- quiz: feedback with the right answer and a way to the structure
    ev(pg,"quizScope='all';showQuiz()"); pg.wait_for_selector('#qc .qo')
    ok=ev(pg,"curQ.ok"); pg.click('#qc [data-opt="%d"]'%((ok+1)%2 if ev(pg,"document.querySelectorAll('#qc .qo').length")==2 else (ok+1)%4))
    fb=pg.inner_text('#qc .fdb.no')
    check('wrong quiz answer: says the right answer',('The answer is' in fb) and ev(pg,"curQ.correct") in fb,fb)
    check('quiz feedback links to the structure',pg.locator('#qc .fdb > [data-go]').count()==1 and pg.locator('#qc .fdb > [data-go]').get_attribute('data-go')==ev(pg,"curQ.id"))
    ev(pg,"quizScope='node';selectNode('ra')"); pg.wait_for_selector('#qc .qo'); pg.click('#qc .qo >> nth=0')
    check('on the structure\'s own page there is no link to itself',pg.locator('#qc .fdb').count()==1 and pg.locator('#qc .fdb > [data-go]').count()==0)
    # ---- search
    pg.click('[data-tab=o]'); find(pg,'right')
    hits=pg.eval_on_selector_all(HIT,'e=>e.map(x=>x.firstChild.textContent)')
    check('search: names that start with the words come first, shortest first',hits[:2]==['Right atrium','Right ventricle'],hits)
    check('search: shows where a structure sits',pg.locator(HIT+' small').first.inner_text().startswith('Heart'))
    check('search ignores accents','Café' in find(pg,'cafe'),find(pg,'cafe'))
    check('search ignores word order','Right ventricle' in find(pg,'ventricle right'))
    t=find(pg,'lungs'); check('search finds a word in the description','Left atrium' in t and 'found in the description' in t,t)
    check('search finds connections with their ends','Left atrium → Left ventricle <LV>' in find(pg,'mitral'))
    find(pg,'xyzzy'); pg.wait_for_function("document.querySelector('.hb-funde').innerText.includes('Nothing found')"); check('search says when nothing matches',pg.locator(HIT).count()==0)
    find(pg,'right'); pg.press(FIELD,'Enter'); check('Enter opens the best match',ev(pg,"selId")=='ra' and not pg.is_visible(FIELD))
    find(pg,'left'); pg.press(FIELD,'Escape'); check('Escape closes the search',not pg.is_visible(FIELD))
    # ---- data check: a name used twice
    check('data check reports a name used twice',any('more than one structure' in t for t in ev(pg,"dataIssues()")))
    # ---- keyboard: learn, flashcards, quiz, outline
    ev(pg,"Object.keys(P().cards).forEach(k=>delete P().cards[k]);P().day=null;saveProg();learnMode='cards';cardScope='all';showLearn()"); pg.wait_for_selector('#lbox [data-act=lflip]')
    pg.click('#detail h2'); pg.keyboard.press('Space'); check('Space shows the answer in Learn',ev(pg,"ls.step&&ls.step.shown")==True)
    d0=ev(pg,"Object.keys(P().cards).length"); pg.keyboard.press('3'); check('3 rates the card Good',ev(pg,"Object.keys(P().cards).length")==d0+1)
    ev(pg,"showCards()"); pg.wait_for_selector('#fbox [data-act=cflip]'); pg.keyboard.press('Enter'); check('Enter turns a flashcard',ev(pg,"cs.shown")==True)
    n0=ev(pg,"cs.queue.length"); pg.keyboard.press('1'); check('1 rates the flashcard Again (it comes back)',ev(pg,"cs.queue.length")==n0 and ev(pg,"cs.shown")==False)
    ev(pg,"quizScope='all';showQuiz()"); pg.wait_for_selector('#qc .qo'); pg.keyboard.press('1'); check('1 answers a quiz question',ev(pg,"curQ.done")==True)
    pg.keyboard.press('Enter'); check('Enter goes to the next question',ev(pg,"curQ.done")==False)
    ev(pg,"selectNode('root')"); pg.click('[data-tab=o]'); pg.focus('#tree .tr[data-go="root"]'); pg.keyboard.press('ArrowLeft')
    check('ArrowLeft folds an outline row',ev(pg,"collapsed.has('root')")==True)
    pg.keyboard.press('ArrowRight'); check('ArrowRight unfolds it',ev(pg,"collapsed.has('root')")==False)
    pg.focus('#tree .tr[data-go="rv"]'); pg.keyboard.press('Enter'); check('Enter on an outline row opens it',ev(pg,"selId")=='rv')
    # ---- pronunciation button
    if ev(pg,"canSay"):
        check('detail page has a pronounce button, the heading keeps only the name',pg.locator('#detail [data-say]').count()==1 and pg.inner_text('#detail h2')=='Right ventricle')
        pg.click('#detail [data-say]'); check('pronounce button does not break anything',not errs,errs)
    else: check('no speech in this browser: no button',pg.locator('[data-say]').count()==0)
    # ---- progress: forecast and the cards forgotten most often
    ev(pg,"P().cards['n:ra']={st:'review',step:0,ivl:3,ease:2.3,lapses:3,due:dayStart()+86400000+3600000,seen:9,b:3};P().cards['e:e3']={st:'review',step:0,ivl:5,ease:2.3,lapses:1,due:Date.now()+5*86400000,seen:4,b:3};saveProg();showProgress()")
    t=pg.inner_text('#detail')
    check('progress shows the next 7 days','next 7 days' in t.lower() and 'Tomorrow' in t,t[:200])
    check('progress lists the cards forgotten most often, worst first',pg.locator('.trow').count()==2 and '3× forgotten' in pg.inner_text('.trow >> nth=0'))
    ev(pg,"saveStudy(new Set())"); pg.click('[data-act=hardlist]')
    check('they go into the study list in one tap (a connection brings both ends)',sorted(ev(pg,"[...studySet()]"))==['la','lv','ra'],ev(pg,"[...studySet()]"))
    # ---- speed round
    ev(pg,"SPEED_MS=2500;P().speed=0;showPractice('speed')"); pg.wait_for_selector('#spdT')
    pg.click('[data-pg=s][data-i="%d"]'%ev(pg,"pg_.cur.ok")); check('speed round counts a right answer',ev(pg,"pg_.right")==1)
    pg.wait_for_timeout(600); pg.keyboard.press(str(((ev(pg,"pg_.cur.ok")+1)%len(ev(pg,"pg_.cur.opts")))+1)); check('keys answer in the speed round too',ev(pg,"pg_.wrong")==1)
    pg.wait_for_function("pg_.over===true",timeout=6000)
    check('time up: result and new best score',('Time is up' in pg.inner_text('#detail')) and ev(pg,"P().speed")==1 and 'New best' in pg.inner_text('#detail'))
    ev(pg,"showPractice()"); check('menu shows the best score','your best: 1' in pg.inner_text('#detail'))
    ev(pg,"showPractice('speed')"); pg.wait_for_selector('#spdT'); ev(pg,"showToday()"); pg.wait_for_timeout(400)
    check('leaving the page stops the round',ev(pg,"pg_.over")==True)
    # ---- text size, status-bar colour
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.click('#more [data-m=fz]'); fs=ev(pg,"parseFloat(getComputedStyle(document.body).fontSize)")
    check('text size: Large makes the text bigger',fs>16 and ev(pg,"localStorage.getItem('wg_fz')")=='1.13',fs)
    metas="[...document.querySelectorAll('meta[name=theme-color]')].map(m=>m.content).join()"
    ev(pg,"Aussehen.setze('dunkel')"); check('dark theme colours the phone\'s status bar',set(ev(pg,metas).split(','))=={'#0d1320'},ev(pg,metas))
    ev(pg,"Aussehen.setze('hell')"); check('light theme colours the phone\'s status bar',set(ev(pg,metas).split(','))=={'#eef1f8'},ev(pg,metas)); ev(pg,"Aussehen.setze('dunkel')")
    # ---- storage line
    ev(pg,"openImgSt()"); pg.wait_for_function("document.querySelector('#ist_quota').textContent.length>10",timeout=5000)
    check('storage dialog says how much the app uses','This app uses' in pg.inner_text('#ist_quota'),pg.inner_text('#ist_quota'))
    ev(pg,"document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(500)
    # ---- full backup: download, then restore on a fresh device
    ev(pg,"hist[dayKeyAgo(3)]=11;kvSet('hist',hist);P().speed=7;saveProg()"); ev(pg,"kvGet('last')")
    with pg.expect_download() as dl: pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.click('#more [data-m=save]'); pg.click('#dSave [data-m=backup]')
    bf=tmp/'backup.json'; dl.value.save_as(str(bf)); j=json.loads(bf.read_text())
    check('backup file: type, every dataset, progress, history, settings',j['type']=='wg-backup' and 'd|'+TITLE in j['own'] and TITLE in j['progress'] and j['history'].get(ev(pg,"dayKeyAgo(3)"))==11 and 'srs' in json.loads(j['own']['set']))
    check('backup file name has the date',dl.value.suggested_filename.startswith('study-backup-20') and dl.value.suggested_filename.endswith('.json'),dl.value.suggested_filename)
    check('a backup counts as an export (no reminder)',ev(pg,"kvGet('lastExport')")>0)
    cards_before=ev(pg,"Object.keys(P().cards).length")
    pf=tmp/'progress.json'; pf.write_text(ev(pg,"JSON.stringify({type:'wg-progress',version:1,progress:prog,history:hist})"))
    check('no JS errors on the first device',not errs,errs); ctx.close()
    ctx,pg,errs=start(b)
    imp(pg,bf); pg.wait_for_function("curTitle===%s"%json.dumps(TITLE),timeout=5000)
    check('restore: the dataset is back and open',ev(pg,"Object.keys(lib)")==[TITLE])
    check('restore: progress, best score and history are back',ev(pg,"Object.keys(P().cards).length")==cards_before and ev(pg,"P().speed")==7 and ev(pg,"hist[dayKeyAgo(3)]")==11)
    check('restore: the message says what happened','Backup restored' in pg.inner_text('#toast'),pg.inner_text('#toast'))
    check('restore: Today is shown',ev(pg,"curView.k")=='t')
    pg.wait_for_timeout(1500); ev(pg,"$('#err').textContent='';dlg.data.showModal()"); pg.set_input_files('#file',str(bf))
    pg.wait_for_function("document.querySelector('#toast').textContent.includes('already here')",timeout=5000)
    check('the same backup again: nothing asked, nothing doubled',ev(pg,"Object.keys(lib).length")==1)
    ev(pg,"data.nodes[0].function='My own edit';persist()"); ev(pg,"kvGet('last')")
    imp(pg,bf); pg.wait_for_timeout(600)
    check('a changed dataset: nothing asked, your own text stays',ev(pg,"lib[curTitle].data.nodes[0].function")=='My own edit' and ev(pg,"Object.keys(lib).length")==1)
    ev(pg,"document.querySelectorAll('dialog[open]').forEach(d=>d.close())"); pg.wait_for_timeout(400)
    ev(pg,"prog={};saveProg()"); imp(pg,pf); pg.wait_for_timeout(300)
    check('a progress file in the dataset import is recognised','Progress imported' in pg.inner_text('#toast') and ev(pg,"Object.keys(P().cards).length")==cards_before,pg.inner_text('#toast'))
    # ---- deleting removes the flashcards of the structure and its connections
    ev(pg,"P().cards['n:la']={st:'review',step:0,ivl:3,ease:2.5,lapses:0,due:0,seen:2,b:3};P().cards['e:e2']={st:'review',step:0,ivl:3,ease:2.5,lapses:0,due:0,seen:2,b:3};P().cards['e:e3']={st:'learn',step:0,ivl:0,ease:2.5,lapses:0,due:0,seen:1,b:1};saveProg()")
    ev(pg,"selectNode('la');delNode();0"); pg.click('#askYes'); pg.wait_for_timeout(300)
    check('deleting a structure removes its cards and those of its connections',ev(pg,"['n:la','e:e2','e:e3'].every(k=>!(k in P().cards))") and ev(pg,"!N.la"))
    ev(pg,"showEdge('e1')"); ev(pg,"P().cards['e:e1']={st:'learn',step:0,ivl:0,ease:2.5,lapses:0,due:0,seen:1,b:1};delEdge();0"); pg.click('#askYes'); pg.wait_for_timeout(300)
    check('deleting a connection removes its card',ev(pg,"!('e:e1' in P().cards)&&!E.e1"))
    # ---- backup reminder offers the backup in one tap
    ev(pg,"kvSet('lastExport',0);kvSet('firstUse',Date.now()-20*864e5)"); ev(pg,"kvGet('last')")
    pg.reload(); pg.wait_for_selector('html[data-ready]')
    check('reminder band has a "Back up now" button',pg.is_visible('#warnGo') and 'Back up now' in pg.inner_text('#warnGo'))
    with pg.expect_download() as dl2: pg.click('#warnGo')
    check('the button saves the backup and hides the band',dl2.value.suggested_filename.startswith('study-backup-') and not pg.is_visible('#warn'))
    check('no JS errors on the second device',not errs,errs)
    # ---- quiz: never a second right answer among the options
    Q={"meta":{"title":"Quiz check"},"nodes":[
      {"id":"root","name":"Root","etymology":"Root word","function":"Holds everything."},
      {"id":"ga","name":"Group A","parent":"root","etymology":"Group word A","function":"Holds the A parts."},
      {"id":"a1","name":"Part A1","parent":"ga","etymology":"Latin pars 'part'","function":"First part of A.","images":[{"url":"https://example.org/same.png"}]},
      {"id":"a1x","name":"Piece A1x","parent":"a1","etymology":"Piece word","function":"Small piece inside A1."},
      {"id":"a2","name":"Part A2","parent":"ga","etymology":"Word A2","function":"Same function text for two parts."},
      {"id":"gb","name":"Group B","parent":"root","etymology":"Group word B","function":"Holds the B parts."},
      {"id":"b1","name":"Part B1","parent":"gb","etymology":"Latin pars 'part'","function":"Shared text for B1 and B3."},
      {"id":"b2","name":"Part B2","parent":"gb","etymology":"Word B2","function":"Second part of B.","images":[{"url":"https://example.org/same.png"}]},
      {"id":"b3","name":"Part B3","parent":"gb","etymology":"Word B3","function":"Shared text for B1 and B3."},
      {"id":"gc","name":"Group C","parent":"root","etymology":"Group word C","function":"Holds the C parts."},
      {"id":"c1","name":"Part C1","parent":"gc","etymology":"Word C1","function":"First part of C."},
      {"id":"c2","name":"Part C2","parent":"gc","etymology":"Word C2","function":"Same function text for two parts."},
      {"id":"gd","name":"Group D","parent":"root","etymology":"Group word D","function":"Holds one part only."},
      {"id":"d1","name":"Lone D1","parent":"gd","etymology":"Word D1","function":"The only part of D."},
      {"id":"d1x","name":"Tip D1x","parent":"d1","etymology":"Word D1x","function":"The only piece of D1."}],
     "edges":[
      {"id":"x1","from":"a1","to":"b1","name":"Link","function":"A1 to B1."},
      {"id":"x2","from":"a1","to":"c1","name":"Link","function":"A1 to C1."},
      {"id":"x3","from":"a1","to":"b2","name":"Other link","function":"A1 to B2."},
      {"id":"x4","from":"a2","to":"b3","name":"Route one","function":"A2 to B3."},
      {"id":"x5","from":"a2","to":"b3","name":"Route two","function":"A2 to B3 again."},
      {"id":"x6","from":"b2","to":"c2","name":"Third link","function":"B2 to C2."},
      {"id":"x7","from":"c1","to":"b3","name":"Fourth link","function":"C1 to B3."}]}
    qf=tmp/'quiz.json'; qf.write_text(json.dumps(Q))
    ctx3,pg3,errs3=start(b); imp(pg3,qf); pg3.wait_for_function("curTitle==='Quiz check'",timeout=5000)
    r=pg3.evaluate("""()=>{const bad=[],seen={};const hit=(k,ok)=>{seen[k]=(seen[k]||0)+1;if(!ok)bad.push(k)};
      for(let i=0;i<150;i++){
        questions('a1',true).forEach(q=>{const o=[q.correct,...(q.w||[])];
          if(q.q.startsWith('Which term has this origin'))hit('origin',!o.includes('Part B1'));
          if(q.t==='img')hit('picture',!o.some(x=>['Part B2','Piece A1x','Group A','Root'].includes(x)));
          if(q.q.includes('<b>Link</b> leads from'))hit('leads to',q.correct==='Part B1'?!o.some(x=>['Part C1','Group B','Root'].includes(x)):!o.some(x=>['Part B1','Group C','Root'].includes(x)))});
        questions('b1',true).forEach(q=>{const o=[q.correct,...(q.w||[])];
          if(q.q.includes('receives <b>Link</b> from'))hit('comes from',!o.some(x=>['Group A','Root','Piece A1x'].includes(x)));
          if(q.q.startsWith('Which structure matches this function'))hit('function (sister structure)',!o.includes('Part B3'));
          if(q.kind==='tf'&&q.t==='tf'&&q.correct==='False')hit('true/false function',!q.q.includes('Shared text for B1 and B3'))});
        questions('d1x',true).forEach(q=>{
          if(q.kind==='tf'&&q.t==='rel'&&q.correct==='False'){const m=q.q.match(/is part of <b>(.*?)<\\/b>/);hit('true/false part of',!(m&&['Group D','Root','Lone D1'].includes(m[1])))}});
        questions('a1x',true).forEach(q=>{const o=[q.correct,...(q.w||[])];
          if(q.q.startsWith('Which larger structure'))hit('belongs to',!o.some(x=>['Group A','Root'].includes(x)))});
        questions('a2',true).forEach(q=>{const o=[q.correct,...(q.w||[])];
          if(q.q.startsWith('Which structure matches this function'))hit('function',!o.includes('Part C2'));
          if(q.q.startsWith('What is the connection'))hit('connection name',!(o.includes('Route one')&&o.includes('Route two')))});
      }
      return {bad:[...new Set(bad)],seen}}""")
    for k in ['origin','picture','leads to','comes from','belongs to','true/false part of','function','function (sister structure)','true/false function','connection name']:
        check('quiz never offers a second right answer: '+k,r['seen'].get(k,0)>0 and k not in r['bad'],r['seen'].get(k,0))
    pairs_ok=pg3.evaluate("()=>{cardScope='all';for(let i=0;i<200;i++){const m=newMatch();if(!m)return false;const f=m.ids.map(id=>normTxt(N[id].function));if(new Set(f).size!==f.length)return false}return true}")
    check('match pairs never shows two identical descriptions',pairs_ok)
    # ---- share the app: link dialog, share sheet, copy
    pg3.evaluate("window.__sh=null;navigator.share=d=>{window.__sh=d;return Promise.resolve()};window.__cp=null;Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>{window.__cp=t;return Promise.resolve()}},configurable:true})")
    pg3.evaluate("showMore()"); pg3.click('hb-menue .hb-teilen'); pg3.wait_for_selector('#dShareApp[open]')
    url=pg3.input_value('#saUrl')
    check('share: the dialog shows the app address (Pages address when opened from a file)',url=='https://holgerbuick.github.io/colab-knowledge-graph/learning-app/',url)
    pg3.click('#saShare'); pg3.wait_for_timeout(200)
    sh=pg3.evaluate("window.__sh")
    check('share: the phone share sheet gets title, text and link',sh and sh['url']==url and 'study app' in sh['text'],sh)
    pg3.click('#saCopy'); pg3.wait_for_timeout(200)
    check('share: copy puts the link on the clipboard',pg3.evaluate("window.__cp")==url and 'Link copied' in pg3.inner_text('#toast'))
    pw4=ctx3.new_page()
    def serve(r):
        u=r.request.url
        if u.startswith('http://study.test/app/'):
            f=ROOT/(u.split('/app/',1)[1].split('?')[0] or 'index.html')
            return r.fulfill(path=str(f)) if f.is_file() else r.fulfill(status=404)
        return r.abort()
    pw4.route('**/*',serve); pw4.goto('http://study.test/app/index.html'); pw4.wait_for_selector('html[data-ready]')
    check('share: on the web the app shares its own address',pw4.evaluate("appUrl()")=='http://study.test/app/',pw4.evaluate("appUrl()"))
    pw4.close()
    check('no JS errors in the quiz check',not errs3,errs3)
    b.close()
print('FAILED:',fails or 'none')
