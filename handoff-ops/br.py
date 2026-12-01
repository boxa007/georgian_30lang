import json,uuid,urllib.request,urllib.error,sys,time
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
def br_get(path,timeout=120):
    p='tmpb-'+uuid.uuid4().hex[:16]
    wf={'name':'TMP sql br '+p,'nodes':[
      {'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p},
      {'parameters':{'url':'https://kuts.air2.top:8443/api/database/'+path,'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':60000}},'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[300,0],'credentials':{'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}}],
     'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+p,data=b'{}',method='POST',headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(r,timeout=timeout) as f: return json.loads(f.read().decode())
            except urllib.error.HTTPError as e:
                if e.code==404 and i<5: time.sleep(2); continue
                raise RuntimeError(e.read().decode()[:300])
    finally: _rm(w['id'])
