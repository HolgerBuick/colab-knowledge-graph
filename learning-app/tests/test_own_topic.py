"""Own topic with an AI: empty field, topic or document, request, answer, errors, German page. Run: python3 tests/test_own_topic.py"""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
APP=Path(__file__).resolve().parent.parent; errs=[]
def check(name,cond,extra=''):
    print(('PASS ' if cond else 'FAIL ')+name+(' '+str(extra)[:300] if extra!='' else ''))
    if not cond: errs.append(name)
A={'meta':{'title':'Kniegelenk'},'nodes':[{'id':'knee','name':'Knee joint','parent':None,'function':'Largest joint of the body.'},{'id':'men','name':'Meniscus','parent':'knee','synonyms':['Knee cartilage'],'etymology':'Greek','function':'Spreads the load.'},{'id':'acl','name':'Cruciate ligament','parent':'knee','function':'Stops the shin from sliding.'}],'edges':[{'from':'men','to':'acl','name':'Load','function':'Shares the load.'}]}
with sync_playwright() as pw:
    b=pw.chromium.launch(); je=[]
    for page in ('index.html','de.html'):
        cx=b.new_context(viewport={'width':390,'height':800}); pg=cx.new_page(); pg.on('pageerror',lambda e:je.append(str(e)))
        pg.goto((APP/page).as_uri()); pg.wait_for_selector('html[data-ready]'); pg.evaluate("window.__c='';navigator.clipboard.writeText=async t=>{__c=t};0")
        de=page=='de.html'; print('--',page)
        pg.click('[data-tab=m]'); pg.click('#more [data-m=prompt]'); check('the field is empty',pg.input_value('#pt')=='' and pg.input_value('#pans')=='')
        pg.click('#bCopy'); check('nothing is copied without a topic',pg.evaluate("__c")=='' and ('Thema' if de else 'topic') in pg.inner_text('#pNext'),pg.inner_text('#pNext'))
        pg.fill('#pt','Knee "joint"'); pg.select_option('#ps','s'); pg.click('#bCopy'); t=pg.evaluate("__c"); check('request: topic, size, language','the topic "Knee "joint""' in t and 'about 20 nodes' in t and 'in %s.'%('German' if de else 'English') in t and 'undefined' not in t and '<document>' not in t,t[:200])
        pg.click('[data-pk=doc]'); check('document: hint to attach the file',pg.is_visible('#pd') and not pg.is_visible('#pt') and ('Dokument' if de else 'attach') in pg.inner_text('#pNext'))
        pg.click('#bCopy'); t=pg.evaluate("__c"); check('request for an attached file','the attached document' in t and 'Use only what the document says' in t and '<document>' not in t)
        pg.fill('#pd','Lecture 3: the meniscus …'); pg.click('#bCopy'); t=pg.evaluate("__c"); check('pasted text is part of the request','<document>\nLecture 3: the meniscus …\n</document>' in t)
        pg.click('#bMake'); check('no answer: says so',pg.inner_text('#pErr')!=''); full=json.dumps(A)
        pg.fill('#pans','I cannot read the file.'); pg.click('#bMake'); check('no data in the answer: says so',pg.inner_text('#pErr')!='' and pg.is_visible('#dPrompt'))
        pg.fill('#pans',full[:-90]); pg.click('#bMake'); check('answer broken off: says what to do','JSON' in pg.inner_text('#pErr') and pg.evaluate("Object.keys(lib).length")==0,pg.inner_text('#pErr'))
        pg.fill('#pans',json.dumps({**A,'nodes':[{'name':'x'}]})); pg.click('#bMake'); pg.wait_for_function("$('#pErr').textContent"); check('entry without id: message, nothing saved',pg.evaluate("Object.keys(lib).length")==0,pg.inner_text('#pErr'))
        check('dialog fits',pg.evaluate("$('#dPrompt').scrollWidth<=$('#dPrompt').clientWidth+1"))
        pg.fill('#pans','Here you are:\n```json\n'+json.dumps(A,indent=1)+'\n```\nGood luck!'); pg.click('#bMake'); pg.wait_for_function("curTitle==='Kniegelenk'"); pg.wait_for_timeout(500)
        check('topic is there and open',not pg.is_visible('#dPrompt') and pg.is_visible('#tree') and 'Knee joint' in pg.inner_text('#tree') and pg.evaluate("data.nodes.length+data.edges.length")==4); check('cards can be learned',pg.evaluate("deckKeys(curTitle,'all').length")>=3,pg.evaluate("deckKeys(curTitle,'all').length"))
        pg.click('[data-tab=m]'); pg.click('#more [data-m=prompt]'); check('next time all fields are empty again',pg.input_value('#pt')==pg.input_value('#pd')==pg.input_value('#pans')==''); cx.close()
    check('no page errors',not je,je); b.close()
print('FAILED:',errs if errs else 'none')
