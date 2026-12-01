import sys,json,re; sys.path.insert(0,'/home/user/ops')
from n8n import req
import pgq
types=pgq.pg("select id,name,table_id,worker_url,parallel,needs_site,websites_table_id,api_filters,required_fields,known_statuses,busy_statuses,skip_error_contains,claim_status,recover_status,nb,stuck_minutes,max_rows from pipelines order by id")
path2type={}
for t in types:
    p=(t['worker_url'] or '').split('/webhook/')[-1]; path2type.setdefault(p,[]).append(t['name'])
lst=[];cur=None
while True:
    r=req('GET','/api/v1/workflows?limit=100'+('&cursor='+cur if cur else '')); lst+=r['data']; cur=r.get('nextCursor')
    if not cur: break
out={}
for x in lst:
    if not x['active']: continue
    w=req('GET','/api/v1/workflows/'+x['id'])
    for n in w['nodes']:
        if n['type'].endswith('webhook') and n['parameters'].get('path') in path2type:
            p=n['parameters']['path']
            info={'wf':x['id'],'name':w['name'],'updatedAt':w['updatedAt'],'nodes':len(w['nodes']),'types':path2type[p],'path':p}
            for m in w['nodes']:
                if m['name'] in('Textimg Input','Remake Input','Remake Input 4:5'):
                    info[m['name']]={a['name']:a['value'] for a in m['parameters']['assignments']['assignments']}
                if m['type'].endswith('executeWorkflow'):
                    info.setdefault('exec',[]).append((m['name'],(m['parameters'].get('workflowId') or {}).get('value')))
            out.setdefault(p,[]).append(info)
json.dump({'types':types,'workflows':out},open('/home/user/ops/lego/src/prod_types_map.json','w'),ensure_ascii=False,indent=1,default=str)
print(len(types),'типов;',sum(len(v) for v in out.values()),'workflow найдено')
