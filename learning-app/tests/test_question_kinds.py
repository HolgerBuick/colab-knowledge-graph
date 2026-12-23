"""True/false and fill-the-gap questions.
Run: python3 tests/test_question_kinds.py"""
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
 "nodes":[{"id":"root","name":"Body","function":"Contains every organ system of the whole organism"},
  {"id":"a","name":"Heart","parent":"root","function":"Pumps oxygenated blood throughout the circulation continuously"},
  {"id":"a1","name":"Atrium","parent":"a","function":"Receives returning venous blood before ventricular filling begins"},
  {"id":"a2","name":"Ventricle","parent":"a","function":"Ejects pressurised blood into the arterial network forcefully"},
  {"id":"b","name":"Lungs","parent":"root","function":"Facilitates diffusion of oxygen across alveolar membranes"},
  {"id":"c","name":"Liver","parent":"root","function":"Synthesises digestive secretions and metabolises circulating toxins"}],"edges":[]}
f=Path(tempfile.mkdtemp())/'g.json'; f.write_text(json.dumps(G))
ev=lambda pg,js:pg.evaluate(js)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.click('[data-wel]'); pg.set_input_files('#file',str(f)); pg.wait_for_function("document.querySelector('#title').textContent==='Heart test'")
    qs=pg.evaluate("(()=>{const o=[];for(let i=0;i<60;i++)questions('a1').forEach(q=>o.push({k:q.kind||'mc',q:q.q,c:q.correct,w:q.w,fx:!!q.fixed}));return o})()")
    kinds={q['k'] for q in qs}
    check('all three kinds are produced',kinds>={'mc','tf','gap'},kinds)
    tf=[q for q in qs if q['k']=='tf']
    check('true/false has fixed order True, False and one wrong option',all(q['fx'] and q['w'] in (['True'],['False']) and q['c'] in ('True','False') for q in tf))
    check('both truth values occur',{q['c'] for q in tf}=={'True','False'})
    # a false function statement must carry another structure's function, with the name swapped
    fs=[q for q in tf if q['c']=='False' and 'Atrium</b>:' in q['q']]
    check('false statement keeps the asked name but not its own function',fs and all('Receives returning venous' not in q['q'] for q in fs),fs[:1])
    ts=[q for q in tf if q['c']=='True' and 'Atrium</b>:' in q['q']]
    check('true statement is the real function',ts and all('Receives returning venous blood' in q['q'] for q in ts))
    gp=[q for q in qs if q['k']=='gap']
    check('gap: blank present, answer removed from the text, 3 distractors',gp and all('_____' in q['q'] and len(q['w'])==3 and q['c'] not in q['w'] for q in gp),gp[:1])
    check('gap: the answer is a word of the real function',all(q['c'] in 'Receives returning venous blood before ventricular filling begins' for q in gp))
    check('gap: distractors are not words of this function',all(w.lower() not in 'receives returning venous blood before ventricular filling begins' for q in gp for w in q['w']))
    # in the learning session
    seen=set()
    for i in range(14):
        pg.evaluate("FUZZ=false;learnMode='quiz';showLearn(false,'',true)"); pg.wait_for_timeout(150)
        st=pg.evaluate("ls&&ls.step?{m:ls.step.mode,k:ls.step.q&&ls.step.q.kind||'mc',o:ls.step.opts}:null")
        if st and st['m']=='q':
            seen.add(st['k'])
            if st['k']=='tf': check('true/false shows True then False',st['o']==['True','False'],st['o'])
            pg.click('[data-lopt="0"]'); pg.wait_for_timeout(50)
            check('answer feedback shown',pg.locator('.fdb').count()==1)
    check('learning session showed more than one question kind',len(seen)>=2,seen)
    # quiz page
    pg.evaluate("showQuiz()"); n=0; qk=set()
    for i in range(40):
        t=pg.inner_text('#qc'); qk.add('tf' if 'True or false' in t else 'gap' if 'fills the gap' in t else 'mc')
        pg.click('.qo >> nth=0'); pg.click('[data-act=next]')
    check('quiz page shows the new kinds too',len(qk)>=2,qk)
    pg.evaluate("openSrs()"); check('settings has the switch, on by default',pg.is_checked('#s_xq'))
    pg.uncheck('#s_xq'); pg.evaluate("document.querySelector('#dSrs [data-save], #dSrs .p')&&0"); pg.evaluate("extraQ=false")
    only=pg.evaluate("(()=>{const k=new Set();for(let i=0;i<30;i++)questions('a1').forEach(q=>k.add(q.kind||'mc'));return [...k]})()")
    check('switched off: only multiple choice',only==['mc'],only)
    check('no script errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
