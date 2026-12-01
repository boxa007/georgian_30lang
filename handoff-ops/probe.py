import json,uuid,urllib.request,urllib.error,sys,time
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
def fetch(url):
    path='tmpp-'+uuid.uuid4().hex[:16]
    wf={'name':'TMP sql probe '+path,'nodes':[
      {'parameters':{'httpMethod':'POST','path':path,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':path},
      {'parameters':{'url':url,'options':{'timeout':30000,'response':{'response':{'neverError':True,'responseFormat':'text'}}}},'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[300,0]}],
     'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+path,data=b'{}',method='POST',headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(r,timeout=60) as f: return json.loads(f.read().decode()).get('data')
            except urllib.error.HTTPError as e:
                if e.code==404 and i<5: time.sleep(2); continue
                raise
    finally: _rm(w['id'])
