# OpenRouter через n8n app.profigent.ai (credential 'Boxa' 3MkDZC34JPQxExFG, указано пользователем 13.12). Временный workflow, удаляется после.
import json,uuid,time,urllib.request,urllib.error
B='https://app.profigent.ai'; HDR={'X-N8N-API-KEY':'x','Content-Type':'application/json'}
def rq(m,p,b=None):
    r=urllib.request.Request(B+p,data=json.dumps(b).encode() if b is not None else None,method=m,headers=HDR)
    with urllib.request.urlopen(r,timeout=120) as f: return json.loads(f.read() or b'{}')
def text(r):
    try: return r['choices'][0]['message']['content']
    except Exception: return None
class OR:
    def __enter__(self):
        p='tmpor-'+uuid.uuid4().hex[:12]; self.p=p
        nodes=[{'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
          {'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[200,0],'onError':'continueRegularOutput','retryOnFail':True,'maxTries':2,'waitBetweenTries':5000,
           'parameters':{'method':'POST','url':'https://openrouter.ai/api/v1/chat/completions','authentication':'predefinedCredentialType','nodeCredentialType':'openRouterApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body.req) }}','options':{'timeout':600000}},
           'credentials':{'openRouterApi':{'id':'3MkDZC34JPQxExFG','name':'Boxa'}}}]
        w=rq('POST','/api/v1/workflows',{'name':'TMP or '+p,'nodes':nodes,'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none'}})
        self.id=w['id']; rq('POST',f"/api/v1/workflows/{self.id}/activate"); time.sleep(2); return self
    def __exit__(self,*a):
        try: rq('POST',f"/api/v1/workflows/{self.id}/deactivate")
        except Exception: pass
        try: rq('DELETE',f"/api/v1/workflows/{self.id}")
        except Exception as e: print('не удалён',self.id,e)
    def call(self,body):
        data=json.dumps({'req':body}).encode()
        for i in range(8):
            try:
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+self.p,data=data,method='POST',headers={'Content-Type':'application/json'}),timeout=950) as f: return json.loads(f.read())
            except urllib.error.HTTPError as e:
                if e.code==404 and i<7: time.sleep(2); continue
                return {'error':f'{e.code} '+e.read().decode()[:300]}
            except Exception as e: return {'error':str(e)[:200]}
