"""Library tests: empty start, import of one or several files, same-title choices (replace with backup, keep both, skip),
invalid files, delete. Run: python3 tests/test_library.py"""
import json, tempfile, datetime
from playwright.sync_api import sync_playwright
from pathlib import Path
URL=(Path(__file__).resolve().parent.parent/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def kv(pg,key): return pg.evaluate('kvGet(%s)'%json.dumps(key))
def ready(pg): pg.wait_for_selector('html[data-ready]')
def ds(title,fn='first'):
    return {"meta":{"title":title},"nodes":[{"id":"a","name":"Alpha","function":fn},{"id":"b","name":"Beta","function":"second","parent":"a"}],
            "edges":[{"id":"e1","from":"a","to":"b","name":"links","function":"x"}]}
tmp=Path(tempfile.mkdtemp(prefix='wglib_'))
def write(name,obj):
    p=tmp/name; p.write_text(obj if isinstance(obj,str) else json.dumps(obj),encoding='utf-8'); return str(p)
def titles(pg): return sorted(pg.evaluate("Object.keys(lib)"))
def wait_title(pg,t): pg.wait_for_function("t=>document.querySelector('#title').textContent===t",arg=t)

with sync_playwright() as pw:
    b=pw.chromium.launch()
    ctx=b.new_context(viewport={'width':390,'height':800},is_mobile=True); pg=ctx.new_page()
    logs=[]; pg.on('pageerror',lambda e:logs.append('pageerror: '+str(e)))
    pg.on('console',lambda m:logs.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
    pg.goto(URL); ready(pg)

    # ---- empty start
    check('starts empty with welcome text and import button',pg.inner_text('#title')=='Study app' and pg.is_visible('[data-wel]') and 'Welcome' in pg.inner_text('#tree'))
    check('nothing saved yet',titles(pg)==[])
    pg.click('[data-tab=l]')
    check('learning without a dataset only explain what to do','Import a dataset first' in pg.inner_text('#toast'),pg.inner_text('#toast'))
    pg.evaluate("MENU.quiz()")
    check('quiz without a dataset only explains what to do','Import a dataset first' in pg.inner_text('#toast') and not pg.query_selector('#qbox'))
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=lib]')
    check('empty library says so and offers import','No datasets yet' in pg.inner_text('#libList') and pg.is_visible('[data-limp]'))
    pg.click('[data-limp]')
    check('import button of the library opens the import dialog',pg.is_visible('#dData') and not pg.is_visible('#dLib'))
    pg.click('#dData [data-close]')
    check('no JS errors (empty start)',not logs,logs)

    # ---- several files at once
    fa,fb=write('a.json',ds('Topic A')),write('b.json',ds('Topic B'))
    pg.click('[data-tab=t]'); pg.click('[data-wel]'); pg.set_input_files('#file',[fa,fb]); wait_title(pg,'Topic A')
    check('both files are in the library',titles(pg)==['Topic A','Topic B'],titles(pg))
    check('the first file is opened and the dialog closed',pg.inner_text('#title')=='Topic A' and not pg.is_visible('#dData'))
    check('both are stored on the device',bool(kv(pg,'g:Topic A')) and bool(kv(pg,'g:Topic B')) and kv(pg,'last')=='Topic A')
    pg.reload(); ready(pg)
    check('after restart the library is still there and Topic A is open',titles(pg)==['Topic A','Topic B'] and pg.inner_text('#title')=='Topic A')

    # ---- same title again
    pg.evaluate("data.nodes[0].function='My own edit';persist()"); kv(pg,'last')
    pg.evaluate("prog['Topic A']={cards:{'n:a':{b:3,due:9999999999999,seen:4}},quiz:{right:1,total:2}};saveProg()"); kv(pg,'last')
    new=write('a_new.json',ds('Topic A','Corrected text'))
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',new)
    pg.wait_for_selector('#dDup',state='visible')
    check('same title asks with three choices',all(pg.is_visible('[data-dup=%s]'%x) for x in ('replace','both','skip')))
    pg.click('[data-dup=skip]'); pg.wait_for_selector('#dDup',state='hidden')
    check('skip changes nothing',titles(pg)==['Topic A','Topic B'] and pg.evaluate("N.a.function")=='My own edit')

    pg.set_input_files('#file',new); pg.wait_for_selector('#dDup',state='visible'); pg.click('[data-dup=both]')
    pg.wait_for_selector('#dData',state='hidden')
    check('keep both adds a second entry under a new name',titles(pg)==['Topic A','Topic A (2)','Topic B'],titles(pg))
    check('and opens it',pg.inner_text('#title')=='Topic A (2)')
    check('the original copy is untouched',pg.evaluate("lib['Topic A'].data.nodes[0].function")=='My own edit')

    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',new)
    pg.wait_for_selector('#dDup',state='visible'); pg.click('[data-dup=replace]'); pg.wait_for_selector('#dData',state='hidden')
    today=datetime.date.today().isoformat(); bt='Topic A (backup %s)'%today
    check('replace keeps a dated backup of the old copy',bt in titles(pg),titles(pg))
    check('backup holds the old edit',pg.evaluate("lib[%s].data.nodes[0].function"%json.dumps(bt))=='My own edit')
    check('backup carries the learning progress',pg.evaluate("(prog[%s]||{cards:{}}).cards['n:a']&&prog[%s].cards['n:a'].seen"%(json.dumps(bt),json.dumps(bt)))==4)
    check('the new text is in Topic A and it is open',pg.evaluate("lib['Topic A'].data.nodes[0].function")=='Corrected text' and pg.inner_text('#title')=='Topic A')
    check('progress of Topic A is kept after replacing',pg.evaluate("prog['Topic A'].cards['n:a'].seen")==4)
    check('backup is stored on the device',bool(kv(pg,'g:'+bt)))
    # replacing again on the same day makes a second backup instead of overwriting the first
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',write('a_new2.json',ds('Topic A','Third text')))
    pg.wait_for_selector('#dDup',state='visible'); pg.click('[data-dup=replace]'); pg.wait_for_selector('#dData',state='hidden')
    check('a second replace the same day does not overwrite the first backup',pg.evaluate("lib[%s].data.nodes[0].function"%json.dumps(bt))=='My own edit' and bt+' (2)' in titles(pg),titles(pg))

    # ---- an invalid file next to a valid one
    bad=write('bad.json','this is not json'); good=write('c.json',ds('Topic C'))
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',[bad,good]); wait_title(pg,'Topic C')
    err=pg.inner_text('#err')
    check('the valid file is imported',bool(kv(pg,'g:Topic C')))
    check('the error names the bad file in plain words','bad.json' in err and 'not valid JSON' in err,err)
    check('the dialog stays open so the message can be read',pg.is_visible('#dData'))
    pg.click('#dData [data-close]')
    structure=write('nostruct.json',{"meta":{"title":"Broken"},"nodes":[{"id":"x"}],"edges":[]})
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',structure); pg.wait_for_function("document.querySelector('#err').textContent.length>0")
    check('a file with a faulty structure is rejected with a message',"needs" in pg.inner_text('#err') and 'Broken' not in titles(pg),pg.inner_text('#err'))
    pg.click('#dData [data-close]')

    # ---- paste import still works
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.fill('#paste','```json\n'+json.dumps(ds('Pasted'))+'\n```'); pg.click('#bLoad'); wait_title(pg,'Pasted')
    check('pasted JSON (even inside code fences) is imported',bool(kv(pg,'g:Pasted')))
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.click('#bLoad')
    check('empty paste field gives a hint instead of an error','Paste JSON first' in pg.inner_text('#err'))
    pg.click('#dData [data-close]')

    # ---- delete
    pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=lib]')
    check('library lists every dataset once',pg.inner_text('#libList').count('Topic B')==1)
    pg.click('[data-ldel="Pasted"]'); pg.click('#askYes')
    check('deleting the open dataset opens another one',pg.inner_text('#title')!='Pasted' and 'Pasted' not in titles(pg) and pg.inner_text('#title')!='Study app',pg.inner_text('#title'))
    check('deleted dataset is gone from the device',kv(pg,'g:Pasted') is None)
    check('learning progress of a deleted dataset is kept',pg.evaluate("'Topic A' in prog"))
    for t in titles(pg):
        if not pg.is_visible('#dLib'): pg.click('[data-tab=m]'); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=lib]')
        pg.click('[data-ldel=%s]'%json.dumps(t)); pg.click('#askYes')
    check('deleting everything returns to the empty start',pg.inner_text('#title')=='Study app' and titles(pg)==[] and pg.is_visible('#dLib'))
    pg.click('#dLib [data-close]')
    check('and the welcome text is back','Welcome' in pg.inner_text('#tree'))
    pg.wait_for_timeout(500); pg.reload(); ready(pg)   # closing a dialog goes back in history; let that settle first
    check('empty after restart too',pg.inner_text('#title')=='Study app' and titles(pg)==[])

    check('no JS errors (library)',not logs,logs)
    b.close()
print('FAILED:',errs if errs else 'none')
