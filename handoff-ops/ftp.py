import json,uuid,urllib.request,urllib.error,sys,time
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
CRED={'ftp':{'id':'JI1KLFVHxncOoty3','name':'FTP'}}
def ftp_list(path,recursive=False,code=None,timeout=600):
    p='tmpf-'+uuid.uuid4().hex[:16]
    code=code or "return [{json:{items:$input.all().map(i=>({n:i.json.name,t:i.json.type,s:i.json.size,p:i.json.path}))}}];"
    wf={'name':'TMP sql ftp '+p,'nodes':[
      {'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p},
      {'parameters':{'operation':'list','path':path,'recursive':recursive},'name':'F','type':'n8n-nodes-base.ftp','typeVersion':1,'position':[300,0],'credentials':CRED,'alwaysOutputData':True},
      {'parameters':{'jsCode':code},'name':'C','type':'n8n-nodes-base.code','typeVersion':2,'position':[600,0]}],
     'connections':{'W':{'main':[[{'node':'F','type':'main','index':0}]]},'F':{'main':[[{'node':'C','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+p,data=b'{}',method='POST',headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(r,timeout=timeout) as f: return json.loads(f.read().decode())
            except urllib.error.HTTPError as e:
                if e.code==404 and i<5: time.sleep(2); continue
                raise RuntimeError(e.read().decode()[:400])
    finally: _rm(w['id'])
