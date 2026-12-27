"""Workflow: после пополнения баланса OpenAI сам перезапускает остановленные задания."""
import json,sys,uuid,time
sys.path.insert(0,'/home/user/ops')
from n8n import req
SQL="""with bal as (select state, sent_at from alert_state where key='openai_balance'),
mark as (insert into alert_state(key,state,sent_at) select 'openai_outage','open',now() from bal where state='empty'
  on conflict (key) do update set state='open', sent_at = case when alert_state.state='open' then alert_state.sent_at else now() end returning 1),
rec as (select o.sent_at since from alert_state o, bal where o.key='openai_outage' and o.state='open' and bal.state='ok'),
ins as (insert into jobs(type,table_id,params,parallel,source)
  select distinct on (j.type,j.table_id) j.type,j.table_id,j.params,j.parallel,'auto-balance' from jobs j, rec
  where j.status='failed' and j.finished_at >= rec.since - interval '30 minutes'
    and not exists(select 1 from jobs k where k.type=j.type and k.table_id=j.table_id and k.id>j.id)
    and coalesce(j.source,'')<>'auto-balance'
  order by j.type,j.table_id,j.id desc returning id),
lego as (update lego_jobs set status='running', note=null, lock_until=null from rec where lego_jobs.status='paused' returning lego_jobs.id),
done as (update alert_state set state='closed' from bal where alert_state.key='openai_outage' and alert_state.state='open' and bal.state='ok' and bal.sent_at < now() - interval '30 minutes' returning 1)
select (select count(*) from ins)::int as sergey_restarted, (select count(*) from lego)::int as lego_resumed, (select count(*) from mark)::int as outage_open"""
TXT="={{ '▶️ Баланс OpenAI пополнен. Перезапущено заданий: ' + $json.sergey_restarted + ', LEGO снято с паузы: ' + $json.lego_resumed }}"
ws={w['id']:w for w in json.load(open('/tmp/fb/active.json'))}
tg=next(n for n in ws['J5WzPoaNfhFFIIgk']['nodes'] if n['name']=='Telegram')
pgn=next(n for n in ws['J5WzPoaNfhFFIIgk']['nodes'] if n['type'].endswith('.postgres'))
def node(name,typ,ver,x,params,**kw): d={'id':str(uuid.uuid4()),'name':name,'type':typ,'typeVersion':ver,'position':[x,0],'parameters':params}; d.update(kw); return d
tp=dict(tg['parameters']); tp['text']=TXT
nodes=[node('Каждые 2 минуты','n8n-nodes-base.scheduleTrigger',1.2,0,{'rule':{'interval':[{'field':'minutes','minutesInterval':2}]}}),
 node('Перезапуск после пополнения','n8n-nodes-base.postgres',pgn['typeVersion'],250,{'operation':'executeQuery','query':SQL,'options':{}},credentials=pgn['credentials']),
 node('Есть что сообщить?','n8n-nodes-base.filter',2,500,{'conditions':{'options':{'caseSensitive':True,'typeValidation':'loose','version':2},'combinator':'and','conditions':[{'id':'c','leftValue':'={{ $json.sergey_restarted + $json.lego_resumed }}','rightValue':0,'operator':{'type':'number','operation':'gt'}}]},'options':{}}),
 node('Telegram',tg['type'],tg['typeVersion'],750,tp,credentials=tg['credentials'],onError='continueRegularOutput')]
con={a:{'main':[[{'node':b,'type':'main','index':0}]]} for a,b in zip([n['name'] for n in nodes],[n['name'] for n in nodes][1:])}
w=req('POST','/api/v1/workflows',{'name':'OpenAI: баланс пополнен → перезапуск остановленных заданий','nodes':nodes,'connections':con,'settings':{'executionOrder':'v1','timezone':'Europe/Istanbul','saveDataSuccessExecution':'none'}})
print(w['id'],req('POST',f"/api/v1/workflows/{w['id']}/activate",{}).get('active'))
