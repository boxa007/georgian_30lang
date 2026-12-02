import sys,json
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/cta/v13')
from n8n import req
import nodes
cfg=json.load(open('/home/user/ops/cta/v13/testcopy.json'))
w=req('GET','/api/v1/workflows/QZDeuqqlJUeFhHkZ')
wf={'name':'TMP CTA API v2 test '+cfg['suffix'],'nodes':w['nodes'],'connections':w['connections'],'settings':{'executionOrder':'v1','saveDataSuccessExecution':'all','saveDataErrorExecution':'all'}}
nodes.apply(wf,cfg['suffix'])
for a in sys.argv[1:]:
    if a=='break_llm':
        for n in wf['nodes']:
            if n['name']=='Gen1 AI': n['parameters']['url']='https://api.openai.com/v1/responses-broken-test'
    if a=='slow_llm':
        for n in wf['nodes']:
            if n['name']=='Gen1 AI': n['parameters']['options']['timeout']=300
req('POST',f"/api/v1/workflows/{cfg['id']}/deactivate")
req('PUT',f"/api/v1/workflows/{cfg['id']}",wf)
req('POST',f"/api/v1/workflows/{cfg['id']}/activate")
print('updated',cfg['id'],sys.argv[1:])
