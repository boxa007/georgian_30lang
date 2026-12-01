import json,uuid,urllib.request,urllib.error,sys,time
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
def _rm(wid):
    for m,p in [('POST','/deactivate'),('POST','/archive'),('DELETE','')]:
        try: req(m,f"/api/v1/workflows/{wid}{p}")
        except Exception: pass
def cleanup():
    for w in req('GET','/api/v1/workflows?limit=250').get('data',[]):
        if w['name'].startswith('TMP sql '): _rm(w['id'])
def pg(query, cred=None):
    path='tmpq-'+uuid.uuid4().hex[:16]
    wf={'name':'TMP sql '+path,'nodes':[
      {'parameters':{'httpMethod':'POST','path':path,'responseMode':'lastNode','responseData':'allEntries','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':path},
      {'parameters':{'operation':'executeQuery','query':query,'options':{}},'name':'Q','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[300,0],'credentials':{'postgres':cred or {'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}},'alwaysOutputData':True}],
     'connections':{'W':{'main':[[{'node':'Q','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+path,data=b'{}',method='POST',headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(r,timeout=120) as f: return json.loads(f.read().decode() or '[]')
            except urllib.error.HTTPError as e:
                if e.code==404 and i<5: time.sleep(2); continue
                raise RuntimeError(f'{e.code}: {e.read().decode()[:500]}')
    finally: _rm(w['id'])
def p(q):
    print(json.dumps(pg(q),ensure_ascii=False,default=str)[:3500])

def pgb(query):
    """Read-only query against the Baserow database itself."""
    return pg(query, {'id':'o9SXq90vIASof3Et','name':'Baserow DB (read-only)'})
