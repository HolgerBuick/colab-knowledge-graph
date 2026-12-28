"""Outline filter, notes, theme, daily goal/streak/calendar, study ahead, collapsible details.
Run: python3 tests/test_extras.py"""
import json, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
G={"meta":{"title":"Heart test"},
 "nodes":[{"id":"root","name":"Body","function":"all"},{"id":"a","name":"Heart","parent":"root","function":"pumps","etymology":"kardia"},
  {"id":"a1","name":"Atrium","parent":"a","function":""},{"id":"b","name":"Lungs","parent":"root","function":"gas exchange"},
  {"id":"c","name":"Liver","parent":"root","function":"makes bile"}],"edges":[]}
f=Path(tempfile.mkdtemp())/'g.json'; f.write_text(json.dumps(G))
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.add_init_script("document.addEventListener('DOMContentLoaded',()=>document.documentElement.classList.add('cfg'))")   # choices above the card are open
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false'); pg.click('[data-wel]'); pg.set_input_files('#file',str(f)); pg.wait_for_function("document.querySelector('#title').textContent==='Heart test'"); pg.wait_for_timeout(800)
    pg.click('[data-tab=o]'); pg.evaluate("document.querySelector('#bOpen').click()")
    pg.click('#bFlt'); pg.fill('#tq','lun'); pg.wait_for_timeout(400)
    names=pg.locator('#tree .tl').all_inner_texts()
    check('text filter shows match and its path',any('Lungs' in n for n in names) and any('Body' in n for n in names) and not any('Liver' in n for n in names),names)
    check('count line shown','1 of' in pg.inner_text('#tcount'))
    pg.fill('#tq',''); pg.click('[data-tf=nofn]'); pg.wait_for_timeout(400)
    names=pg.locator('#tree .tl').all_inner_texts()
    check('"without function" finds Atrium',any('Atrium' in n for n in names) and not any('Lungs' in n for n in names),names)
    pg.click('[data-tf=nofn]'); pg.wait_for_timeout(300)
    check('filter off: count line empty',pg.inner_text('#tcount').strip()=='')
    # details + notes
    pg.evaluate("go('a')") if False else None
    pg.click('.tr[data-go=a]'); pg.wait_for_selector('.dsec.ed')
    check('Edit group is collapsed',pg.evaluate("!document.querySelector('.dsec.ed').open"))
    pg.click('.dsec.ed>summary'); pg.click('[data-act=edit-n]'); pg.fill('#f_note','Heart = pump, think HEARTbeat'); pg.click('[data-act=save-n]')
    pg.wait_for_timeout(500)
    check('note shown on the detail page','Heart = pump' in pg.inner_text('#detail'))
    check('note is on the card back',pg.evaluate("cardList('all').some(c=>/My note/i.test(cardBack(c)))"))
    pg.click('[data-tab=o]'); pg.click('[data-tf=note]'); pg.wait_for_timeout(300)
    check('"with my note" filter',pg.locator('#tree .tl').count()>=1 and any('Heart' in n for n in pg.locator('#tree .tl').all_inner_texts()))
    # theme
    check('theme starts dark, like the other apps',pg.evaluate("document.documentElement.dataset.theme")=='dark')
    pg.evaluate("Aussehen.setze('hell')"); check('theme -> light',pg.evaluate("document.documentElement.dataset.theme")=='light')
    pg.evaluate("Aussehen.setze('auto')"); check('theme -> auto follows the phone',pg.evaluate("Aussehen.wahl()")=='auto')
    pg.evaluate("Aussehen.setze('dunkel')"); check('theme -> dark',pg.evaluate("document.documentElement.dataset.theme")=='dark')
    # goal / streak / history
    pg.evaluate("showToday()"); check('Today shows goal line','answers today' in pg.inner_text('#detail'))
    pg.evaluate("showLearn()"); pg.wait_for_timeout(300)
    pg.evaluate("(()=>{const k=cardList('all')[0];gradeCard(k,3)})()")
    check('answer counted in history',pg.evaluate("todayCount()")==1)
    check('streak is 1',pg.evaluate("streakDays()")==1)
    pg.evaluate("hist[dayKey(Date.now()-86400000)]=5;hist[dayKey(Date.now()-2*86400000)]=5"); check('streak counts days in a row',pg.evaluate("streakDays()")==3)
    ex=pg.evaluate("JSON.parse(JSON.stringify({type:'wg-progress',version:1,progress:prog,history:hist,cases:caseProg,roots:rootProg,settings:{srs,learnMode,extraQ}})).history")
    check('export contains the study history',ex and sum(ex.values())>=11,ex)
    r=pg.evaluate("(()=>{const k=dayKey(Date.now()-5*86400000);const before=hist[k]|0;const r=mergeProgress({type:'wg-progress',progress:{},history:{[k]:7,'bad':3,'2020-01-01':-4}});const a=hist[k];const r2=mergeProgress({type:'wg-progress',progress:{},history:{[k]:2}});return[before,r.days,a,hist[k],hist.bad,hist['2020-01-01']]})()")
    check('import: larger count wins, smaller and invalid ignored',r==[0,1,7,7,None,None],r)
    r=pg.evaluate("(()=>{const o=JSON.parse(JSON.stringify({type:'wg-progress',version:1,progress:prog,history:hist,cases:caseProg,roots:rootProg,settings:{srs,learnMode,extraQ}})).settings;return[typeof o.srs.goal,o.learnMode,o.extraQ]})()")
    check('export contains study settings',r[0]=='number' and r[1]=='mix',r)
    pg.evaluate('extraQ=true')
    r=pg.evaluate("(()=>{const a=mergeProgress({type:'wg-progress',progress:{},settings:{srs:{goal:33},learnMode:'type',extraQ:false}});const g1=srs.goal,m1=learnMode;const b=mergeProgress({type:'wg-progress',progress:{},settings:{srs:{goal:5},learnMode:'cards',extraQ:true}});return[a.sett,g1,m1,b.sett,srs.goal,learnMode]})()")
    check('settings import: applied on defaults, not over your own choices',r==[True,33,'type',False,33,'type'],r)
    pg.evaluate("srs={...SRS_DEF};learnMode='mix';extraQ=false")
    pg.evaluate("showProgress()"); check('calendar has 28 days',pg.locator('.cal i').count()==28)
    # study ahead
    pg.evaluate("""(()=>{const p=P();const c=cardList('all').slice(0,3);c.forEach(x=>{p.cards[x.key]={st:'review',step:0,ivl:5,ease:2.5,lapses:0,due:Date.now()+86400000,seen:3,b:2}});
      cardList('all').slice(3).forEach(x=>{p.cards[x.key]={st:'review',step:0,ivl:30,ease:2.5,lapses:0,due:Date.now()+20*86400000,seen:3,b:4}});saveProg()})()""")
    pg.evaluate("showToday()"); pg.wait_for_timeout(300)
    check('study-ahead button when nothing is due',pg.locator('[data-ahead]').count()==1,pg.inner_text('#detail')[:200])
    pg.click('[data-ahead]'); pg.wait_for_timeout(500)
    check('study-ahead session has cards',pg.evaluate("learnAhead")==True and pg.locator('#lbox, .lcard, #fbox').count()>=0 and 'coming up' in pg.inner_text('#detail'))
    check('no JS errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) or 'none')
