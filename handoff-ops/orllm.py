# OpenRouter chat-completions proxy via temp n8n workflow (credential iVU6SMqlHKEnlGDC). Astra banned.
import sys,json,uuid,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
CRED_ID,CRED_NAME='lLLgmqG6J5k2YxoP','Regina OpenRouter account'  # разрешено пользователем 01.12 для теста DeepSeek
class OR:
    def __enter__(self):
        p='tmpor-'+uuid.uuid4().hex[:12]; self.p=p
        nodes=[{'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
          {'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[200,0],'onError':'continueRegularOutput','retryOnFail':True,'maxTries':3,'waitBetweenTries':5000,
           'parameters':{'method':'POST','url':'https://openrouter.ai/api/v1/chat/completions','authentication':'predefinedCredentialType','nodeCredentialType':'openRouterApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body.req) }}','options':{'timeout':900000}},
           'credentials':{'openRouterApi':{'id':CRED_ID,'name':CRED_NAME}}}]
        w=req('POST','/api/v1/workflows',{'name':'TMP or '+p,'nodes':nodes,'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none'}})
        self.id=w['id']; req('POST',f"/api/v1/workflows/{self.id}/activate"); time.sleep(1.5); return self
    def __exit__(self,*a): _rm(self.id)
    def call(self,body):
        if 'astra' in str(body.get('model','')).lower(): raise RuntimeError('Astra запрещена')
        data=json.dumps({'req':body}).encode()
        for i in range(8):
            try:
                s=time.time()
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+self.p,data=data,method='POST',headers={'Content-Type':'application/json'}),timeout=950) as f:
                    r=json.loads(f.read()); r['_t']=round(time.time()-s,1); return r
            except urllib.error.HTTPError as e:
                if e.code==404 and i<7: time.sleep(2); continue
                return {'error':f'{e.code} '+e.read().decode()[:400]}
def text(r):
    try: return r['choices'][0]['message']['content']
    except Exception: return None
