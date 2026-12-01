import sys,json,time;sys.path.insert(0,'/home/user/ops')
from n8n import req
import disc_nodes
for ID in sys.argv[1:]:
    w=req('GET','/api/v1/workflows/'+ID); upd=w['updatedAt']
    json.dump(w,open(f'/home/user/ops/backups/{ID}_{int(time.time())}_preredeploy.json','w'),ensure_ascii=False)
    nd={n['name']:n for n in w['nodes']}
    nd['Discussion Input']['parameters']['jsCode']=disc_nodes.INPUT_JS
    nd['Discussion Check']['parameters']['jsCode']=disc_nodes.CHECK_JS
    nd['Assemble Outputs2']['parameters']['jsCode']=disc_nodes.MERGE_JS
    st={k:v for k,v in w['settings'].items() if k in('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
    assert req('GET','/api/v1/workflows/'+ID)['updatedAt']==upd
    r=req('PUT','/api/v1/workflows/'+ID,{'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':st})
    print(ID,r['updatedAt'],r['active'])
