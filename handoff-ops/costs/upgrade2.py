"""Дописывает строки, посчитанные до появления колонок (или после смены точности)."""
import json,sys,uuid,copy
sys.path.insert(0,'/home/user/ops')
from n8n import req
c=json.load(open('costs/wf.json')); w=req('GET',f"/api/v1/workflows/{c['id']}")
N={n['name']:n for n in w['nodes']}
calc=N['Посчитать']['parameters']; j=calc['jsCode']
a="acc.text+=text;"; assert a in j; j=j.replace(a,"delete acc.sig; acc.text+=text;")
a="return [...touched].map("; assert a in j
j=j[:j.index(a)]+"return [{json:{touched:touched.size,unattributed}}];"
calc['jsCode']=j
N['Таблицы']['parameters']['jsCode']="""const st=$getWorkflowStaticData('global'); const rows=st.rows||{};
return [...new Set(Object.keys(rows).map(k=>k.split(':')[0]))].map(table=>({json:{table}}));"""
N['Что записать']['parameters']['jsCode']="""// пишем туда, где есть колонки; строка переписывается, когда изменилась сумма или сами колонки
const st=$getWorkflowStaticData('global'); const dec={};
for(const i of $input.all()){ const f=i.json; if(f.name&&/^cost_(text|image|total)$/.test(f.name)){ (dec[f.table_id]=dec[f.table_id]||{})[f.name]=f.number_decimal_places; } }
const out=[];
for(const [key,r] of Object.entries(st.rows||{})){ const [table,row]=key.split(':'); const d=dec[table]; if(!d||(r.unknown||[]).length) continue;
  const sig=JSON.stringify(Object.entries(d).sort()); if(r.sig===sig) continue;
  const v={cost_text:r.text,cost_image:r.image,cost_total:r.text+r.image}, body={};
  for(const k of Object.keys(d)) if(d[k]>=4) body[k]=v[k].toFixed(d[k]);
  out.push({json:{table,row,key,sig,body}}); if(out.length>=150) break; }
return out;"""
if 'Отметить записанные' not in N:
    m=copy.deepcopy(N['Что записать']); m.update(name='Отметить записанные',id=str(uuid.uuid4()),position=[N['Записать в строку']['position'][0]+220,0])
    w['nodes'].append(m); N[m['name']]=m
N['Отметить записанные']['parameters']={'jsCode':"""const st=$getWorkflowStaticData('global'); const sent=$('Что записать').all().map(i=>i.json); let ok=0;
$input.all().forEach((i,k)=>{ const s=sent[k]; if(!s||!st.rows[s.key]) return; const err=JSON.stringify(i.json.error||'');
  if(i.json.id||err.includes('404')){ st.rows[s.key].sig=s.sig; ok++; } });
return [{json:{written:ok,sent:sent.length}}];"""}
w['connections']['Записать в строку']={'main':[[{'node':'Отметить записанные','type':'main','index':0}]]}
sd=w.get('staticData')
req('PUT',f"/api/v1/workflows/{c['id']}",{'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':{'executionOrder':'v1','timezone':'Europe/Istanbul','saveDataSuccessExecution':'none'}})
a=req('GET',f"/api/v1/workflows/{c['id']}"); s=a.get('staticData') or {}; s=json.loads(s) if isinstance(s,str) else s
print('active',a['active'],'ledger rows kept',len(s.get('global',{}).get('rows',{})))
