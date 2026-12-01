# Health snapshot for the content pipeline (last N hours). Read-only.
import sys,os,json,collections,datetime
sys.path.insert(0,'/home/user/ops')
from bcall import req
from pgq import pg
H=int(sys.argv[1]) if len(sys.argv)>1 else 4
since=(datetime.datetime.utcnow()-datetime.timedelta(hours=H)).strftime('%Y-%m-%dT%H:%M')
out={'window_h':H,'since_utc':since}
out['jobs_now']=pg("select status, count(*) n from jobs where status in ('running','queued','starting','incomplete','failed') group by 1")
out['jobs_active']=pg("select id,type,table_id,status,alloc,remaining,last_ready,last_inflight,read_errors,to_char(last_read_ok_at,'HH24:MI') last_ok from jobs where status in ('running','queued','starting') order by id")
out['jobs_closed']=pg(f"select id,type,table_id,status,note,report->>'verdict' verdict,report->>'remaining' remaining,report->>'done' done from jobs where finished_at > now()-interval '{H} hours' order by id")
out['claims']=pg(f"select table_id, count(*) filter (where outcome in ('gone','done')) done, count(*) filter (where outcome ilike 'broken%%' or outcome='failed') broken, count(*) filter (where outcome='retry') retry, count(*) filter (where outcome in ('timeout','stale-no-run')) stale, count(*) filter (where released_at is null) open from claims where claimed_at > now()-interval '{H} hours' group by 1 order by 1")
out['stuck_claims']=pg("select table_id,row_id,source,to_char(claimed_at,'HH24:MI') at from claims where released_at is null and claimed_at < now()-interval '20 minutes' order by claimed_at limit 20")
out['read_errors']=pg(f"select table_id, count(*) n, max(left(note,120)) sample from tick_log where ts > now()-interval '{H} hours' and note not like '{{\"error\":null,%%' group by 1")
# n8n errored executions
names={w['id']:w['name'] for w in req('GET','workflows?limit=250')['data']}
errs=collections.Counter(); cur=None; n=0
while n<5:
  e=req('GET','executions?status=error&limit=100'+(f'&cursor={cur}' if cur else ''))
  stop=False
  for x in e['data']:
    if x['startedAt']<since: stop=True; break
    errs[names.get(x['workflowId'],x['workflowId'])]+=1
  cur=e.get('nextCursor'); n+=1
  if stop or not cur: break
out['n8n_errors']=errs.most_common(15)
# image generation outcomes (sample of last 100)
img=collections.Counter(); r429=0; low_credit=False
for W in ['bQbyxWxM7H6BSYww','rpZ96MZIhca6Q96a']:
  e=req('GET',f'executions?workflowId={W}&limit=100&includeData=true')
  for x in e['data']:
    if x['startedAt']<since or x['status']=='running': continue
    rd=(x.get('data') or {}).get('resultData',{}); runs=rd.get('runData',{}); last=rd.get('lastNodeExecuted')
    try: o=runs[last][-1]['data']['main'][0][0]['json']
    except Exception: o={}
    img[(W[:4], x['status'], o.get('error') or 'ok')]+=1
    r429+=sum(len(runs.get('Wait 429 '+m,[])) for m in ('Flare','Grok','Qwen'))
    if 'less than $10' in json.dumps(runs)[:200000]: low_credit=True
out['images']=[[list(k),v] for k,v in img.most_common()]
out['retries_429']=r429; out['replicate_low_credit']=low_credit
print(json.dumps(out,ensure_ascii=False,default=str,indent=1))
