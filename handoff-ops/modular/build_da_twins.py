# «Да»-двойники: для каждого места, где призыв «лайк/Да» заменили на споры, — копия «Да»-версии (из бэкапов до замены) + 4:5-варианты.
# Только НОВЫЕ workflow и НОВЫЕ строки pipelines; существующие типы/workflow не меняются. Запуск: python3 build_da_twins.py [apply]
import sys,json,copy,uuid,time,os,subprocess
sys.path.insert(0,'/home/user/ops')
from n8n import req
import pgq
ST=('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')
IDS45=json.load(open('/home/user/ops/img45_ids.json'))
SUBS={'bQbyxWxM7H6BSYww','rpZ96MZIhca6Q96a'}
BK='/home/user/ops/backups/'
OUT='/home/user/ops/modular/da_ids.json'
# имя нового типа, источник (файл бэкапа или id живого workflow), образец строки pipelines (disc-тип), 4:5?
TW=[
 ('4parts-textimg-da',   BK+'SJRXQ8StMsm7xHuQ_1795798540_predisc.json', 6,  False),
 ('article-remake-da',   BK+'PMtkf1sN3kWDg35F_1795798544_predisc.json', 7,  False),
 ('article-textimg-da',  BK+'SCmk4Z2avk9fxc2B_1795798547_predisc.json', 8,  False),
 ('4parts-remake-da-4x5',   'RVlvOaAwXpwhSfdO',                          13, True),
 ('4parts-textimg-da-4x5',  BK+'SJRXQ8StMsm7xHuQ_1795798540_predisc.json', 17, True),
 ('article-remake-da-4x5',  BK+'PMtkf1sN3kWDg35F_1795798544_predisc.json', 12, True),
 ('article-textimg-da-4x5', BK+'SCmk4Z2avk9fxc2B_1795798547_predisc.json', 15, True),
]
def load(src): return json.load(open(src)) if src.endswith('.json') else req('GET','/api/v1/workflows/'+src)
def mutate(w,is45):
    w=copy.deepcopy(w)
    for n in w['nodes']:
        n['id']=str(uuid.uuid4())
        if n['type'].endswith('webhook'):
            p=n['parameters']['path']; assert p.endswith('-br'),p
            n['parameters']['path']=p[:-3]+('-da-4x5-br' if is45 else '-da-br'); n['webhookId']=str(uuid.uuid4())
        elif 'webhookId' in n: n['webhookId']=str(uuid.uuid4())
        if is45 and n['type'].endswith('executeWorkflow') and isinstance(n['parameters'].get('workflowId'),dict):
            v=n['parameters']['workflowId'].get('value')
            if v in SUBS: n['parameters']['workflowId']={'__rl':True,'value':IDS45[v],'mode':'id'}
        if n['type'].endswith('.code') and 'jsCode' in n['parameters']:
            open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
            r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,(n['name'],r.stderr)
    names={n['name'] for n in w['nodes']}
    assert 'Select CTA Variant1' in names and not any(x.startswith('Discussion') for x in names), 'не «Да»-версия'
    return w
def main(apply):
    ids=json.load(open(OUT)) if os.path.exists(OUT) else {}
    # 4parts-remake-da: готовый «Да»-workflow RVlvOaAwXpwhSfdO, копия не нужна (проверим, что он активен и «Да»)
    r=req('GET','/api/v1/workflows/RVlvOaAwXpwhSfdO'); assert r['active'] and 'Select CTA Variant1' in {n['name'] for n in r['nodes']}
    print('4parts-remake-da -> RVlvOaAwXpwhSfdO (как есть, active, sync hook get-post-4parts-sync-remake-br)')
    plan=[]
    for tname,src,tmpl,is45 in TW:
        w=mutate(load(src),is45); hooks=[n['parameters']['path'] for n in w['nodes'] if n['type'].endswith('webhook')]
        nm=(('КАРТИНКИ 4:5 · ' if is45 else '')+'ДА · '+w['name'].replace('КАРТИНКИ 4:5 · ',''))[:120]
        print(tname,'|',len(w['nodes']),'nodes |',hooks,'|',nm); plan.append((tname,w,nm,tmpl,hooks))
    if not apply: print('dry-run, ничего не создано'); return
    for tname,w,nm,tmpl,hooks in plan:
        if tname in ids: print('уже создан',tname,ids[tname]); continue
        body={'name':nm,'nodes':w['nodes'],'connections':w['connections'],'settings':{k:v for k,v in w['settings'].items() if k in ST}}
        c=req('POST','/api/v1/workflows',body); req('POST',f"/api/v1/workflows/{c['id']}/activate"); ids[tname]=c['id']
        json.dump(ids,open(OUT,'w'),indent=1); print('создан',tname,c['id'])
    # pipelines: новые строки по образцу соответствующих disc-типов
    P={'4parts-remake-da':(5,'get-post-4parts-sync-remake-br')}
    for tname,w,nm,tmpl,hooks in plan: P[tname]=(tmpl,[h for h in hooks if '-sync-' in h][0])
    for tname,(tmpl,hook) in P.items():
        if [r for r in pgq.pg(f"select name from pipelines where name='{tname}'") if r.get('name')]: print('строка есть',tname); continue
        pgq.pg(f"""insert into pipelines (name,client,table_id,worker_url,parallel,max_rows,stuck_minutes,needs_site,websites_table_id,api_filters,required_fields,known_statuses,busy_statuses,skip_error_contains,claim_status,note,nb,recover_status)
 select '{tname}',client,table_id,'https://kuts.air2.top/webhook/{hook}',parallel,max_rows,stuck_minutes,needs_site,websites_table_id,api_filters,required_fields,known_statuses,busy_statuses,skip_error_contains,claim_status,'«Да»-вариант (лайк и «Да»), восстановлен 01.12 по образцу типа id={tmpl}',nb,recover_status from pipelines where id={tmpl}""")
        print('pipelines +',tname,'->',hook)
if __name__=='__main__': main(len(sys.argv)>1 and sys.argv[1]=='apply')
