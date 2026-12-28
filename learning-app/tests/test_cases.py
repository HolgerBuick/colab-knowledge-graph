"""Cases: content checks, loading with "Get all", solving, order of events, repetition, study list, links, backup.
Run: python3 tests/test_cases.py"""
import functools, http.server, json, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
C=json.loads((APP.parent/'buecher/zugaben/beispiele-patientenfaelle-en.json').read_text(encoding='utf-8'))['cases']
IDS={}
for f in (APP.parent/'buecher').glob('*.json'):
    d=json.loads(f.read_text(encoding='utf-8'))
    if 'nodes' in d: IDS[d['meta']['title']]={n['id'] for n in d['nodes']}
refs=[(c['id'],r) for c in C for r in [x for q in c['qs'] for x in q['refs']]+[s[0] for s in c['chain']]]
check('every named structure exists',not [x for x in refs if x[1][1] not in IDS.get(x[1][0],())])
check('every dataset except one or two appears',len({r[0] for _,r in refs})>=11,len({r[0] for _,r in refs}))
long=sum(len(q['o'][0][0])>max(len(o[0]) for o in q['o'][1:]) for c in C for q in c['qs']); n=sum(len(c['qs']) for c in C); check('length does not give the answer away',long<=n*.4,(long,n))
check('index knows the current cases',json.loads((APP.parent/'buecher/index.json').read_text())['examples'][0]['count']==len(C))
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(APP.parent))); threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/learning-app/index.html'%srv.server_address[1]
with sync_playwright() as pw:
    b=pw.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':800},service_workers='block'); pg=ctx.new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e))); ev=pg.evaluate; txt=lambda:pg.inner_text('#detail')
    def boot(): pg.goto(URL); pg.wait_for_selector('html[data-ready]'); ev("extraQ=false;FUZZ=false")
    boot(); pg.click('[data-getall]'); pg.wait_for_function("Object.keys(lib).length===14&&!getting",timeout=60000); pg.wait_for_timeout(300)
    check('cases come with the datasets, Today offers one',ev("allCases().length")==len(C) and pg.locator('#caseBox [data-case]').count()==1)
    check('Today: datasets not started take one line',pg.locator('.deck.slim').count()==13 and pg.locator('.deck:not(.slim)').count()==1)
    was=ev("curTitle"); ev("(()=>{const d=P();d.day={k:new Date(dayStart()).toDateString(),n:20,r:0,xn:0};showToday()})()"); check('daily limit: they say so and offer more',pg.locator('.deck.slim [data-more]').count()==13 and 'Daily limit reached' in pg.inner_text('.deck.slim >> nth=0'))
    pg.locator('.deck.slim [data-more]').first.click(); check('more new cards start a round there',ev("curTitle")!=was and ev("ls&&ls.queue.length")>0,ev("[curTitle,curView.k]")); ev("t=>{delete prog[curTitle];switchTo(t);delete P().day;showToday()}",was)
    pg.click('#caseBox [data-act=cases]'); check('list of all cases, the long rest folded away',pg.locator('.cgo[data-case]').count()==len(C) and pg.locator('#detail details.crest').count()==1 and pg.locator('.cgo[data-case]:visible').count()==8); check('one tap to the next case',pg.locator('#detail .row [data-case]').count()==1); pg.click('#detail details.crest summary')
    def solve(cid,wrong=(),miss=0):
        c=next(x for x in C if x['id']==cid)
        if pg.locator('[data-csus]').count(): pg.click('[data-csus="0"]')
        for k in range(len(c['qs'])):
            pg.click(f'#cq{k} [data-cpick="{1 if k in wrong else 0}"]'); pg.click('[data-act=casenext]')
        for _ in range(miss): pg.click(f'[data-cord="{len(c["chain"])-1}"]')
        for i in range(len(c['chain'])-1): pg.click(f'[data-cord="{i}"]')
        return c
    day=ev("todayCount()"); pg.click('.cgo[data-case=infarct]'); check('story, examinations and suspicion first, no question yet','breastbone' in txt() and pg.locator('[data-cex]').count()==3 and pg.locator('[data-csus]').count()==4 and pg.locator('[id^=cq]').count()==0)
    pg.click('[data-cex="0"]'); check('an examination shows its finding','Troponin is raised' in txt() and pg.locator('[data-cex]').count()==2); pg.click('[data-csus="1"]'); check('the suspicion is kept, not judged yet; first question follows','Heartburn' in txt() and '✗' not in pg.inner_text('#cex') and pg.locator('[id^=cq]').count()==1)
    pg.click('#cq0 [data-cpick="2"]'); check('a wrong choice is explained, and so is the right one',C[1]['qs'][0]['o'][2][1] in txt() and C[1]['qs'][0]['o'][0][1] in txt())
    pg.locator('#cq0 [data-xgo]').first.click(); check('structure opens in its dataset',ev("curView.k")=='n' and ev("curTitle")=='Human Cardiovascular System'); check('and names the case',pg.locator('#ncases [data-case=infarct]').count()==1)
    pg.go_back(); pg.wait_for_timeout(300); check('back continues the case',ev("curView.k")=='c' and ev("cr.qs[0].pick")==2)
    pg.click('[data-act=casenext]'); pg.click('#cq1 [data-cpick="0"]'); pg.click('[data-act=casenext]'); pg.click('#cq2 [data-cpick="0"]'); pg.click('[data-act=casenext]')
    pg.click('[data-cord="3"]'); check('too early is refused','something else happens before' in txt() and ev("cr.k")==0)
    for i in range(4): pg.click(f'[data-cord="{i}"]')
    check('result: one question wrong, one slip in the order forgiven','3 of 4 right' in txt() and ev("caseProg.infarct.ivl")==3); check('the diagnosis is told at the end, next to the suspicion','Heart attack' in pg.inner_text('#cdx') and 'You suspected: Heartburn' in pg.inner_text('#cdx')); w=pg.locator('#cwhy .exr'); check('why the other suspicions do not fit, the own one first',w.count()==3 and 'Heartburn (your suspicion)' in w.first.inner_text() and 'troponin' in w.first.inner_text() and pg.locator('#cwhy [data-xgo]').count()==sum(x[1] is not None for x in C[1]['why'])); check('answers count for the daily goal',ev("todayCount()")==day+4)
    pg.click('[data-act=casestudy]'); check('missed structures go to the study list',ev("(prog['Human Cardiovascular System'].study||{ids:[]}).ids.length")==2)
    pg.click('[data-act=caseagain]'); check('again starts fresh',pg.locator('[id^=cq]').count()==0 and pg.locator('[data-cex]').count()==3); solve('infarct'); check('solved without a mistake: later repetition','without a mistake' in txt() and ev("caseProg.infarct.ivl")==14)
    ev("showCase('infarct',true)"); solve('infarct'); check('repeating early does not lengthen the interval',ev("caseProg.infarct.ivl")==14)
    ev("caseProg.infarct.due=Date.now()-1;showToday()"); check('Today offers the due one first','Time to repeat' in pg.inner_text('#caseBox') and 'breastbone' in pg.inner_text('#caseBox'))
    pg.click('#caseBox [data-case]'); solve('infarct'); check('repeated on time: longer interval',ev("caseProg.infarct.ivl")==45)
    ev("showCase('asthma',true)"); solve('asthma',miss=3); check('guessing the order costs the point','3 of 4 right' in txt() and '3 wrong taps' in txt())
    ev("(async()=>{for(const c of allCases()){showCase(c.id,true);caseSus(0);for(const q of c.qs){casePick(0);caseNext()}for(let i=0;i<c.chain.length-1;i++)caseOrder(i);if(cr.r!==cr.of)throw new Error(c.id)}})()"); check('every case can be solved',ev("Object.keys(caseProg).length")==len(C)); ev("showToday()"); check('nothing to do: no box on Today',pg.locator('#caseBox').count()==0)
    bk=ev("backupText()"); ev("kvGet('last')"); boot(); check('results stay after a restart',ev("Object.keys(caseProg).length")==len(C) and ev("allCases().length")==len(C))
    r=ev("t=>{caseProg={};mergeProgress(JSON.parse(t));return Object.keys(caseProg).length}",bk); check('backup carries the results',r==len(C))
    ev("showCases()"); check('done cases show their diagnosis','(Heart attack)' in txt()); pg.select_option('#csys','Human Skeletal System'); n=pg.locator('.cgo[data-case]').count(); check('cases of one system',0<n<len(C) and n==sum('Human Skeletal System' in c['systems'] for c in C),n); pg.select_option('#csys','')
    import re; nm=[m.group(1) for c in C for m in [re.search(r'((?:(?:Mrs|Mr|Ms) )?[A-Z]\w+), \d',c['story'])] if m]
    G=json.loads((APP.parent/'buecher/zugaben/beispiele-patientenfaelle-de.json').read_text(encoding='utf-8'))['cases']; check('every case: three examinations, four suspicions, diagnosis, both languages',all(len(c['ex'])==3 and len({c['dx'][0],*c['sus']})==4 and c['dx'][1] and len(c['why'])==3 and all(len(x[0])>15 for x in c['why']) for c in C+G)); check('no name of a patient twice',len(nm)==len(set(nm)),[x for x in set(nm) if nm.count(x)>1])
    ev("cr=null;showCase('stroke')"); check('no page overflow',ev("document.documentElement.scrollWidth")<=390)
    ev("async()=>{caseSets={};showCases()}"); pg.click('[data-act=caseget]'); pg.wait_for_function("document.querySelectorAll('.cgo[data-case]').length>0"); check('can be fetched on the page itself',pg.locator('.cgo[data-case]').count()==len(C))
    check('no JS errors',not je,je[:3]); b.close()
print('FAILED:',errs or 'none')
raise SystemExit(1 if errs else 0)
