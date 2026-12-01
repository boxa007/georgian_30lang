import sys,json,uuid,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
def run(wid, trigger, timeout=600):
    """Runs a copy of the workflow once (trigger replaced by a webhook); nothing is saved in n8n executions (tokens stay out of logs)."""
    w=req('GET','/api/v1/workflows/'+wid)
    p='tmprun-'+uuid.uuid4().hex[:10]
    nodes=[n for n in w['nodes'] if n['name']!=trigger]
    nodes.append({'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'allEntries','options':{}}})
    conns=dict(w['connections']); conns['W']=conns.pop(trigger)
    t=req('POST','/api/v1/workflows',{'name':'TMP run '+p,'nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','saveDataErrorExecution':'none','saveDataSuccessExecution':'none'}})
    try:
        req('POST',f"/api/v1/workflows/{t['id']}/activate"); time.sleep(1.5)
        for i in range(6):
            try:
                s=time.time()
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+p,data=b'{}',method='POST',headers={'Content-Type':'application/json'}),timeout=timeout) as f: return f.read().decode()[:3000], round(time.time()-s,1)
            except urllib.error.HTTPError as e:
                if e.code==404: time.sleep(2); continue
                return 'ERR %s %s'%(e.code,e.read().decode()[:500]),0
    finally: _rm(t['id'])
