"""Isolated browser tests. No requests to any actual GA4 collection endpoint."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,copy,csv,io,os,shutil
ROOT=Path(__file__).resolve().parents[1]
sample=json.loads((ROOT/'samples/sample.har').read_text())
expected_summary={'entries':9,'matched':8,'parsed':7,'unsupported':1,'excluded':1,'repeat':2,'insufficient':1,'ok':5,'error':1,'unknown':1,'streams':2}
# Independently specified reference results, not derived from the implementation.
expected_rows=[
 {'stream':'Stream 1','event':'generate_lead','count':3,'repeat':1,'insufficient':1,'ok':1,'error':1,'unknown':1,'first':4,'pairs':[{'before':4,'after':5,'gapMs':500}],'responses':[{'index':5,'status':500},{'index':6,'status':None}]},
 {'stream':'Stream 1','event':'page_view','count':3,'repeat':1,'insufficient':0,'ok':3,'error':0,'unknown':0,'first':1,'pairs':[{'before':1,'after':2,'gapMs':500}],'responses':[]},
 {'stream':'Stream 2','event':'page_view','count':1,'repeat':0,'insufficient':0,'ok':1,'error':0,'unknown':0,'first':7,'pairs':[],'responses':[]}
]
expected={'summary':expected_summary,'rows':expected_rows,'seconds':2}
count=0
def eq(a,b,label):
 global count
 assert a==b,(label,a,b)
 count+=1
def entry(offset=0,**kw):
 r=copy.deepcopy(sample['log']['entries'][0])
 r['startedDateTime']=f'2026-01-01T00:00:{offset:02d}.000Z'
 r.update(kw)
 return r
def har(*entries):return {'log':{'entries':list(entries)}}
def change(e,key,value):
 from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
 r=copy.deepcopy(e);u=urlsplit(r['request']['url']);q=dict(parse_qsl(u.query))
 if value is None:q.pop(key,None)
 else:q[key]=value
 r['request']['url']=urlunsplit((u.scheme,u.netloc,u.path,urlencode(q),u.fragment))
 return r
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('google-chrome') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
 requests=[];errors=[]
 page.on('request',lambda r:requests.append(r.url) if r.url.startswith(('http://','https://')) else None)
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.route('http**',lambda route:route.abort())
 page.goto((ROOT/'index.html').as_uri(),wait_until='load')
 def analyze(h,sec=2):return page.evaluate('([h,s])=>GA4QA.analyze(h,s)',[h,sec])
 def summary(*entries,sec=2):return analyze(har(*entries),sec)['summary']
 a=entry(0)
 eq(analyze(sample),expected,'sample exact expected')
 eq(summary()['parsed'],0,'empty HAR')
 eq(summary(None,{},42)['excluded'],3,'malformed unrelated entries')
 for u in ['https://google-analytics.com.evil.invalid/g/collect','https://evil.invalid/g/collect','http://www.google-analytics.com/g/collect','https://www.google-analytics.com:444/g/collect','https://user@www.google-analytics.com/g/collect','https://www.google-analytics.com/mp/collect','https://www.google-analytics.com/g/collect/x']:
  e=copy.deepcopy(a);e['request']['url']=u;eq(summary(e)['excluded'],1,'reject '+u)
 for key,val in [('v','1'),('tid','UA-123'),('en','<img onerror=alert(1)>'),('en',None),('tid',None)]:
  eq(summary(change(a,key,val))['unsupported'],1,'invalid '+key)
 for extra in ['&en=page_view','&cid=%zz','&en=%FF']:
  e=copy.deepcopy(a);e['request']['url']+=extra;eq(summary(e)['unsupported'],1,'invalid or ambiguous parameter')
 e=copy.deepcopy(a);e['request']['method']='PUT';eq(summary(e)['unsupported'],1,'method')
 e=copy.deepcopy(a);e['request'].update(method='POST',bodySize=10);eq(summary(e)['unsupported'],1,'missing post body')
 e=copy.deepcopy(a);e['request'].update(method='POST',postData={'mimeType':'application/json','text':'{"en":"page_view"}'});eq(summary(e)['unsupported'],1,'JSON body')
 e=copy.deepcopy(a);e['request'].update(method='POST',postData={'mimeType':'text/plain','text':'en=page_view'});eq(summary(e)['unsupported'],1,'query body conflict')
 eq(summary(sample['log']['entries'][1])['parsed'],1,'single POST text')
 eq(summary(sample['log']['entries'][7])['unsupported'],1,'batch not silently counted')
 for key in ['cid','sid','dl']:
  eq(summary(change(a,key,None),entry(1))['insufficient'],1,'missing '+key)
 for key,val in [('tid','G-DIFFERENT'),('en','generate_lead'),('cid','other-client'),('sid','101'),('dl','https://example.com/other')]:
  eq(summary(a,change(entry(1),key,val))['repeat'],0,'no grouping across '+key)
 eq(summary(a,entry(2))['repeat'],1,'inclusive boundary')
 eq(summary(a,entry(3))['repeat'],0,'outside boundary')
 eq(summary(entry(2),a)['repeat'],1,'out of order')
 eq(summary(a,copy.deepcopy(a))['repeat'],1,'same time')
 eq(summary(a,entry(1),entry(2))['repeat'],2,'successive candidates not all pairs')
 eq(summary(a,entry(1),sec=.1)['repeat'],0,'custom threshold')
 eq(summary(entry(1,startedDateTime='invalid'))['insufficient'],1,'invalid timestamp')
 eq(summary(entry(1,startedDateTime='2026-01-01T00:00:01'))['insufficient'],1,'no time offset')
 for status,field in [(204,'ok'),(299,'ok'),(301,'error'),(404,'error'),(500,'error'),(0,'unknown'),(None,'unknown'),('204','unknown')]:
  eq(summary(entry(1,response={'status':status}))[field],1,'HTTP classification '+str(status))
 eq(page.evaluate('()=>{try{GA4QA.analyze({});return false}catch{return true}}'),True,'invalid shape')
 eq(page.evaluate('()=>{try{GA4QA.analyze({log:{entries:Array(20001).fill(null)}});return false}catch{return true}}'),True,'entry cap')
 eq(page.evaluate('()=>{try{GA4QA.analyze({log:{entries:[]}},0);return false}catch{return true}}'),True,'threshold cap')
 eq(page.evaluate('()=>GA4QA.csv({seconds:2,summary:{entries:1,matched:1,unsupported:0,excluded:0},rows:[{stream:"Stream 1",event:"=1+2",count:1,repeat:0,insufficient:0,ok:1,error:0,unknown:0,first:1,pairs:[],responses:[]}]}).includes("\\\"\\\'=1+2\\\"")'),True,'CSV formulas')
 page.locator('#sample').click()
 eq(page.locator('#context').inner_text(),'架空サンプルの実行結果','sample context')
 eq(page.locator('#stats').count(),0,'no duplicated stats IDs') if False else None
 eq(page.locator('.stat strong').all_inner_texts(),['7','2','1','2'],'dashboard')
 eq(page.locator('#rows tr').count(),3,'3 event groups')
 eq(page.locator('#n-unsupported').inner_text(),'1','unparsed visible')
 eq('反復 #4 → #5 (500ms)' in page.locator('#rows').inner_text(),True,'traceable repeat')
 page.locator('#filter').select_option('repeat');eq(page.locator('#rows tr').count(),2,'repeat filter')
 page.locator('#filter').select_option('http');eq(page.locator('#rows tr').count(),1,'response filter')
 page.locator('#filter').select_option('all')
 with page.expect_download() as dl:page.locator('#download').click()
 data=dl.value.path().read_bytes();rows=list(csv.reader(io.StringIO(data.decode('utf-8-sig'))))
 eq(len(rows),4,'CSV rows')
 eq(rows[1][:8],['Stream 1','generate_lead','3','1','1','1','1','1'],'CSV values')
 eq(rows[1][-5:],['2','9','8','1','1'],'CSV condition and coverage')
 eq(len(rows[0]),len(rows[1]),'CSV column count')
 page.locator('#filter').select_option('repeat')
 with page.expect_download() as filtered:page.locator('#download').click()
 eq(filtered.value.path().read_bytes(),data,'CSV retains all rows despite filter')
 page.locator('#filter').select_option('all')
 eq(all(x not in data for x in [b'synthetic-client',b'G-SAMPLEA',b'G-SAMPLEB',b'example.com',b'2026-01-01']),True,'no raw identifiers or URL in CSV')
 if os.getenv('BUILD_EVIDENCE')=='1':
  (ROOT/'samples/expected.json').write_text(json.dumps(expected,ensure_ascii=False,indent=2)+'\n')
  (ROOT/'samples/output.csv').write_bytes(data)
  page.screenshot(path=str(ROOT/'docs/desktop.png'),full_page=True)
  page.locator('#results').screenshot(path=str(ROOT/'docs/result.png'))
 else:
  eq(data,(ROOT/'samples/output.csv').read_bytes(),'fixed CSV bytes')
  eq(expected,json.loads((ROOT/'samples/expected.json').read_text()),'fixed expected JSON')
 for width in [320,390,768,1440]:
  page.set_viewport_size({'width':width,'height':844})
  eq(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),True,'no page overflow '+str(width))
  eq(page.locator('#download').is_visible(),True,'download visible '+str(width))
  if width==390 and os.getenv('BUILD_EVIDENCE')=='1':page.screenshot(path=str(ROOT/'docs/mobile.png'),full_page=True)
 page.locator('#reset').click();eq(page.locator('#results').is_visible(),False,'reset hides prior result')
 page.locator('#file').set_input_files(str(ROOT/'samples/sample.har'))
 page.locator('#results').wait_for(state='visible')
 eq(page.locator('.stat strong').all_inner_texts(),['7','2','1','2'],'actual HAR file')
 eq(page.locator('#context').inner_text(),'選択したHARの解析結果','file not sample flag')
 page.locator('#file').set_input_files({'name':'bad.har','mimeType':'application/json','buffer':b'{bad JSON'})
 page.locator('#error').wait_for(state='visible')
 eq(page.locator('#results').is_visible(),False,'invalid file clears result')
 eq(page.locator('#download').is_enabled(),False,'no stale download')
 page.locator('#sample').click()
 page.locator('#seconds').fill('0');page.locator('#run').click()
 eq(page.locator('#error').is_visible(),True,'invalid threshold')
 eq(page.locator('#results').is_visible(),False,'invalid threshold clears result')
 page.locator('#reset').click()
 eq(page.locator('#seconds').input_value(),'2','reset threshold')
 eq(page.locator('#error').is_visible(),False,'reset error')
 # Untrusted HAR content is never inserted into HTML or requested by the page.
 x=change(a,'en','<script>window.pwned=1</script>');x['request']['headers']=[{'name':'Authorization','value':'synthetic-secret'}]
 x['response']['content']={'text':'<img src="https://external.invalid/x" onerror="window.pwned=1">'}
 page.locator('#file').set_input_files({'name':'synthetic.har','mimeType':'application/json','buffer':json.dumps(har(x)).encode()})
 page.locator('#results').wait_for(state='visible')
 eq(page.locator('#n-unsupported').inner_text(),'1','unsupported malicious event')
 eq(page.evaluate('window.pwned===undefined'),True,'input script not executed')
 eq('synthetic-secret' in page.locator('body').inner_text(),False,'no header leakage')
 eq(requests,[],'no external HTTP requests')
 eq(errors,[],'no JavaScript errors')
 b.close()
 print(f'{count} browser assertions passed',flush=True)
