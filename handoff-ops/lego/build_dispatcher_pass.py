import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
from build_publish import BR_CRED
ids=json.load(open('/home/user/ops/lego/std_ids.json'))
PLAN=open('/home/user/ops/lego/plan_lego.js').read(); CL_IDS=open('/home/user/ops/lego/Claimed_ids.js').read(); CL_ST=open('/home/user/ops/lego/Claimed_status.js').read()
CFG="$('Config').first().json"
def brget(name,url):
    return {'name':name,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'onError':'continueRegularOutput','credentials':BR_CRED,
      'parameters':{'method':'GET','url':url,'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':30000,'response':{'response':{'neverError':True}}}}}
def brpatch(name,url,body,err='continueRegularOutput'):
    return {'name':name,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'onError':err,'credentials':BR_CRED,'retryOnFail':True,'maxTries':3,'waitBetweenTries':2000,
      'parameters':{'method':'PATCH','url':url,'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','sendBody':True,'specifyBody':'json','jsonBody':body,'options':{'timeout':30000,'response':{'response':{'neverError':True}}}}}
def splitout(name,field):
    return {'name':name,'type':'n8n-nodes-base.splitOut','typeVersion':1,'parameters':{'fieldToSplitOut':field,'options':{}}}
def aggregate(name):
    return {'name':name,'type':'n8n-nodes-base.aggregate','typeVersion':1,'parameters':{'aggregate':'aggregateAllItemData','destinationFieldName':'items','options':{}}}
