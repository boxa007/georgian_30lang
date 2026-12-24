"""Создаёт workflow «Расходы на статьи»: читает выполнения n8n, суммирует по строке статьи (включая упавшие запуски), пишет cost_* в Baserow."""
import json,sys,uuid
sys.path.insert(0,'/home/user/ops')
from n8n import req
ids=json.load(open('/tmp/fb/sel.json'))
SINCE='2026-12-24T00:00:00'
API='https://kuts.air2.top/api/v1'
BR='https://kuts.air2.top:8443/api/database'
N8N={'httpHeaderAuth':{'id':'eXcDPTM3y8361IFP','name':'n8n API (self)'}}
TOK={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
nodes=[];con={};x=[0]
def add(name,typ,ver,params,cred=None,**kw):
    n={'name':name,'type':'n8n-nodes-base.'+typ,'typeVersion':ver,'position':[x[0],0],'parameters':params,'id':str(uuid.uuid4())};x[0]+=220
    if cred:n['credentials']=cred
    n.update(kw);nodes.append(n);return name
def link(a,b): con.setdefault(a,{'main':[[]]})['main'][0].append({'node':b,'type':'main','index':0})
def code(name,js,**kw): return add(name,'code',2,{'jsCode':js},**kw)
def http(name,url,cred,extra=None,**kw):
    p={'url':url,'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':90000,'batching':{'batch':{'batchSize':2,'batchInterval':500}}}}
    if extra:p.update(extra)
    kw.setdefault('onError','continueRegularOutput');kw.setdefault('retryOnFail',True)
    return add(name,'httpRequest',4.2,p,cred,**kw)
