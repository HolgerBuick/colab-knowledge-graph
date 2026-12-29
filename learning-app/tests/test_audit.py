"""Faults found in the review of the whole app: redraw of a game after leaving it, renamed connections and updates,
offline pictures of every dataset, dataset names in the search.
Run: python3 tests/test_audit.py"""
import json, tempfile
from finder import find, FIELD, LIST, HIT
from playwright.sync_api import sync_playwright
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
URL=(ROOT/'index.html').as_uri()
errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra) if extra!='' else ''))
    if not cond: errs.append(name)
def node(i,name,fn,parent=None,**kw): return dict(id=i,name=name,parent=parent,function=fn,etymology='',**kw)
def ds(title,prefix,img,label=None):
    meta={'title':title}
    if label: meta['label']=label
    return {'meta':meta,'nodes':[node('r',prefix+' root','Top of the tree for everything here'),
        node('a',prefix+' alpha','Lets light in at the front of the thing','r',images=[{'url':img}]),
        node('b',prefix+' beta','Carries signals onwards towards the middle','r'),
        node('c',prefix+' gamma','Relays what arrives to the outer layer','r'),
        node('d',prefix+' delta','Processes what finally arrives at the end','r')],
      'edges':[{'id':'e1','from':'a','to':'b','name':'first way','function':'x'},{'id':'e2','from':'b','to':'c','name':'second way','function':'x'},{'id':'e3','from':'c','to':'d','name':'third way','function':'x'}]}
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.route('https://**',lambda r:r.abort())
    pg.goto(URL); pg.wait_for_selector('html[data-ready]')
    d=Path(tempfile.mkdtemp())
    (d/'one.json').write_text(json.dumps(ds('One','Uno','https://example.org/one.jpg')))
    (d/'two.json').write_text(json.dumps(ds('Two','Due','https://example.org/two.jpg','Zweiter Satz')))
    pg.click('[data-wel]'); pg.set_input_files('#file',[str(d/'one.json'),str(d/'two.json')])
    pg.wait_for_function("Object.keys(lib).length===2 && curTitle==='One'")

    # a game must not come back over another page
    pg.click('[data-tab=l]'); pg.click('[data-pg=start-match]'); pg.wait_for_selector('[data-pg=m]')
    ids=pg.evaluate('pg_.ids')
    pg.click('[data-side=l][data-id=%s]'%ids[0]); pg.click('[data-side=r][data-id=%s]'%ids[1])
    pg.evaluate('showMore()'); pg.click('[data-tab=t]'); pg.wait_for_timeout(700)
    check('a wrong pair and leaving at once: the game does not take the new page back',pg.locator('[data-pg=m]').count()==0 and pg.inner_text('#detail h2')=='Today')
    pg.click('[data-tab=l]'); pg.click('[data-pg=start-path]'); pg.wait_for_selector('[data-pg=p]')
    wrong=pg.evaluate('pg_.order.find(i=>i!==pg_.ch[0])'); pg.click('[data-pg=p][data-id=%s]'%wrong)
    pg.evaluate("switchTo('Two');showToday()"); pg.wait_for_timeout(700)
    check('the same after changing the dataset, without an error',pg.locator('[data-pg=p]').count()==0 and not je,je)
    pg.evaluate("switchTo('One');showToday()")

    # the search names other datasets as they are shown
    t=find(pg,'Due alpha')
    check('search: a hit elsewhere names the dataset by its shown name','Zweiter Satz' in t and 'in dataset Two' not in t,t)

    # offline pictures from the menu: every dataset
    got=pg.evaluate("""async()=>{const l=[];cacheImage=async u=>{l.push(u)};await prefetchImages(true);return l.sort()}""")
    check('“Offline images” saves the pictures of all datasets',got==['https://example.org/one.jpg','https://example.org/two.jpg'],got)

    # a connection renamed in a dataset whose connections are recognised by their English name
    r=pg.evaluate("""()=>{const old={meta:{title:'T',language:'Deutsch'},nodes:[],edges:[{id:'e1',from:'a',to:'b',name:'Sehnerv',en:'optic nerve',etymology:'',function:'leitet'}]},
      base=baseOf(old),neu=clone(old);const mine=clone(old);mine.edges[0].name='Mein Name';mine.edges[0].renamed=true;
      const de=mergeUpdate(mine,base,neu).data.edges;
      const en=mergeUpdate(mine,base,{meta:{title:'T',language:'English'},nodes:[],edges:[{id:'e1',from:'a',to:'b',name:'optic nerve',etymology:'',function:'conducts'}]}).data.edges;
      const back=mergeUpdate({meta:mine.meta,nodes:[],edges:en},baseOf({nodes:[],edges:[{from:'a',to:'b',name:'optic nerve',etymology:'',function:'conducts'}]}),neu).data.edges;
      return [de.map(e=>e.name),en.map(e=>e.name),back.map(e=>e.name)]}""")
    check('an own name of a connection stays through updates and a change of language',r==[['Mein Name']]*3,r)
    check('editing marks the own name',pg.evaluate("""()=>{data.edges[0].en='first way';index();showEdge('e1');editEdge(E.e1);$('#f_name').value='Own way';saveEdge();return E.e1.renamed===true&&E.e1.name==='Own way'}"""))
    check('no errors',not je,je)
    b.close()
print('FAILED:',errs or 'none')
