import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
ids=json.load(open('/home/user/ops/lego/std_ids.json'))
def respond(name,body_expr,code=200):
    return {'name':name,'type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'parameters':{'respondWith':'json','responseBody':body_expr,'options':{'responseCode':code}}}
def build():
    w=WF('LEGO · dispatcher API [std]',300)
    w.add({'name':'Hook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1d1',
      'parameters':{'httpMethod':'GET','path':'lego-dispatch','responseMode':'responseNode','options':{}}})
    w.add(setn('Params',[('type',"={{ String($json.query.type||'').trim() }}",'string'),('table_id',"={{ String($json.query.tableId||$json.query.table_id||'').trim() }}",'string'),
      ('parallel',"={{ String($json.query.parallel||'') }}",'string'),('limit',"={{ String($json.query.limit||'') }}",'string'),('quality',"={{ String($json.query.quality||'').toLowerCase() }}",'string'),
      ('nb',"={{ String($json.query.nb||'') }}",'string'),('dry',"={{ ['1','true','yes'].includes(String($json.query.dry||'').toLowerCase()) }}",'boolean'),
      ('publish',"={{ String($json.query.publish||'').toLowerCase() }}",'string'),
      ('action',"={{ $json.query.status !== undefined ? 'status' : ($json.query.stop !== undefined ? 'stop' : ($json.query.resume !== undefined ? 'resume' : 'start')) }}",'string')],keep=False))
    w.add(switch('Action',[('status',[cond('={{ $json.action }}','equals','status')]),('stop',[cond('={{ $json.action }}','equals','stop')]),('resume',[cond('={{ $json.action }}','equals','resume')]),('start',[cond('={{ $json.action }}','equals','start')])],fallback=False))
    # status
    w.add(pg('Jobs list',"select j.id, j.type, j.table_id, j.status, j.params, j.started_at, j.finished_at, j.total_start, j.remaining, j.last_ready, j.last_inflight, j.read_errors, j.note, (select count(*) from lego_claims c join lego_pipelines p on p.id = c.pipeline_id where p.name = j.type and c.table_id = j.table_id and c.released_at is null) as in_flight from lego_jobs j order by j.id desc limit 20"))
    w.add(setn('Status out',[('jobs',"={{ $input.all().map(i => i.json) }}",'array')],keep=False))
    w.add(respond('Respond status','={{ JSON.stringify({ ok: true, jobs: $json.jobs }) }}'))
    # stop / resume
    w.add(pg('Stop job',"update lego_jobs set status = 'stopped', finished_at = now(), lock_until = null where type = $1 and table_id = $2::int and status in ('running','paused') returning id","={{ [ $json.type, $json.table_id ] }}"))
    w.add(respond('Respond stop',"={{ JSON.stringify({ ok: true, stopped: $input.all().map(i => i.json.id).filter(Boolean) }) }}"))
    w.add(pg('Resume job',"update lego_jobs set status = 'running', note = 'возобновлено', lock_until = null where type = $1 and table_id = $2::int and status = 'paused' returning id","={{ [ $json.type, $json.table_id ] }}"))
    w.add(respond('Respond resume',"={{ JSON.stringify({ ok: true, resumed: $input.all().map(i => i.json.id).filter(Boolean) }) }}"))
    # start
    w.add(pg('Type',"select name, table_id, parallel, publish from lego_pipelines where name = $1 and text_module_wf_id is not null and table_id is not null limit 1","={{ [ $json.type ] }}"))
    w.add(ifn('Type found?',[cond('={{ $json.name }}','notEmpty')]))
    w.add(respond('Respond bad type',"={{ JSON.stringify({ ok: false, error: 'неизвестный тип (нужна строка lego_pipelines с table_id и text_module_wf_id): ' + $('Params').first().json.type }) }}",400))
    w.add(setn('Job params',[('table_id',"={{ Number($('Params').first().json.table_id) > 0 ? Number($('Params').first().json.table_id) : Number($json.table_id) }}",'number'),
      ('params',"={{ (p=>{ const o={}; const lim=Number(p.limit); const par=Number(p.parallel); if (lim>0) o.limit=Math.floor(lim); if (par>0) o.parallel=Math.floor(par); if (['low','medium'].includes(p.quality)) o.quality=p.quality; if (p.nb) o.nb=p.nb; if (p.dry) o.dry='1'; if (['live','dry'].includes(p.publish)) o.publish=p.publish; return o })($('Params').first().json) }}",'object'),
      ('dry',"={{ $('Params').first().json.dry }}",'boolean'),('type',"={{ $json.name }}",'string')],keep=False))
    w.add(pg('Create job',"insert into lego_jobs(type, table_id, params, run_id) values ($1, $2::int, $3::jsonb, 'api') returning id","={{ [ $json.type, $json.table_id, JSON.stringify($json.params) ] }}"))
    w.nodes[-1]['onError']='continueRegularOutput'
    w.add(ifn('Created?',[cond('={{ $json.id }}','notEmpty')]))
    w.add(respond('Respond busy',"={{ JSON.stringify({ ok: false, error: 'задача для этого типа и таблицы уже идёт или на паузе (stop=1 / resume=1)' }) }}",409))
    w.add(ifn('Dry?',[cond("={{ $('Job params').first().json.dry }}",'true',None,'boolean')]))
    w.add(setn('Pass input',[('job_id',"={{ $json.id }}",'number'),('alloc',"={{ Number($('Job params').first().json.params.parallel) || Number($('Type').first().json.parallel) || 2 }}",'number')],keep=False))
    w.add(execwf('Run pass (dry)',ids['dispatcher_pass'],err='continueRegularOutput'))
    w.add(respond('Respond dry',"={{ JSON.stringify({ ok: true, dry: true, result: $json }) }}"))
    w.add(respond('Respond started',"={{ JSON.stringify({ ok: true, started: true, job_id: $json.id, note: 'запуск в течение 15 с (тик); статус: /webhook/lego-dispatch?status=1; стоп: ?stop=1&type=…&tableId=…' }) }}"))
    k=w.link
    k('Hook','Params'); k('Params','Action')
    k('Action','Jobs list',0); k('Jobs list','Status out'); k('Status out','Respond status')
    k('Action','Stop job',1); k('Stop job','Respond stop'); k('Action','Resume job',2); k('Resume job','Respond resume')
    k('Action','Type',3); k('Type','Type found?'); k('Type found?','Job params',0); k('Type found?','Respond bad type',1)
    k('Job params','Create job'); k('Create job','Created?'); k('Created?','Dry?',0); k('Created?','Respond busy',1)
    k('Dry?','Pass input',0); k('Dry?','Respond started',1); k('Pass input','Run pass (dry)'); k('Run pass (dry)','Respond dry')
    w.add(sticky('Sticky','LEGO dispatcher API [std] (GET, новые хуки, прод не затрагивает):\n?type=lego-v56-da&tableId=123&limit=5&parallel=2&dry=1  — сухой прогон: вернёт план, ничего не захватит\n?type=…&tableId=…&publish=dry|live — запуск (по умолчанию publish=dry)\n?status=1 · ?stop=1&type=…&tableId=… · ?resume=1&type=…&tableId=…'))
    return w
if __name__=='__main__': print(deploy(build(),key='dispatcher_api'))
