import sys,json,urllib.request,time; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
from n8n import B
CAND=[('reasoning',{'reasoning':{'effort':'low'}}),('reasoning',{'reasoningOptions':{'effort':'low'}}),('reasoning',{'values':{'effort':'low'}}),
      ('reasoningEffort','low'),('effort','low'),('reasoning',{'reasoning':{'effort':'low','summary':'auto'}})]
ids=json.load(open('std_ids.json'))
for opt,val in CAND:
    w=WF('LEGO · tmp reasoning test')
    w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-0000000000f1','parameters':{'httpMethod':'POST','path':'lego-tmp-reasoning','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
    n=openai('AI','gpt-5.6-luna','Answer briefly.','Say ok.',max_tokens=500,err='continueRegularOutput',tries=1)
    n['parameters']['options'][opt]=val
    w.add(n); w.link('Webhook','AI')
    body=w.json()
    if 'tmp_reasoning' in ids:
        req('POST','/api/v1/workflows/%s/deactivate'%ids['tmp_reasoning']); r=req('PUT','/api/v1/workflows/'+ids['tmp_reasoning'],body)
    else:
        r=req('POST','/api/v1/workflows',body); ids['tmp_reasoning']=r['id']; json.dump(ids,open('std_ids.json','w'),indent=1)
    req('POST','/api/v1/workflows/%s/activate'%ids['tmp_reasoning']); time.sleep(2)
    rq=urllib.request.Request(B+'/webhook/lego-tmp-reasoning',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
    try: x=json.loads(urllib.request.urlopen(rq,timeout=60).read())
    except Exception as e: x={'http':str(e)[:100]}
    print(opt,json.dumps(val),'->',x.get('error') or x.get('reasoning'))
