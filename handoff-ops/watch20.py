import sys,time,json,re
sys.path.insert(0,'/home/user/ops')
from pgq import pg
from br import br_get
base=int(pg("select coalesce(max(id),0) m from jobs")[0]['m'])
seen={}; t0=time.time(); log=open('/home/user/ops/watch20.log','a')
def L(s): log.write(time.strftime('%H:%M:%S ')+s+'\n'); log.flush()
L(f'start, last job id {base}')
while time.time()-t0<6600:
    try:
        js=pg(f"select id,type,table_id,status,remaining,total_start,read_errors from jobs where id>{base} order by id")
        tabs={j['table_id'] for j in js if j['type'].startswith('4parts-remake')}
        for t in tabs:
            rs=br_get(f'rows/table/{t}/?user_field_names=true&size=200&order_by=-id')['results']
            for x in rs:
                c=x.get('comment-text') or ''
                if 'ЧАСТЬ 3' in c.upper() or 'PARTE 3' in c.upper() or 'PART 3' in c.upper() or 'ČÁST 3' in c.upper() or 'TEIL 3' in c.upper() or 'PARTIE 3' in c.upper() or 'PARTEA 3' in c.upper():
                    k=(t,x['id'])
                    if k not in seen: seen[k]={'status':x.get('status'),'tail':c[-300:],'err':x.get('error')}
        L(f"jobs={[(j['id'],j['type'],j['table_id'],j['status'],j['remaining']) for j in js]} rows_with_block={len(seen)}")
        if len(seen)>=20 and not any(j['status'] in('queued','running','active','incomplete_running') for j in js): break
        if len(seen)>=20: pass
    except Exception as e: L('err '+str(e)[:150])
    time.sleep(240)
json.dump({str(k):v for k,v in seen.items()},open('/home/user/ops/watch20_rows.json','w'),ensure_ascii=False)
L(f'END rows={len(seen)}')
