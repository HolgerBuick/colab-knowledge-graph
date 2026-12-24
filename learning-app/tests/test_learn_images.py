"""Pictures in the learning part: flashcard back, 'which structure is shown' question, quiz and learn session.
Run: python3 tests/test_learn_images.py"""
import json, tempfile
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def ready(pg): pg.wait_for_selector('html[data-ready]'); pg.evaluate('extraQ=false')
PNG="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
nodes=[{"id":"r","name":"Root","function":"top"}]+[{"id":"n%d"%i,"name":"Part %d"%i,"parent":"r","function":"does thing %d"%i,"images":[{"url":PNG,"caption":"SECRETCAPTION%d"%i,"credit":"x"}] if i<3 else []} for i in range(8)]
g={"meta":{"title":"Pics"},"nodes":nodes,"edges":[{"id":"e0","from":"n0","to":"n1","name":"link","function":"carries","images":[{"url":PNG,"caption":"c","credit":"x"}]}]}
f=Path(tempfile.mkdtemp(prefix='wgimg_'))/'p.json'; f.write_text(json.dumps(g),encoding='utf-8')
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); ready(pg)
    pg.click('[data-wel]'); pg.set_input_files('#file',[str(f)]); pg.wait_for_function("document.querySelector('#title').textContent==='Pics'")
    qs=pg.evaluate("questions('n0')")
    iq=[q for q in qs if q['img']]
    check('a structure with a picture gets an image question',len(iq)==1 and 'Which structure is shown' in iq[0]['q'] and iq[0]['correct']=='Part 0',iq)
    check('the caption is not leaked into the question','SECRETCAPTION' not in iq[0]['q'])
    check('a structure without a picture gets none',not any(q['img'] for q in pg.evaluate("questions('n5')")))
    check('card back shows the picture',pg.evaluate("cardBack({kind:'n',id:'n0',key:'n:n0'})").count('data-img')==1 and pg.evaluate("cardBack({kind:'e',id:'e0',key:'e:e0'})").count('data-img')==1)
    # learn session: new card shows picture on the back
    pg.click('[data-tab=l]'); pg.click('[data-pg=learn]'); pg.wait_for_selector('#lbox .fc')
    for _ in range(30):
        if pg.evaluate("ls.queue[0].id")=='n0' or pg.evaluate("ls.queue.length")==0: break
        pg.click('[data-act=lflip]'); pg.click('[data-lrate="4"]')
    pg.evaluate("ls.queue=ls.queue.filter(c=>c.key==='n:n0');ls.step=null;drawLearn()")
    pg.click('[data-act=lflip]'); pg.wait_for_selector('#lbox figure img')
    pg.wait_for_function("document.querySelector('#lbox figure img')&&document.querySelector('#lbox figure img').getAttribute('src')")
    check('flashcard in the learn session shows the picture',pg.evaluate("document.querySelector('#lbox figure img').getAttribute('src')").startswith('data:'))
    # review question with a picture
    pg.evaluate("P().cards['n:n0']=normCard({st:'review',ivl:5,ease:2.5,due:0,seen:3,b:2,step:0,lapses:0});Math.random=()=>0.1;startLearn()")
    pg.wait_for_selector('#lbox .fc')
    pg.evaluate("ls.queue=ls.queue.filter(c=>c.key==='n:n0');ls.step=null;drawLearn()")
    check('review question shows the picture',pg.locator('#lbox .qfig img').count()==1 and 'Which structure is shown' in pg.inner_text('#lbox'))
    # picture-first flashcard: picture and question on the front, name on the back
    pg.evaluate("Math.random=()=>0.1;showCards()"); 
    pg.evaluate("cs.queue=cs.queue.filter(c=>c.key==='n:n0').map(markImgFront);cs.shown=false;drawCard()")
    fr=pg.inner_text('#fbox .fc'); check('picture-first card: front shows picture and asks which structure, name hidden',pg.locator('#fbox .fc figure img').count()==1 and 'Which structure is this?' in fr and 'Part 0' not in fr,fr)
    pg.click('[data-act=cflip]'); bk=pg.inner_text('#fbox .fc')
    check('back reveals the name and keeps one picture',('Part 0' in bk) and pg.locator('#fbox .fc figure img').count()==1,bk)
    pg.evaluate("Math.random=()=>0.9;showCards();cs.queue=cs.queue.filter(c=>c.key==='n:n0');cs.queue.forEach(markImgFront);drawCard()")
    check('otherwise the name is on the front',pg.locator('#fbox .fc figure img').count()==0 and 'Part 0' in pg.inner_text('#fbox .fc'))
    pg.evaluate("Math.random=()=>0.01")
    # quiz renders picture
    pg.evaluate("quizScope='node';selId='n0';showQuiz()")
    ok=False
    for _ in range(40):
        if pg.locator('#qc .qfig img').count(): ok=True;break
        pg.click('[data-act=next]')
    check('quiz can show a picture question',ok)
    check('no script errors',not je,je)
    b.close()
print('FAILED:',errs if errs else 'none')
