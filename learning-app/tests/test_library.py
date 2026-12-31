"""Library tests: empty start, import of one or several files, same title (put together, nothing asked), quick change of topic,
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
    check('starts empty with welcome text and import button',pg.inner_text('#title')=='Flashcards' and pg.is_visible('[data-wel]') and 'Welcome' in pg.inner_text('#tree'))
    check('nothing saved yet',titles(pg)==[])
    pg.click('[data-tab=l]')
    check('learning without a dataset only explain what to do','Import a dataset first' in pg.inner_text('#toast'),pg.inner_text('#toast'))
    pg.evaluate("MENU.quiz()")
    check('quiz without a dataset only explains what to do','Import a dataset first' in pg.inner_text('#toast') and not pg.query_selector('#qbox'))
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=cat]')
    check('empty library says so and offers import','Nothing here yet' in pg.inner_text('#libList') and pg.is_visible('[data-limp]'))
    pg.click('[data-limp]')
    check('import button of the library opens the import dialog',pg.is_visible('#dData') and not pg.is_visible('#dCat'))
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
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',new)
    pg.wait_for_selector('#dData',state='hidden')
    check('same title: nothing asked, the new text is there, no copy',titles(pg)==['Topic A','Topic B'] and pg.evaluate("N.a.function")=='Corrected text' and pg.inner_text('#title')=='Topic A',titles(pg))
    check('the message says so','updated' in pg.inner_text('#toast'),pg.inner_text('#toast'))
    check('progress is kept',pg.evaluate("prog['Topic A'].cards['n:a'].seen")==4)
    imp=lambda f:(pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"),pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"),pg.click('#more [data-m=data]'),pg.set_input_files('#file',f),pg.wait_for_selector('#dData',state='hidden'),pg.wait_for_timeout(500))
    imp(new); check('the same file again changes nothing','up to date' in pg.inner_text('#toast') and pg.evaluate("lib['Topic A'].old.data.nodes[0].function")=='My own edit',pg.inner_text('#toast'))
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.click('#more [data-m=cat]'); pg.click('[data-lundo="Topic A"]'); pg.click('#askYes'); pg.wait_for_function("N.a.function==='My own edit'")
    check('one step back brings the own text back',True); pg.click('#dCat [data-close]'); pg.wait_for_timeout(500)
    pg.evaluate("data.nodes[0].note='my note';data.nodes.push({id:'own1',name:'Own entry',parent:null,etymology:'',function:'x',note:'',images:[]});persist()"); kv(pg,'last'); imp(new)
    check('own note and own entry stay when the file comes again',pg.evaluate("[N.a.note,!!N.own1,N.a.function]")==['my note',True,'Corrected text'])
    other=ds('Topic A','Something else'); other['nodes']=[dict(n,id='z'+n['id'],name='Z '+n['name'],parent=n.get('parent') and 'z'+n['parent']) for n in other['nodes']]; other['edges']=[]
    fo=write('other.json',other); imp(fo)
    check('another topic with the same name gets a number, the first is untouched',titles(pg)==['Topic A','Topic A (2)','Topic B'] and pg.evaluate("lib['Topic A'].data.nodes[0].function")=='Corrected text',titles(pg))
    imp(fo); check('importing that one again does not make a third',titles(pg)==['Topic A','Topic A (2)','Topic B'],titles(pg))
    # own texts of a catalog topic win over the untouched original in a file, a text changed in the file wins, and the catalog can go on updating
    r=pg.evaluate("""async()=>{const mk=(a,b)=>({meta:{title:'Cat',language:'English'},nodes:[{id:'a',name:'A',function:a},{id:'b',name:'B',function:b}],edges:[]});
      await addDataset(mk('orig a','orig b'),'sha1');lib.Cat.data.nodes[0].function='mine';const h={};await addDataset(mk('orig a','from file'),undefined,h);
      const x=lib.Cat,r=[h.st,...x.data.nodes.map(n=>n.function),x.src.sha];const k={keep:true};await addDataset(mk('backup a','backup b'),undefined,k);return [...r,...lib.Cat.data.nodes.map(n=>n.function)]}""")
    check('file and own texts are put together, a backup never overwrites own texts',r==['upd','mine','from file','sha1','mine','from file'],r); pg.evaluate("async()=>{delete lib.Cat;await kvDel('g:Cat')}")

    # ---- the name above the outline is the quick change of topic
    pg.click('[data-tab=o]'); pg.click('#title'); pg.wait_for_selector('#dTop[open]')
    check('tap on the name: a short list, the open one marked',pg.locator('#dTop [data-lload]').count()==3 and pg.inner_text('#dTop .on').strip().endswith('Topic A (2)') and pg.locator('#dTop [data-ldel]').count()==0)
    pg.click('#dTop [data-lload="Topic B"]'); wait_title(pg,'Topic B'); pg.wait_for_timeout(500)
    check('one tap changes the topic and stays in the outline',pg.evaluate("curView.k")=='o' and not pg.is_visible('#dTop') and pg.is_visible('#tree'))
    pg.click('#title'); pg.mouse.click(200,30); pg.wait_for_timeout(500); check('a tap beside the list closes it',not pg.is_visible('#dTop') and pg.inner_text('#title')=='Topic B')
    pg.click('#title'); pg.go_back(); pg.wait_for_timeout(500); check('the back button closes it',not pg.is_visible('#dTop') and pg.evaluate("curView.k")=='o')
    pg.click('#title'); pg.click('#dTop [data-lcat]'); pg.wait_for_timeout(600); check('the last line leads to the page with all topics',pg.is_visible('#dCat') and not pg.is_visible('#dTop')); pg.click('#dCat [data-close]'); pg.wait_for_timeout(500)

    # ---- an invalid file next to a valid one
    bad=write('bad.json','this is not json'); good=write('c.json',ds('Topic C'))
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',[bad,good]); wait_title(pg,'Topic C')
    err=pg.inner_text('#err')
    check('the valid file is imported',bool(kv(pg,'g:Topic C')))
    check('the error names the bad file in plain words','bad.json' in err and 'not valid JSON' in err,err)
    check('the dialog stays open so the message can be read',pg.is_visible('#dData'))
    pg.click('#dData [data-close]')
    structure=write('nostruct.json',{"meta":{"title":"Broken"},"nodes":[{"id":"x"}],"edges":[]})
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.set_input_files('#file',structure); pg.wait_for_function("document.querySelector('#err').textContent.length>0")
    check('a file with a faulty structure is rejected with a message',"needs" in pg.inner_text('#err') and 'Broken' not in titles(pg),pg.inner_text('#err'))
    pg.click('#dData [data-close]')

    # ---- paste import still works
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.fill('#paste','```json\n'+json.dumps(ds('Pasted'))+'\n```'); pg.click('#bLoad'); wait_title(pg,'Pasted')
    check('pasted JSON (even inside code fences) is imported',bool(kv(pg,'g:Pasted')))
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=data]'); pg.click('#bLoad')
    check('empty paste field gives a hint instead of an error','Paste JSON first' in pg.inner_text('#err'))
    pg.click('#dData [data-close]')

    # ---- delete
    pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=cat]')
    check('library lists every dataset once',pg.inner_text('#libList').count('Topic B')==1)
    pg.click('[data-ldel="Pasted"]'); pg.click('#askYes')
    check('deleting the open dataset opens another one',pg.inner_text('#title')!='Pasted' and 'Pasted' not in titles(pg) and pg.inner_text('#title')!='Flashcards',pg.inner_text('#title'))
    check('deleted dataset is gone from the device',kv(pg,'g:Pasted') is None)
    check('learning progress of a deleted dataset is kept',pg.evaluate("'Topic A' in prog"))
    for t in titles(pg):
        if not pg.is_visible('#dCat'): pg.evaluate("document.querySelector('#app.more')||document.querySelector('.hb-mehr').click()"); pg.evaluate("document.querySelectorAll('#more details').forEach(d=>d.open=true)"); pg.click('#more [data-m=cat]')
        pg.click('[data-ldel=%s]'%json.dumps(t)); pg.click('#askYes')
    check('deleting everything returns to the empty start',pg.inner_text('#title')=='Flashcards' and titles(pg)==[] and pg.is_visible('#dCat'))
    pg.click('#dCat [data-close]')
    check('and the welcome text is back','Welcome' in pg.inner_text('#tree'))
    pg.wait_for_timeout(500); pg.reload(); ready(pg)   # closing a dialog goes back in history; let that settle first
    check('empty after restart too',pg.inner_text('#title')=='Flashcards' and titles(pg)==[])

    check('no JS errors (library)',not logs,logs)
    b.close()
print('FAILED:',errs if errs else 'none')
