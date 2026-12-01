# Kuts Lab health snapshot for the last N hours (read-only). Prints JSON.
import sys,json,time,urllib.request
sys.path.insert(0,'/home/user/ops')
from pgq import pg
from n8n import req
H=int(sys.argv[1]) if len(sys.argv)>1 else 4
I=f"interval '{H} hours'"
out={'window_h':H}
out['db']=pg(f"""select (select count(*) from fbr_pages where active)::int pages, (select count(*) from fbr_pages where active and collect_error is not null)::int pages_err,
 (select string_agg(name||': '||left(collect_error,80),'; ') from fbr_pages where active and collect_error is not null) pages_err_txt,
 (select round(extract(epoch from now()-max(collected_at))/60) from fbr_pages where active)::int collect_age_min,
 (select count(*) from fbr_posts)::int posts, (select count(*) from fbr_comments)::int comments,
 (select count(*) from fbr_comments where first_seen > now()-{I})::int new_comments,
 (select count(*) from fbr_comments where first_seen > now()-{I} and parent_id is not null and not is_page)::int new_thread_msgs,
 (select count(*) from fbr_comments c left join fbr_replies f using(comment_id) where not c.answered_fb and not c.is_page and f.published_at is null and not coalesce(f.spam,false))::int todo,
 (select count(*) from fbr_comments c left join fbr_replies f using(comment_id) where not c.answered_fb and not c.is_page and f.published_at is null and not coalesce(f.spam,false) and coalesce(f.reply,'')='')::int nodraft,
 (select count(*) from fbr_replies where generated_at > now()-{I})::int generated,
 (select count(*) from fbr_replies where published_at > now()-{I})::int sent,
 (select count(*) from fbr_log where ts > now()-{I} and result not like 'published%')::int send_errors,
 (select string_agg(distinct left(result,90),'; ') from fbr_log where ts > now()-{I} and result not like 'published%') send_errors_txt,
 (select count(*) from fbr_comments where gen_state='error' and gen_queued_at > now()-{I})::int gen_errors,
 (select string_agg(distinct left(gen_error,90),'; ') from fbr_comments where gen_state='error' and gen_queued_at > now()-{I}) gen_errors_txt,
 (select count(*) from fbr_comments where gen_state='queued')::int gen_queue,
 (select count(*) from fbr_comments where gen_state='queued' and gen_queued_at < now()-interval '5 minutes')::int gen_queue_stale,
 (select count(*) from fbr_comments where gen_state='running' and gen_started_at < now()-interval '5 minutes')::int gen_stuck,
 (select count(*) from fbr_comments where send_state='queued')::int send_queue,
 (select count(*) from fbr_comments where send_state='queued' and send_after < now()-interval '10 minutes')::int send_overdue,
 (select count(*) from fbr_comments where send_state in ('sending','posting') and send_started_at < now()-interval '5 minutes')::int send_stuck,
 (select round(avg(extract(epoch from f.generated_at - c.gen_queued_at))) from fbr_comments c join fbr_replies f using(comment_id) where c.gen_queued_at > now()-{I} and c.gen_state='done' and f.generated_at >= c.gen_queued_at)::int gen_avg_s,
 pg_size_pretty(pg_total_relation_size('fbr_comments')+pg_total_relation_size('fbr_replies')+pg_total_relation_size('fbr_posts')+pg_total_relation_size('fbr_log')) kl_size,
 pg_size_pretty(pg_database_size('dispatcher')) dispatcher_db, pg_size_pretty(pg_database_size('n8n')) n8n_db, pg_database_size('n8n') n8n_db_bytes,
 (select count(*) from pg_stat_activity)::int pg_conns""")[0]
# n8n: availability + errored executions of the Kuts Lab workflows
t=time.time()
try: urllib.request.urlopen('https://kuts.air2.top/healthz',timeout=20).read(); out['n8n_health']={'ok':True,'ms':round((time.time()-t)*1000)}
except Exception as e: out['n8n_health']={'ok':False,'err':str(e)[:120]}
W={'obwIPcyjiqdCTNCn':'страница/API','1UcOubzb45kgmDEg':'сборщик','K4qECrfAJkK7Y6w7':'генератор','w6dei5HAms4uGZZO':'отправщик'}
since=time.strftime('%Y-%m-%dT%H:%M',time.gmtime(time.time()-H*3600)); errs={}; act={}
for wid,name in W.items():
    w=req('GET','/api/v1/workflows/'+wid); act[name]=w['active']
    e=req('GET',f'/api/v1/executions?workflowId={wid}&status=error&limit=50')['data']
    errs[name]=sum(1 for x in e if x['startedAt']>=since)
out['wf_active']=act; out['wf_errors']=errs
print(json.dumps(out,ensure_ascii=False,indent=1))
