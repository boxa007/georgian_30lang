import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
ids=json.load(open('/home/user/ops/lego/std_ids.json'))
def build():
    w=WF('LEGO · dispatcher tick [std]',120)
    w.add({'name':'Every 15 s','type':'n8n-nodes-base.scheduleTrigger','typeVersion':1.2,'parameters':{'rule':{'interval':[{'field':'seconds','secondsInterval':15}]}}})
    # предохранитель: серия сбоев без единого успеха за 15 минут → пауза задачи + алерт
    w.add(pg('Breaker',"update lego_jobs j set status = 'paused', note = 'пауза: серия сбоев за 15 мин без успехов', lock_until = null where j.status = 'running' and (select count(*) from lego_claims c join lego_pipelines p on p.id = c.pipeline_id where p.name = j.type and c.table_id = j.table_id and c.released_at > now() - interval '15 minutes' and c.outcome in ('retry','timeout','worker-failed')) >= 8 and not exists (select 1 from lego_claims c join lego_pipelines p on p.id = c.pipeline_id where p.name = j.type and c.table_id = j.table_id and c.released_at > now() - interval '15 minutes' and c.outcome not in ('retry','timeout','worker-failed','gone')) returning j.id, j.type, j.table_id"))
    w.nodes[-1]['alwaysOutputData']=False
    w.add({'name':'Alert paused','type':'n8n-nodes-base.telegram','typeVersion':1.2,'onError':'continueRegularOutput','credentials':{'telegramApi':{'id':'UJvIbbV40ZJGciat','name':'FB notifications'}},
      'parameters':{'chatId':'-5098646476','text':"={{ '⏸ LEGO: задача #' + $json.id + ' (' + $json.type + ', таблица ' + $json.table_id + ') поставлена на паузу — 8+ сбоев за 15 минут без единого успеха. Возобновить: /webhook/lego-dispatch?type=' + $json.type + '&tableId=' + $json.table_id + '&resume=1' }}",'additionalFields':{'appendAttribution':False}}})
    w.add(pg('Running jobs',"select j.id as job_id, greatest(1, least(coalesce(nullif(j.params->>'parallel','')::int, p.parallel, 3), floor(12.0 / greatest((select count(*) from lego_jobs where status = 'running'), 1))::int)) as alloc from lego_jobs j join lego_pipelines p on p.name = j.type where j.status = 'running' and (j.lock_until is null or j.lock_until < now()) order by j.id"))
    w.nodes[-1]['alwaysOutputData']=False
    w.add({'name':'Run pass','type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'onError':'continueRegularOutput','parameters':{'source':'database','workflowId':{'__rl':True,'value':ids['dispatcher_pass'],'mode':'id'},'mode':'each','options':{'waitForSubWorkflow':False}}})
    w.link('Every 15 s','Breaker'); w.link('Breaker','Alert paused')
    w.link('Every 15 s','Running jobs'); w.link('Running jobs','Run pass')
    w.add(sticky('Sticky','LEGO dispatcher tick [std]: каждые 15 с берёт запущенные задачи lego_jobs, делит общий потолок 12 строк поровну между задачами (справедливо между таблицами), проход запускается асинхронно.\nПредохранитель ставит задачу на паузу после серии сбоев без успехов и шлёт алерт.'))
    return w
if __name__=='__main__': print(deploy(build(),key='dispatcher_tick'))
