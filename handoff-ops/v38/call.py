"""Вызвать под-workflow через временный webhook и вернуть его выход."""
import json,sys,uuid,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
def call(wid,payload,timeout=900):
    p='tmp38-'+uuid.uuid4().hex[:12]
    nodes=[{'name':'W','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','options':{}}},
     {'name':'In','type':'n8n-nodes-base.code','typeVersion':2,'position':[200,0],'parameters':{'jsCode':'return [{json:$json.body}];'}},
     {'name':'Sub','type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'position':[400,0],'parameters':{'source':'database','workflowId':{'__rl':True,'value':wid,'mode':'id'},'workflowInputs':{'mappingMode':'defineBelow','value':{}},'mode':'once','options':{'waitForSubWorkflow':True}}}]
    w=req('POST','/api/v1/workflows',{'name':'TMP br write '+p,'nodes':nodes,'connections':{'W':{'main':[[{'node':'In','type':'main','index':0}]]},'In':{'main':[[{'node':'Sub','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}})
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate"); time.sleep(2)
        for i in range(20):
            try:
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+p,data=json.dumps(payload).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=timeout) as f:
                    d=json.loads(f.read()); return d[0] if isinstance(d,list) else d
            except urllib.error.HTTPError as e:
                if e.code!=404 or i==19: return {'_http':e.code,'_body':e.read().decode()[:400]}
                time.sleep(3)
    finally: _rm(w['id'])
