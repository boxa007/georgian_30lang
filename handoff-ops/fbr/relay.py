import json,uuid,time,urllib.request,urllib.error,sys
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
class Relay:
    def __enter__(self):
        c=json.load(open('/home/user/ops/fbr/auth_cred.json'))
        self.p='tmpr-'+uuid.uuid4().hex[:10]
        wf={'name':'TMP sql relay '+self.p,'nodes':[
         {'parameters':{'httpMethod':'POST','path':self.p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':self.p},
         {'parameters':{'method':'POST','url':'https://kuts.air2.top/webhook/fbr-api','sendHeaders':True,'headerParameters':{'parameters':[{'name':'X-FBR-Key','value':c['api_key']}]},'sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'response':{'response':{'neverError':True}},'timeout':200000}},'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[300,0]}],
         'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none'}}
        self.id=req('POST','/api/v1/workflows',wf)['id']; req('POST',f"/api/v1/workflows/{self.id}/activate"); time.sleep(1.5); return self
    def __call__(self,body,timeout=220):
        for i in range(5):
            try:
                s=time.time()
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+self.p,data=json.dumps(body).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=timeout) as f:
                    return json.loads(f.read() or b'{}'), round(time.time()-s,1)
            except urllib.error.HTTPError as e:
                if e.code==404: time.sleep(2); continue
                return {'http':e.code,'body':e.read().decode()[:300]},0
    def __exit__(self,*a): _rm(self.id)
