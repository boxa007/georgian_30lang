import sys,json,time,urllib.request
sys.path.insert(0,'/home/user/ops')
import br_write
from n8n import B
w=json.load(open('/tmp/lunac_tmp.json'))
did=int(sys.argv[1])
t=br_write.br_call('GET',f'rows/table/975/{did}/?user_field_names=true')['body']['text-orig']
s=time.time()
try:
    r=urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+w['path'],data=json.dumps({'donor':t}).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=880)
    raw=r.read().decode(); d=json.loads(raw)
except Exception as e:
    print('ERR',type(e).__name__,str(e)[:300]); sys.exit(1)
open(f'/home/user/ops/exp34/funnel/n8nCtmp_{did}.json','w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False,indent=1))
print(did,round(time.time()-s),'s HTTP; n8n seconds',d.get('seconds'),'$',d.get('cost_usd'),d.get('lengths'),d.get('issues'),d.get('patches_applied'),d.get('first_person_per_1000'))
print(d.get('headline'))
open(f'/home/user/ops/exp34/funnel/n8nCtmp_{did}.txt','w',encoding='utf-8').write(d['headline']+'\n\n'+'\n\n'.join(f'=== ЧАСТЬ {i} ===\n\n'+d[f'part{i}'] for i in range(1,5)))
