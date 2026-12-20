import sys,json,uuid,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
class GEM:
    def __enter__(self):
        p='tmpgem-'+uuid.uuid4().hex[:12]; self.p=p
        nodes=[{'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
          {'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[200,0],'onError':'continueRegularOutput','retryOnFail':True,'maxTries':4,'waitBetweenTries':8000,
           'parameters':{'method':'={{ $json.body.method }}','url':'={{ $json.body.url }}','authentication':'predefinedCredentialType','nodeCredentialType':'googlePalmApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body.req) }}','options':{'timeout':600000}},
           'credentials':{'googlePalmApi':{'id':'tObhf0ILa2CLvUIB','name':'AND Gemini'}}}]
        w=req('POST','/api/v1/workflows',{'name':'TMP gem '+p,'nodes':nodes,'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none'}})
        self.id=w['id']; req('POST',f"/api/v1/workflows/{self.id}/activate"); time.sleep(1.5); return self
    def __exit__(self,*a): _rm(self.id)
    def call(self,url,body=None,method='POST'):
        data=json.dumps({'url':url,'method':method,'req':body or {}}).encode()
        for i in range(8):
            try:
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+self.p,data=data,method='POST',headers={'Content-Type':'application/json'}),timeout=700) as f:
                    return json.loads(f.read())
            except urllib.error.HTTPError as e:
                if e.code==404 and i<7: time.sleep(2); continue
                return {'error':f'{e.code} '+e.read().decode()[:400]}
