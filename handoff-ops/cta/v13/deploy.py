import sys,json,time
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/cta/v13')
from n8n import req
import nodes
WID='QZDeuqqlJUeFhHkZ'; EXPECT='2026-12-02T08:00:52.410Z'
w=req('GET',f'/api/v1/workflows/{WID}')
bk=f'/home/user/ops/backups/{WID}_{int(time.time())}_pre_v2api.json'
json.dump(w,open(bk,'w'),ensure_ascii=False,indent=1); print('backup',bk)
assert w['updatedAt']==EXPECT, ('updatedAt changed!',w['updatedAt'])
n0=len(w['nodes'])
wf={'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':{k:v for k,v in w.get('settings',{}).items() if k in ('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','saveExecutionProgress','timezone','errorWorkflow','callerPolicy','executionTimeout')}}
nodes.apply(wf,'')
paths=[n['parameters']['path'] for n in wf['nodes'] if n['type']=='n8n-nodes-base.webhook']; assert paths==['cta-get','cta-hit','cta-refill'],paths
assert all('test' not in n['parameters'].get('url','') for n in wf['nodes'])
r=req('PUT',f'/api/v1/workflows/{WID}',wf)
try: req('POST',f'/api/v1/workflows/{WID}/activate')
except Exception as e: print('activate:',e)
w2=req('GET',f'/api/v1/workflows/{WID}')
print('updatedAt',w2['updatedAt'],'active',w2['active'],'nodes',n0,'->',len(w2['nodes']))
print('v2 code present:',all('aiBody2' in n['parameters'].get('jsCode','') for n in w2['nodes'] if n['type']=='n8n-nodes-base.code'))
