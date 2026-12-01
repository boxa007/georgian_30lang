import sys,json,copy,uuid,time
sys.path.insert(0,'/home/user/ops')
from n8n import req
from disc_nodes import build_nodes,CONN
SRC='RVlvOaAwXpwhSfdO'
def make(apply=False):
    w=req('GET','/api/v1/workflows/'+SRC)
    json.dump(w,open(f'/home/user/ops/backups/{SRC}_{int(time.time())}_precopy.json','w'),ensure_ascii=False)
    nodes=copy.deepcopy(w['nodes']); conns=copy.deepcopy(w['connections'])
    # webhooks: new unique paths and ids
    for n in nodes:
        if n['type'].endswith('webhook'):
            n['parameters']['path']=n['parameters']['path'].replace('remake-br','remake-disc-br')
            n['webhookId']=str(uuid.uuid4())
    base=[n for n in nodes if n['name']=='Assemble Outputs2'][0]
    x,y=base['position']
    base['name']='Assemble Base'
    # incoming links now target the base
    for k,v in conns.items():
        for out in v.get('main',[]):
            for c in (out or []):
                if c['node']=='Assemble Outputs2': c['node']='Assemble Base'
    old_out=conns.pop('Assemble Outputs2')   # [[Parts Present],[Decide Fail Status]]
    conns['Assemble Base']={'main':[[{'node':'Discussion Input','type':'main','index':0}],old_out['main'][1] if len(old_out['main'])>1 else []]}
    cred={'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}
    new=build_nodes(x,y,cred)
    for n in new:
        n['id']=str(uuid.uuid4())
    nodes+=new
    conns.update(copy.deepcopy(CONN))
    conns['Assemble Outputs2']={'main':[old_out['main'][0],old_out['main'][1] if len(old_out['main'])>1 else []]}
    name=w['name'].replace('REMAKE','REMAKE + DISCUSSION')+' (копия, без призыва «лайк/Да»)'
    st={k:v for k,v in w['settings'].items() if k in('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
    body={'name':name,'nodes':nodes,'connections':conns,'settings':st}
    if not apply:
        print('dry:',name,len(nodes),'nodes'); return body
    r=req('POST','/api/v1/workflows',body); print('created',r['id'],r['name'],'active=',r['active']); return r
if __name__=='__main__':
    make(apply=(len(sys.argv)>1 and sys.argv[1]=='apply'))
