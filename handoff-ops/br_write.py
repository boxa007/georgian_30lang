import json,uuid,urllib.request,urllib.error,sys,time
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
def br_call(method,path,payload=None,timeout=120):
    """Baserow API call via a temporary n8n workflow (token credential injected by n8n). path relative to /api/database/"""
    p='tmpbw-'+uuid.uuid4().hex[:16]
    h={'parameters':{'method':method,'url':'https://kuts.air2.top:8443/api/database/'+path,'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':60000,'response':{'response':{'neverError':True,'fullResponse':True}}}},'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[300,0],'credentials':{'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}}
    if payload is not None:
        h['parameters'].update({'sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body.payload) }}'})
    wf={'name':'TMP br write '+p,'nodes':[
      {'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p},h],
     'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+p,data=json.dumps({'payload':payload}).encode(),method='POST',headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(r,timeout=timeout) as f: return json.loads(f.read().decode())
            except urllib.error.HTTPError as e:
                if e.code==404 and i<5: time.sleep(2); continue
                raise RuntimeError(e.read().decode()[:300])
    finally: _rm(w['id'])
