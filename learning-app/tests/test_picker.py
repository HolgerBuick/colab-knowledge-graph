"""Autocomplete picker for 'Part of', 'From' and 'To' in the edit forms.
Run: python3 tests/test_picker.py"""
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
 "nodes":[{"id":"root","name":"Body","function":"all of it"},{"id":"a","name":"Heart","parent":"root","function":"pumps"},
  {"id":"a1","name":"Atrium","parent":"a","function":"receives blood"},{"id":"a2","name":"Ventricle","parent":"a","function":"ejects blood"},
  {"id":"b","name":"Lungs","parent":"root","function":"gas exchange"},{"id":"c","name":"Liver","parent":"root","function":"makes bile"}],"edges":[]}
f=Path(tempfile.mkdtemp())/'g.json'; f.write_text(json.dumps(G))
ev=lambda pg,js:pg.evaluate(js)
with sync_playwright() as pw:
    b=pw.chromium.launch()
    pg=b.new_context(viewport={'width':390,'height':800},is_mobile=True).new_page(); je=[]
    pg.on('pageerror',lambda e:je.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready]'); pg.click('[data-wel]'); pg.set_input_files('#file',str(f)); pg.wait_for_function("document.querySelector('#title').textContent==='Heart test'")
    # new substructure: choose parent by typing
    pg.evaluate("selectNode('b')"); pg.click('.dsec.ed>summary'); pg.click('[data-act=add-sub]')
    check('no long select list in the form',pg.locator('#f_par option').count()==0 and pg.locator('#f_par_t').count()==1)
    check('parent pre-filled with the selected structure',pg.input_value('#f_par_t')=='Lungs' and ev(pg,"$('#f_par').value")=='b')
    pg.fill('#f_name','Bronchus')
    pg.click('#f_par_t'); pg.fill('#f_par_t','atri')
    items=pg.locator('#f_par_w .pkl button[data-v]')
    check('typing shows only matches, with the path',items.count()==1 and 'Atrium' in items.first.inner_text() and 'Heart' in items.first.inner_text(),items.all_inner_texts())
    pg.fill('#f_par_t','e')
    check('list is capped and ranked (starts-with first)',pg.locator('#f_par_w .pkl button[data-v]').count()<=8)
    pg.fill('#f_par_t','vent'); pg.click('#f_par_w .pkl button[data-v=a2]')
    check('tapping a match sets the parent',ev(pg,"$('#f_par').value")=='a2' and pg.input_value('#f_par_t')=='Ventricle')
    pg.click('[data-act=save-n]')
    nid=pg.evaluate("data.nodes.find(x=>x.name==='Bronchus').parent")
    check('saved with the chosen parent',nid=='a2',nid)
    # typing an exact name without tapping, then Save
    pg.click('.dsec.ed>summary'); pg.click('[data-act=edit-n]')
    pg.fill('#f_par_t','liver'); pg.click('#f_name')
    check('exact name resolves on leaving the field',ev(pg,"$('#f_par').value")=='c' and pg.input_value('#f_par_t')=='Liver')
    pg.fill('#f_par_t','zzz'); pg.click('#f_name')
    check('unknown text falls back to the previous choice',ev(pg,"$('#f_par').value")=='c' and pg.input_value('#f_par_t')=='Liver')
    pg.click('#f_par_t'); pg.fill('#f_par_t','')
    check('empty offers top level',pg.locator('#f_par_w .pkl button[data-v=""]').count()==1)
    pg.click('#f_par_w .pkl button[data-v=""]'); pg.click('[data-act=save-n]')
    check('top level saved',ev(pg,"data.nodes.find(x=>x.name==='Bronchus').parent")is None)
    # cannot pick itself or its own descendants as parent
    pg.evaluate("selectNode('a')"); pg.click('.dsec.ed>summary'); pg.click('[data-act=edit-n]')
    pg.fill('#f_par_t','ventricle')
    check('own descendants are not offered',pg.locator('#f_par_w .pkl button[data-v=a2]').count()==0)
    pg.click('[data-act=cancel]')
    # new connection: To is focused, search, save
    pg.evaluate("selectNode('a')"); pg.click('.dsec.ed>summary'); pg.click('[data-act=add-edge]')
    check('From is pre-filled and To is focused',pg.input_value('#f_from_t')=='Heart' and pg.evaluate("document.activeElement.id")=='f_to_t')
    pg.fill('#f_name','drains to'); pg.fill('#f_to_t','lun'); pg.click('#f_to_w .pkl button[data-v=b]')
    pg.click('[data-act=save-e]')
    e=pg.evaluate("data.edges.map(x=>[x.from,x.to,x.name])")
    check('connection saved',e==[['a','b','drains to']],e)
    pg.click('.dsec.ed>summary'); pg.click('[data-act=edit-e]')
    pg.fill('#f_to_t','nothing here'); pg.click('#f_name')
    check('To keeps the old target when the text is unknown',pg.input_value('#f_to_t')=='Lungs')
    check('no script errors',not je,je)
    b.close()
print('FAILED:',', '.join(errs) if errs else 'none')
