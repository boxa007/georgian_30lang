import sys,json,urllib.request,time; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
from n8n import B
w=WF('LEGO · tmp baserow cred test')
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-0000000000f2','parameters':{'httpMethod':'POST','path':'lego-tmp-baserow','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add({'name':'BR read','type':'n8n-nodes-base.baserow','typeVersion':1,'alwaysOutputData':True,'onError':'continueRegularOutput',
  'parameters':{'operation':'getAll','databaseId':'1','tableId':'123','returnAll':False,'limit':1,'additionalOptions':{}},'credentials':{'baserowApi':{'id':'pDsheeXjwaYzpACp','name':'Baserow account'}}})
w.link('Webhook','BR read')
ids=json.load(open('std_ids.json'))
r=req('POST','/api/v1/workflows',w.json()); wid=r['id']
try:
    
    try: req('POST','/api/v1/workflows/%s/activate'%wid)
    except urllib.error.HTTPError as e: print('ACT',e.read().decode()[:500]); raise SystemExit
    time.sleep(2)
    q=urllib.request.Request(B+'/webhook/lego-tmp-baserow',data=b'{}',headers={'Content-Type':'application/json'},method='POST')
    try: x=json.loads(urllib.request.urlopen(q,timeout=60).read())
    except urllib.error.HTTPError as e: x={'http':e.code,'b':e.read().decode()[:300]}
    print(json.dumps(x,ensure_ascii=False)[:300])
    ex=req('GET','/api/v1/executions?workflowId=%s&limit=1'%wid)['data']
    if ex:
        d=req('GET','/api/v1/executions/%s?includeData=true'%ex[0]['id'])['data']['resultData']
        for k,v in d['runData'].items():
            e=v[0].get('error'); print(k,json.dumps(e,ensure_ascii=False)[:700] if e else 'ok '+json.dumps(v[0]['data']['main'][0][:1],ensure_ascii=False)[:300])
finally:
    req('POST','/api/v1/workflows/%s/deactivate'%wid)
    try: req('DELETE','/api/v1/workflows/%s'%wid); print('tmp deleted')
    except Exception as e: print('delete failed',e)
