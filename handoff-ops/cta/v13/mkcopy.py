import sys,json,uuid
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/cta/v13')
from n8n import req
import nodes
w=req('GET','/api/v1/workflows/QZDeuqqlJUeFhHkZ')
suf='-test-'+uuid.uuid4().hex[:8]
wf={'name':'TMP CTA API v2 test '+suf,'nodes':w['nodes'],'connections':w['connections'],'settings':{'executionOrder':'v1','saveDataSuccessExecution':'all','saveDataErrorExecution':'all'}}
nodes.apply(wf,suf)
c=req('POST','/api/v1/workflows',wf)
req('POST',f"/api/v1/workflows/{c['id']}/activate")
json.dump({'id':c['id'],'suffix':suf},open('/home/user/ops/cta/v13/testcopy.json','w'))
print(c['id'],suf)
