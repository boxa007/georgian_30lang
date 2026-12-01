import sys,json,uuid,time,urllib.request
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
def run(wid, trigger, keep_err=True):
    w=req('GET','/api/v1/workflows/'+wid)
    p='tmprun-'+uuid.uuid4().hex[:10]
    nodes=[n for n in w['nodes'] if n['name']!=trigger]
    nodes.append({'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
    conns=dict(w['connections']); conns['W']=conns.pop(trigger)
    t=req('POST','/api/v1/workflows',{'name':'TMP sql run '+p,'nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','saveDataErrorExecution':'all'}})
    out=None
    try:
        req('POST',f"/api/v1/workflows/{t['id']}/activate"); time.sleep(1.5)
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+p,data=b'{}',method='POST',headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(r,timeout=600) as f: out=f.read().decode(); break
            except urllib.error.HTTPError as e:
                if e.code==404: time.sleep(2); continue
                out='ERR %s'%e.code
                ex=req('GET',f"/api/v1/executions?workflowId={t['id']}&includeData=true&limit=1")['data']
                if ex:
                    rd=ex[0]['data']['resultData']; out+=' | '+(str(rd.get("error",{}).get("message"))+" || "+json.dumps(rd.get("error",{}),ensure_ascii=False)[-600:])+' | last '+str(rd.get('lastNodeExecuted'))
                break
    finally: _rm(t['id'])
    return out