def build():
    w=WF('LEGO · dispatcher pass [std]',300)
    w.add(trigger())
    w.add(pg('Lock job',"update lego_jobs set lock_until = now() + interval '90 seconds', lock_token = $2 where id = $1::bigint and status = 'running' and (lock_until is null or lock_until < now()) returning id as locked","={{ [ $json.job_id, $execution.id ] }}"))
    w.add(pg('Job row',"select p.*, j.id as job_id, j.table_id as job_table, j.params as job_params, (select count(*) from lego_claims where released_at is null) as open_total from lego_jobs j join lego_pipelines p on p.name = j.type where j.id = $1::bigint","={{ [ $('Start').first().json.job_id ] }}"))
    w.add(setn('Config',[('type','={{ $json.name }}','string'),('run_id',"={{ 'lego-' + $json.job_id }}",'string'),('pass','={{ 0 }}','number'),('max_pass','={{ 1 }}','number'),
      ('table_id','={{ Number($json.job_table) }}','number'),
      ('parallel',"={{ (n=>Number.isFinite(n)&&n>0?Math.floor(n):(Number($json.parallel)||2))(Number($('Start').first().json.alloc)) }}",'number'),
      ('max_rows',"={{ (n=>Number.isFinite(n)&&n>0?Math.floor(n):(Number($json.max_rows)||50))(Number($json.job_params?.limit)) }}",'number'),
      ('nb',"={{ $json.job_params?.nb !== undefined ? String($json.job_params.nb) : String($json.nb||'') }}",'string'),
      ('quality',"={{ ['low','medium'].includes(String($json.job_params?.quality||'').toLowerCase()) ? String($json.job_params.quality).toLowerCase() : '' }}",'string'),
      ('dry_run',"={{ ['1','true','yes'].includes(String($json.job_params?.dry||'').toLowerCase()) }}",'boolean'),
      ('publish',"={{ ['live','dry'].includes(String($json.job_params?.publish||'')) ? String($json.job_params.publish) : (String($json.publish||'dry') === 'live' ? 'live' : 'dry') }}",'string'),
      ('api_filters',"={{ String($json.api_filters||'') + '&filter__status__contains_not=BROKEN&filter__status__contains_not=FAILED' }}",'string'),
      ('heavy_fields',"={{ ['text-orig','text_original','story_json','fb-text','comment-text','blog-text-p1-3','blog-text-p4'] }}",'array'),
      ('list_include',"={{ [...new Set(['status','error','website', ...($json.required_fields||[]), ...[...String($json.api_filters||'').matchAll(/filter__(.+?)__[a-z_]+=/g)].map(m=>decodeURIComponent(m[1]))])].filter(f=>!['text-orig','text_original','story_json','fb-text','comment-text','blog-text-p1-3','blog-text-p4'].includes(f)).map(encodeURIComponent).join(',') }}",'string'),
      ('global_free',"={{ Math.max(0, 12 - Number($json.open_total||0)) }}",'number'),   # общий потолок LEGO — 12 одновременных строк
      ('worker_url','','string')]))
    w.add(brget('Fetch rows',"=https://kuts.air2.top:8443/api/database/rows/table/{{ $('Config').item.json.table_id }}/?user_field_names=true&size=200&include={{ $('Config').item.json.list_include }}&{{ $('Config').item.json.api_filters }}"))
    w.add(brget('Count claimed',"=https://kuts.air2.top:8443/api/database/rows/table/{{ $('Config').item.json.table_id }}/?user_field_names=true&size=1&include=status&filter__status__contains={{ encodeURIComponent($('Config').item.json.claim_status) }}"))
    w.add(brget('Fetch websites',"=https://kuts.air2.top:8443/api/database/rows/table/{{ $('Config').item.json.websites_table_id || 124 }}/?user_field_names=true&size=200&include=Name,Token,cat_id"))
    w.add(pg('Open claims',"=select coalesce(json_agg(json_build_object('row_id', row_id, 'prev_status', prev_status, 'age_min', (extract(epoch from now() - claimed_at) / 60)::int)), '[]'::json) as claims, (select coalesce(json_agg(z.row_id), '[]'::json) from (select row_id from lego_claims where pipeline_id = {{ $('Config').item.json.id }} and table_id = {{ $('Config').item.json.table_id }} and claimed_at > now() - interval '24 hours' and outcome in ('retry','timeout') group by row_id having count(*) >= 3) z) as exhausted from lego_claims where pipeline_id = {{ $('Config').item.json.id }} and table_id = {{ $('Config').item.json.table_id }} and released_at is null"))
    w.add(js('Claimed ids',CL_IDS,'список занятых строк вне окна 200 строк: уникальные id и URL для прямого чтения (множества)'))
    w.add(ifn('Need direct?',[cond('={{ $json.need }}','true',None,'boolean')]))
    w.add(brget('Fetch claimed','={{ $json.url }}'))
    w.add(js('Claimed status',CL_ST,'сведение статусов занятых строк, прочитанных напрямую, с основным списком (сопоставление по индексу)'))
    w.add(js('Plan',PLAN,'ядро планирования: классификация строк по правилам реестра, учёт занятых/зависших/исчерпавших повторы, ёмкость и список к выдаче — алгоритм над 200 строками'))
    w.add(pg('Log tick','={{ $json.sql_log }}'))
    w.add(ifn('Live?',[cond("={{ $('Plan').first().json.live }}",'true',None,'boolean')]))
    # dry: вернуть план, снять замок, закрыть сухую задачу
    w.add(pg('Unlock (dry)',"update lego_jobs set lock_until = null, status = 'done', finished_at = now(), note = 'сухой прогон' where id = $1::bigint returning id","={{ [ $('Config').first().json.job_id ] }}"))
    w.add(setn('Dry result',[('ok',"={{ !$('Plan').first().json.error }}",'boolean'),('dry','={{ true }}','boolean'),
      ('plan',"={{ (p=>({ type:p.type, table_id:p.table_id, error:p.error, processing:p.processing, inflight:p.inflight, ready:p.ready, capacity:p.capacity, parallel:p.parallel_live, dispatch:p.dispatch.map(d=>({id:d.id,prev:d.prev,site:d.body.site?d.body.site.Name:null})), recover:p.recover, release:p.release, observe:p.observe }))($('Plan').first().json) }}",'object')],keep=False))
    # live: 1) выдача  2) восстановление  3) учёт  4) завершение
    w.add(ifn('Any to dispatch?',[cond("={{ $('Plan').first().json.dispatch.length }}",'gt',0,'number')]))
    w.add(pg('Unlock (idle)',"update lego_jobs set lock_until = null where id = $1::bigint and lock_token = $2 returning id","={{ [ $('Config').first().json.job_id, $execution.id ] }}"))
    w.add(setn('Dispatch head',[('dispatch',"={{ $('Plan').first().json.dispatch }}",'array')],keep=False))
    w.add(splitout('Split dispatch','dispatch'))
    w.add(setn('Row url',[('row_url',"={{ 'https://kuts.air2.top:8443/api/database/rows/table/' + $('Config').first().json.table_id + '/' + $json.id + '/?user_field_names=true' }}",'string')]))
    w.add(brget('Fetch row full','={{ $json.row_url }}'))
    w.add(setn('Attach row',[('id',"={{ $('Split dispatch').item.json.id }}",'number'),('prev',"={{ $('Split dispatch').item.json.prev }}",'string'),
      ('row_data',"={{ (r=>{ r={...r}; if (r.row_number===undefined||r.row_number===null||r.row_number==='') r.row_number=r.id; if (!r['text-orig'] && r.text_original) r['text-orig']=r.text_original; for (const k of Object.keys(r)) { if (Array.isArray(r[k])) r[k]=(r[k][0] && r[k][0].value!==undefined)?r[k][0].value:'' } r.status=$('Split dispatch').item.json.prev; const o={}; for (const [k,v] of Object.entries(r)) { if (k==='order') continue; if (typeof v==='string' && v.includes('/webhook/')) continue; o[k]=v } return o })($json) }}",'object'),
      ('has_required',"={{ (($('Config').first().json.required_fields)||[]).every(f => { const v=$json[f]; return !!(Array.isArray(v) ? (v[0] && v[0].value) : v) || ['text-orig','text_original'].includes(f) }) }}",'boolean'),
      ('body',"={{ { ...$('Split dispatch').item.json.body, type: $('Config').first().json.type, publish: $('Config').first().json.publish } }}",'object')],keep=False))
    w.add(ifn('Row complete?',[cond('={{ $json.has_required }}','true',None,'boolean')]))
    w.add(pg('Insert claim',"insert into lego_claims(pipeline_id,table_id,row_id,prev_status,source) values ($1::int,$2::int,$3::bigint,$4,'dispatcher') on conflict do nothing returning row_id","={{ [ $('Config').first().json.id, $('Config').first().json.table_id, $json.id, String($json.prev||'') ] }}"))
    w.add(pg('Unlock',"update lego_jobs set lock_until = null where id = $1::bigint and lock_token = $2 returning id","={{ [ $('Config').first().json.job_id, $execution.id ] }}"))
    w.add(brpatch('Claim row',"=https://kuts.air2.top:8443/api/database/rows/table/{{ $('Config').first().json.table_id }}/{{ $('Insert claim').item.json.row_id }}/?user_field_names=true","={{ JSON.stringify({ status: $('Config').first().json.claim_status, error: '' }) }}"))
    # воркер асинхронно: диспетчер не ждёт, воркер сам ведёт строку
    w.add({'name':'Call worker','type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'onError':'continueErrorOutput','parameters':{'source':'database','workflowId':{'__rl':True,'value':ids['worker'],'mode':'id'},'mode':'once','options':{'waitForSubWorkflow':False}}})
    w.add(setn('Worker payload',[('type',"={{ $('Attach row').item.json.body.type }}",'string'),('publish',"={{ $('Attach row').item.json.body.publish }}",'string'),
      ('tableId',"={{ $('Attach row').item.json.body.tableId }}",'string'),('row',"={{ $('Attach row').item.json.body.row }}",'string'),('nb',"={{ $('Attach row').item.json.body.nb || '' }}",'string'),
      ('quality',"={{ $('Attach row').item.json.body.quality || '' }}",'string'),('site',"={{ $('Attach row').item.json.body.site || {} }}",'object'),
      ('row_data',"={{ $('Attach row').item.json.row_data }}",'object')],keep=False))
    w.add(pg('Release failed',"update lego_claims set released_at = now(), outcome = 'worker-failed' where pipeline_id = $1::int and table_id = $2::int and row_id = $3::bigint and released_at is null returning row_id","={{ [ $('Config').first().json.id, $('Config').first().json.table_id, $('Attach row').item.json.id ] }}"))
    w.add(brpatch('Restore failed row',"=https://kuts.air2.top:8443/api/database/rows/table/{{ $('Config').first().json.table_id }}/{{ $('Attach row').item.json.id }}/?user_field_names=true","={{ JSON.stringify({ status: $('Attach row').item.json.prev || '' }) }}"))
    # восстановление зависших/исчерпавших
    w.add(setn('Recover head',[('recover',"={{ $('Plan').first().json.recover }}",'array')],keep=False))
    w.add(ifn('Any to recover?',[cond('={{ $json.recover.length }}','gt',0,'number')]))
    w.add(brpatch('Recover rows',"=https://kuts.air2.top:8443/api/database/rows/table/{{ $('Config').first().json.table_id }}/batch/?user_field_names=true","={{ JSON.stringify({ items: $json.recover.map(r => ({ id: r.id, status: r.restore })) }) }}"))
    w.add(ifn('Any bookkeeping?',[cond("={{ String($('Plan').first().json.sql_book||'') }}",'notEmpty')]))
    w.add(pg('Bookkeeping',"={{ $('Plan').first().json.sql_book }}"))
    w.add(ifn('Finished?',[cond("={{ $('Plan').first().json.finished }}",'true',None,'boolean')]))
    w.add(pg('Mark done',"update lego_jobs set status = 'done', finished_at = now(), lock_until = null, note = 'завершено' where id = $1::bigint and status = 'running' and (select count(*) from (select ready, dispatched, note from lego_tick_log where run_id = $2 and not dry_run order by id desc limit 3) t where t.ready = 0 and t.dispatched = 0 and t.note like '{\"error\":null,%') = 3 and not exists (select 1 from lego_claims c where c.pipeline_id = $3::int and c.table_id = $4::int and c.released_at is null) returning id","={{ [ $('Config').first().json.job_id, $('Config').first().json.run_id, $('Config').first().json.id, $('Config').first().json.table_id ] }}"))
    k=w.link
    k('Start','Lock job'); k('Lock job','Job row'); k('Job row','Config'); k('Config','Fetch rows'); k('Fetch rows','Count claimed'); k('Count claimed','Fetch websites'); k('Fetch websites','Open claims')
    k('Open claims','Claimed ids'); k('Claimed ids','Need direct?'); k('Need direct?','Fetch claimed',0); k('Need direct?','Claimed status',1); k('Fetch claimed','Claimed status'); k('Claimed status','Plan'); k('Plan','Log tick'); k('Log tick','Live?')
    k('Live?','Any to dispatch?',0); k('Live?','Recover head',0); k('Live?','Any bookkeeping?',0); k('Live?','Finished?',0)
    k('Live?','Unlock (dry)',1); k('Unlock (dry)','Dry result')
    k('Any to dispatch?','Dispatch head',0); k('Any to dispatch?','Unlock (idle)',1)
    k('Dispatch head','Split dispatch'); k('Split dispatch','Row url'); k('Row url','Fetch row full'); k('Fetch row full','Attach row'); k('Attach row','Row complete?')
    k('Row complete?','Insert claim',0); k('Insert claim','Unlock'); k('Insert claim','Claim row'); k('Claim row','Worker payload'); k('Worker payload','Call worker')
    k('Call worker','Release failed',1); k('Release failed','Restore failed row')
    k('Recover head','Any to recover?'); k('Any to recover?','Recover rows',0)
    k('Any bookkeeping?','Bookkeeping',0); k('Finished?','Mark done',0)
    w.add(sticky('Sticky','LEGO dispatcher pass [std]: один проход по одной задаче (lego_jobs). Замок на 90 с снимается сразу после захвата строк.\nЗахват строки атомарный (уникальный индекс lego_claims), воркер запускается асинхронно (без ожидания), сбой запуска возвращает строку в прежний статус.\nЯдро — Plan (Code), правила — данные в lego_pipelines.'))
    return w
if __name__=='__main__': print(deploy(build(),key='dispatcher_pass'))
