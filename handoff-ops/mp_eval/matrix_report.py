import sys,json; sys.path.insert(0,'/home/user/ops')
from br_write import br_call
import pgq
jobs=pgq.pg("select id,type,status,params,started_at,finished_at from lego_jobs where params ? 'image_module' and (params->>'limit')='1' and started_at>='2026-12-17T06:50:00Z' and table_id=974 order by id")
cell={}
for j in jobs:
    p=j['params']; key=(j['type'],p.get('image_module'),p.get('image_ratio') or '1:1')
    cl=pgq.pg(f"select c.row_id,c.outcome from lego_claims c join lego_pipelines pp on pp.id=c.pipeline_id where pp.name='{j['type']}' and c.table_id=974 and c.claimed_at>='{j['started_at']}' and c.claimed_at<=coalesce('{j['finished_at'] or '2099-01-01'}', now()) order by c.id")
    rows=[]
    for c in cl:
        x=br_call('GET',f"rows/table/974/{c['row_id']}/?user_field_names=true")['body']
        rows.append((c['row_id'],x.get('status'),bool(x.get('blog_url-1-3')) and bool(x.get('blog_url-4')),bool(x.get('image')),str(x.get('error'))[:60]))
    cell.setdefault(key,[]).append((j['id'],rows))
PIPES=['lego-kw4-crop','lego-kw4-v56std','lego-kw4-luna6std','lego-luna6mp-da','lego-luna6mp-disc','lego-luna6-dofamin-da','lego-luna6-dofamin-disc','lego-2.8-konec-new-da','lego-2.8-konec-new-disc']
COMB=[('crop','1:1'),('crop','4:5'),('remake','1:1'),('remake','4:5'),('textimg','1:1'),('textimg','4:5')]
ok_total=0
print('%-26s'%'связка','  '.join('%-11s'%(a+' '+b) for a,b in COMB))
for p in PIPES:
    line=[]
    for a,b in COMB:
        att=cell.get((p,a,b),[])
        best='—'
        for jid,rows in att:
            for r in rows:
                if r[1]=='DONE' and r[2] and r[3]: best='OK'
                elif best!='OK': best=(str(r[1]) or '·')[:7]+('' if not r[4] or r[4]=='None' else '!')
        if best=='OK': ok_total+=1
        line.append('%-11s'%best)
    print('%-26s'%p,'  '.join(line))
print('OK',ok_total,'из',len(PIPES)*len(COMB))
json.dump({str(k):v for k,v in cell.items()},open('/tmp/matrix_cell.json','w'),ensure_ascii=False,default=str)
