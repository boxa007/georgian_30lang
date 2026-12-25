"""Много запросов в Baserow одним временным workflow (токен подставляет n8n). reqs: [{m,path,body}]"""
import json,sys,uuid,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
def many(reqs):
    p='tmpmany-'+uuid.uuid4().hex[:12]
    cred={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
    def http(name,method,x,extra):
        pr={'method':method,'url':'={{ $json.url }}','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':60000,'batching':{'batch':{'batchSize':3,'batchInterval':300}},'response':{'response':{'neverError':True,'fullResponse':True}}}}
        pr.update(extra); return {'name':name,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x,0],'parameters':pr,'credentials':cred}
    method=reqs[0]['m']
    nodes=[{'name':'W','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','options':{}}},
      {'name':'L','type':'n8n-nodes-base.code','typeVersion':2,'position':[200,0],'parameters':{'jsCode':'return $json.body.r.map(x=>({json:x}));'}},
      http('H',method,400,{'sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}'} if method!='GET' else {}),
      {'name':'S','type':'n8n-nodes-base.code','typeVersion':2,'position':[600,0],'parameters':{'jsCode':"return [{json:{out:$input.all().map(i=>({s:i.json.statusCode,b:i.json.body}))}}];"}}]
    con={a:{'main':[[{'node':b,'type':'main','index':0}]]} for a,b in (('W','L'),('L','H'),('H','S'))}
    w=req('POST','/api/v1/workflows',{'name':'TMP br write '+p,'nodes':nodes,'connections':con,'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none'}})
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate"); time.sleep(3)
        payload={'r':[{'url':'https://kuts.air2.top:8443/api/database/'+x['path'],'body':x.get('body')} for x in reqs]}
        for i in range(30):
            try:
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+p,data=json.dumps(payload).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=480) as f:
                    d=json.loads(f.read()); d=d[0] if isinstance(d,list) else d
                    return d['out']
            except urllib.error.HTTPError as e:
                if e.code!=404 or i==29: raise
                time.sleep(3)
    finally: _rm(w['id'])
