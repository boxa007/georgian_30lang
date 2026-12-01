import json,uuid,time,urllib.request,urllib.error,sys
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
CRED={'sshPrivateKey':{'id':'TMOWWqrcetg6ELmE','name':'Postiz server SSH'}}
def sh(cmd,timeout=180):
    """Run a command on the Postiz server via n8n SSH node (temporary workflow, data not saved)."""
    p='tmps-'+uuid.uuid4().hex[:12]
    wf={'name':'TMP sql ssh '+p,'nodes':[
     {'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p},
     {'parameters':{'authentication':'privateKey','command':cmd,'cwd':'/'},'name':'S','type':'n8n-nodes-base.ssh','typeVersion':1,'position':[300,0],'credentials':CRED,'onError':'continueRegularOutput'}],
     'connections':{'W':{'main':[[{'node':'S','type':'main','index':0}]]}},'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate"); time.sleep(1.5)
        for i in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+p,data=b'{}',method='POST',headers={'Content-Type':'application/json'}),timeout=timeout) as f:
                    r=json.loads(f.read().decode() or '{}')
                    return (r.get('stdout') or '')+('\n[stderr] '+r['stderr'] if r.get('stderr') else '')+('\n[error] '+str(r['error'])[:300] if r.get('error') else '')
            except urllib.error.HTTPError as e:
                if e.code==404: time.sleep(2); continue
                return f'HTTP {e.code} {e.read().decode()[:300]}'
    finally: _rm(w['id'])
if __name__=='__main__': print(sh(sys.argv[1]))