path='cost-run-'+uuid.uuid4().hex[:10]
add('Раз в 10 минут','scheduleTrigger',1.2,{'rule':{'interval':[{'field':'minutes','minutesInterval':10}]}})
add('Ручной запуск','webhook',2,{'httpMethod':'POST','path':path,'options':{}},webhookId=path)
code('Пайплайны',f'return {json.dumps(ids)}.map(id=>({{json:{{id}}}}));')
link('Раз в 10 минут','Пайплайны');link('Ручной запуск','Пайплайны')
http('Список запусков','='+API+'/executions?workflowId={{ $json.id }}&limit=30',N8N);link('Пайплайны','Список запусков')
code('Новые запуски',f'''const st=$getWorkflowStaticData('global'); st.done=st.done||{{}};
const all=$input.all().flatMap(i=>i.json.data||[]);
const fresh=all.filter(e=>e.stoppedAt && e.startedAt>='{SINCE}' && !st.done[e.id] && !['running','waiting','new'].includes(e.status));
fresh.sort((a,b)=>a.startedAt<b.startedAt?-1:1);
return fresh.slice(0,10).map(e=>({{json:{{id:String(e.id),status:e.status}}}}));''');link('Список запусков','Новые запуски')
http('Запуск с данными','='+API+'/executions/{{ $json.id }}?includeData=true',N8N);link('Новые запуски','Запуск с данными')
code('Этапы и подзапуски','''const want=$('Новые запуски').all().map(i=>i.json.id); const out=[];
$input.all().forEach((it,k)=>{ const e=it.json; const rd=e.data?.resultData?.runData; const id=String(e.id||want[k]); if(!e.data) return;
  out.push({json:{parent:id,id}});
  for(const runs of Object.values(rd||{})) for(const r of runs){ const s=r.metadata?.subExecution; if(s) out.push({json:{parent:id,id:String(s.executionId)}}); }
});
return out;''');link('Запуск с данными','Этапы и подзапуски')
http('Данные этапов','='+API+'/executions/{{ $json.id }}?includeData=true',N8N);link('Этапы и подзапуски','Данные этапов')
code('Посчитать',r'''// $ за 1 млн токенов: вход, из кэша, запись в кэш, выход
const LLM={'gpt-5.6-luna':[0.20,0.02,0.25,1.20],'gpt-6-luna':[0.10,0.01,0.125,0.50],'gpt-6-sol':[2,0.2,2.5,10],'gpt-6.1-sol':[2,0.1,2.5,10]};
// $ за картинку
const IMG={'openai/gpt-image-2.5-flare':{low:0.012,medium:0.047,high:0.128,xhigh:0.25,max:0.5,auto:0.25},'xai/grok-imagine-image':0.02,'qwen/qwen-image-2512':0.02,'qwen/qwen-image-edit-2511':0.03};
const st=$getWorkflowStaticData('global'); st.done=st.done||{}; st.rows=st.rows||{};
const map=$('Этапы и подзапуски').all().map(i=>i.json);
const groups={};
$input.all().forEach((it,k)=>{ const m=map[k]; (groups[m.parent]=groups[m.parent]||[]).push({own:m.id===m.parent,e:it.json}); });
const touched=new Set(); let unattributed=0;
for(const [parent,list] of Object.entries(groups)){
  if(list.some(x=>!x.e.data)) continue; // не все данные получены: повторим в следующий раз
  let table,row; const main=list.find(x=>x.own).e;
  for(const runs of Object.values(main.data.resultData.runData||{})){
    const j=runs[0]?.data?.main?.[0]?.[0]?.json; const q=j&&(j.query&&j.query.row?j.query:(j.body&&j.body.row?j.body:j));
    if(q&&q.tableId&&q.row){table=String(q.tableId);row=String(q.row);break;}
  }
  const llm={},img={};
  for(const {e} of list) for(const runs of Object.values(e.data.resultData.runData||{})) for(const r of runs)
    for(const outs of Object.values(r.data||{})) for(const o of outs) for(const item of (o||[])){
      const j=item?.json||{}; const b=(j.body&&typeof j.body==='object')?j.body:j;
      if(!b.id||!b.model) continue;
      if(b.usage&&b.usage.input_tokens!==undefined) llm[b.id]=b;
      else if(b.metrics&&b.status==='succeeded') img[b.id]=b;
    }
  let text=0,image=0; const unknown=[];
  for(const b of Object.values(llm)){
    const key=LLM[b.model]?b.model:Object.keys(LLM).find(n=>b.model.startsWith(n+'-2'));
    if(!key){unknown.push(b.model);continue;}
    const [pi,pc,pw,po]=LLM[key], u=b.usage, d=u.input_tokens_details||{}, c=d.cached_tokens||0, w=d.cache_write_tokens||0;
    text+=((u.input_tokens-c-w)*pi+c*pc+w*pw+u.output_tokens*po)/1e6;
  }
  for(const b of Object.values(img)){
    const m=b.metrics; let p=IMG[b.model];
    if(b.model==='black-forest-labs/flux-2-klein-4b'){
      if(m.image_output_megapixel_count===undefined){unknown.push(b.model+' без мегапикселей');continue;}
      image+=((m.image_input_megapixel_count||0)+m.image_output_megapixel_count)*0.001; continue;
    }
    if(p&&typeof p==='object') p=p[m.model_variant];
    if(p===undefined){unknown.push(b.model+'/'+(m.model_variant||''));continue;}
    image+=p*(m.image_output_count||1);
  }
  st.done[parent]=Date.now();
  if(!table){ if(text||image) unattributed++; continue; }
  if(!text&&!image&&!unknown.length) continue;
  const key=table+':'+row, acc=st.rows[key]||(st.rows[key]={text:0,image:0,runs:0,unknown:[]});
  acc.text+=text; acc.image+=image; acc.runs++; acc.unknown=[...new Set([...acc.unknown,...unknown])]; touched.add(key);
}
for(const [id,t] of Object.entries(st.done)) if(Date.now()-t>30*864e5) delete st.done[id];
return [...touched].map(k=>{const [table,row]=k.split(':'); return {json:{table,row,...st.rows[k],unattributed}};});''');link('Данные этапов','Посчитать')
code('Таблицы','''return [...new Set($input.all().map(i=>i.json.table))].map(table=>({json:{table}}));''');link('Посчитать','Таблицы')
http('Поля таблицы','='+BR+'/fields/table/{{ $json.table }}/',TOK);link('Таблицы','Поля таблицы')
code('Что записать','''// пишем только туда, где есть колонки; с неизвестной ценой сумму не пишем
const tables=$('Таблицы').all().map(i=>i.json.table); const dec={};
const raw=$input.all().map(i=>i.json);
// n8n разворачивает массив ответа в элементы: берём table_id из самого поля
for(const f of raw){ if(f.name&&/^cost_(text|image|total)$/.test(f.name)){ (dec[f.table_id]=dec[f.table_id]||{})[f.name]=f.number_decimal_places; } }
const out=[];
for(const i of $('Посчитать').all()){ const r=i.json, d=dec[r.table]; if(!d||r.unknown.length) continue;
  const v={cost_text:r.text,cost_image:r.image,cost_total:r.text+r.image}, body={};
  for(const k of Object.keys(d)) body[k]=v[k].toFixed(d[k]);
  out.push({json:{table:r.table,row:r.row,body,runs:r.runs}}); }
return out;''');link('Поля таблицы','Что записать')
http('Записать в строку','='+BR+'/rows/table/{{ $json.table }}/{{ $json.row }}/?user_field_names=true',TOK,{'method':'PATCH','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}'});link('Что записать','Записать в строку')
wf={'name':'Расходы на статьи → Baserow','nodes':nodes,'connections':con,'settings':{'executionOrder':'v1','timezone':'Europe/Istanbul'}}
r=req('POST','/api/v1/workflows',wf); wid=r['id']
a=req('POST',f'/api/v1/workflows/{wid}/activate',{})
json.dump({'id':wid,'path':path},open('/home/user/ops/costs/wf.json','w'))
print(wid,a.get('active'),path)
