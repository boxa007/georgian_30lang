# Kuts Lab page + API (v2): the page reads comments and drafts from Postgres; generation and sending run in background workers.
from common import *
AUTHF='/home/user/ops/fbr/auth_cred.json'; A=json.load(open(AUTHF))
AUTH={'httpBasicAuth':{'id':A['id'],'name':'FB Comments page login'}}
ROUTE=Q+"const KEY = "+json.dumps(A['api_key'])+";\n"+r"""
if (String(($input.first().json.headers || {})['x-fbr-key'] || '') !== KEY) return [{ json: { action: 'error', sql: 'select 1', error: 'Нет доступа: обновите страницу.' } }];
const b = $input.first().json.body || {}; const a = String(b.action || '');
const page = num(b.page);
const ids = (Array.isArray(b.ids) ? b.ids : []).map(String).filter(x => /^[0-9_]+$/.test(x)).slice(0, 500);
const inIds = ids.length ? ids.map(q).join(',') : "''";
const P = page ? ` and c.page_id=${q(page)}` : '';
const BASE0 = `not c.answered_fb and not c.is_page and f.published_at is null and coalesce(c.send_state,'') not in ('sent','gone')`;
// comments Facebook does not let us answer (replies closed under the post) are kept out of the work list, counts and generation
const BASE = BASE0 + ` and c.can_comment`;
const FILTERS = { todo: `and not coalesce(f.spam,false)`, nodraft: `and not coalesce(f.spam,false) and coalesce(f.reply,'')='' and coalesce(c.gen_state,'') not in ('queued','running')`,
  draft: `and not coalesce(f.spam,false) and coalesce(f.reply,'')<>'' and coalesce(c.send_state,'') not in ('queued','sending','posting')`, queued: `and c.send_state in ('queued','sending','posting')`,
  error: `and (c.gen_state='error' or c.send_state='error')`, threads: `and c.parent_id is not null and not coalesce(f.spam,false)`, spam: `and coalesce(f.spam,false)` };
const COLS = `c.comment_id id, c.page_id page, c.post_id post, c.parent_id parent, c.author, c.text, c.created_time created, c.can_comment, c.gen_state, c.gen_error, c.send_state, c.send_after, c.send_error,
 f.reply, f.edited, f.translation, f.spam, f.attention, f.note, f.published_at, (c.answered_fb or f.published_at is not null) answered,
 case when c.parent_id is null then null else (select json_agg(z order by z.t) from (select t.created_time t, t.is_page me, left(t.text, 300) x from fbr_comments t
   where (t.comment_id = c.parent_id or t.parent_id = c.parent_id) and t.created_time < c.created_time order by t.created_time desc limit 4) z) end ctx`;
const FROM = `from fbr_comments c left join fbr_replies f using(comment_id)`;
let sql = 'select 1', trig = '';
if (a === 'pages') sql = `select p.page_id id, p.name, p.picture, p.collect_error err, (select count(*) ${FROM} where c.page_id=p.page_id and ${BASE} and not coalesce(f.spam,false))::int todo
 from fbr_pages p where p.active order by p.name`;
else if (a === 'summary') sql = `select count(*) filter (where not coalesce(f.spam,false))::int todo,
 count(*) filter (where not coalesce(f.spam,false) and coalesce(f.reply,'')='' and coalesce(c.gen_state,'') not in ('queued','running'))::int nodraft,
 count(*) filter (where not coalesce(f.spam,false) and coalesce(f.reply,'')<>'' and coalesce(c.send_state,'') not in ('queued','sending','posting'))::int drafts,
 count(*) filter (where c.gen_state in ('queued','running'))::int gen, count(*) filter (where c.send_state in ('queued','sending','posting'))::int sendq,
 count(*) filter (where c.gen_state='error' or c.send_state='error')::int err, count(*) filter (where c.parent_id is not null and not coalesce(f.spam,false))::int threads,
 count(*) filter (where coalesce(f.spam,false))::int spam,
 (select count(*) from fbr_replies x where x.published_at > date_trunc('day', now()) ${page ? `and x.page_id=${q(page)}` : ''})::int sent_today,
 (select to_char(max(collected_at) at time zone 'Europe/Kiev','HH24:MI') from fbr_pages where active) collected,
 (select v from fbr_config where k='publish_enabled') publish,
 (select count(*) from fbr_comments c left join fbr_replies f using(comment_id) where ${BASE0} and not c.can_comment ${P})::int closed,
 (select json_build_object('active', count(*) filter (where x.gen_state in ('queued','running')), 'running', count(*) filter (where x.gen_state='running'), 'total', count(*), 'errors', count(*) filter (where x.gen_state='error'))
   from fbr_comments x where x.gen_queued_at >= coalesce((select min(y.gen_queued_at) from fbr_comments y where y.gen_state in ('queued','running')), now())) genp,
 (select count(*) from fbr_replies where generated_at > now() - interval '2 minutes')::int gen2m,
 (select to_char(max(generated_at) at time zone 'Europe/Kiev','DD.MM HH24:MI') from fbr_replies) gen_last
 ${FROM} where ${BASE} ${P}`;
else if (a === 'list') { const fl = FILTERS[b.filter] || FILTERS.todo; const off = Math.max(0, parseInt(b.offset) || 0);
  const W = b.filter === 'closed' ? `${BASE0} and not c.can_comment` : `${BASE} ${fl}`;
  sql = `select ${COLS}, po.text post_text, po.url post_url, po.created_time post_created, pg.name page_name ${FROM} left join fbr_posts po on po.post_id=c.post_id left join fbr_pages pg on pg.page_id=c.page_id
 where ${W} ${P} order by po.created_time desc nulls last, c.post_id, c.created_time desc limit 50 offset ${off}`; }
else if (a === 'status') sql = `select ${COLS} from fbr_comments c left join fbr_replies f using(comment_id) where c.comment_id in (${inIds})`;
else if (a === 'gen') { trig = 'gen';
  const scope = ids.length ? `c.comment_id in (${inIds})` : `${BASE} ${P} and not coalesce(f.spam,false) and coalesce(f.reply,'')=''`;
  sql = `with s as (select c.comment_id ${FROM} where ${scope} and coalesce(c.gen_state,'') not in ('queued','running') and coalesce(c.send_state,'') not in ('queued','sending','posting','sent') and not c.is_page)
 , u as (update fbr_comments x set gen_state='queued', gen_queued_at=now(), gen_again=${ids.length && b.again ? 'true' : 'false'}, gen_error=null from s where x.comment_id=s.comment_id returning 1) select count(*)::int n from u`; }
else if (a === 'save') { const id = String(b.comment_id || ''); if (!/^[0-9_]+$/.test(id)) return [{ json: { action: 'error', sql: 'select 1', error: 'Нет комментария' } }];
  sql = `insert into fbr_replies(comment_id,page_id,post_id,author,comment,reply,edited,generated_at) select comment_id,page_id,post_id,author,text,${q(b.reply)},true,now() from fbr_comments where comment_id=${q(id)}
 on conflict (comment_id) do update set reply=excluded.reply, edited=true returning comment_id`; }
else if (a === 'send') { trig = 'send'; const items = (Array.isArray(b.items) ? b.items : []).filter(x => x && /^[0-9_]+$/.test(String(x.id)) && String(x.text || '').trim()).slice(0, 500);
  sql = items.length ? `select fbr_enqueue_send(array[${items.map(x => q(x.id)).join(',')}]::text[], array[${items.map(x => q(String(x.text).trim())).join(',')}]::text[], ${q(String(b.who || '').slice(0, 60))}) n` : 'select 0 n'; }
else if (a === 'sendall') { trig = 'send';
  sql = `select fbr_enqueue_send(coalesce(array_agg(c.comment_id order by c.created_time),'{}'), coalesce(array_agg(f.reply order by c.created_time),'{}'), ${q(String(b.who || '').slice(0, 60))}) n
 from fbr_comments c join fbr_replies f using(comment_id) where ${BASE} ${P} and coalesce(f.reply,'')<>'' and not coalesce(f.spam,false) and c.can_comment and coalesce(c.send_state,'') not in ('queued','sending','posting')`; }
else if (a === 'unsend') sql = `with u as (update fbr_comments c set send_state=null, send_after=null where ${ids.length ? `c.comment_id in (${inIds})` : `true ${P}`} and c.send_state='queued' returning 1) select count(*)::int n from u`;
else if (a === 'collect') { trig = 'collect'; sql = 'select 1 n'; }
else return [{ json: { action: 'error', sql: 'select 1', error: 'Неизвестное действие' } }];
return [{ json: { action: a, sql, trig } }];
"""
SHAPE=r"""
const r = $('Route').first().json; const rows = $input.all().map(i => i.json);
let resp;
if (r.action === 'error') resp = { ok: false, error: r.error };
else if (r.action === 'pages') resp = { ok: true, pages: rows.filter(x => x.id) };
else if (r.action === 'summary') resp = { ok: true, ...rows[0] };
else if (r.action === 'list' || r.action === 'status') resp = { ok: true, rows: rows.filter(x => x.id) };
else resp = { ok: true, n: rows[0] ? Number(rows[0].n || 0) : 0 };
return [{ json: { resp, trig: r.trig || '' } }];
"""
def resp(n,x,y,expr):
    return {'name':n,'type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[x,y],'parameters':{'respondWith':'json','responseBody':expr,'options':{'responseHeaders':{'entries':[{'name':'Cache-Control','value':'no-store'},{'name':'Access-Control-Allow-Origin','value':'*'}]}}}}
HTML=open('/home/user/ops/fbr/v2/fbr2.html').read().replace('__FBR_KEY__',A['api_key'])
assert '{{' not in HTML
sw={'name':'Trigger','type':'n8n-nodes-base.switch','typeVersion':3.2,'position':[1100,300],'parameters':{'rules':{'values':[
  {'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'strict'},'conditions':[{'leftValue':'={{ $json.trig }}','rightValue':t,'operator':{'type':'string','operation':'equals'}}],'combinator':'and'},'renameOutput':True,'outputKey':t} for t in ('gen','send','collect')]},'options':{}}}
nodes=[
 {'name':'Page','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':'fbr','credentials':AUTH,'parameters':{'httpMethod':'GET','path':'fbr','authentication':'basicAuth','responseMode':'responseNode','options':{}}},
 {'name':'Send page','type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[220,0],'parameters':{'respondWith':'text','responseBody':HTML,'options':{'responseHeaders':{'entries':[{'name':'Content-Type','value':'text/html; charset=utf-8'},{'name':'Cache-Control','value':'no-store'}]}}}},
 {'name':'API','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,300],'webhookId':'fbr-api','parameters':{'httpMethod':'POST','path':'fbr-api','responseMode':'responseNode','options':{'allowedOrigins':'*'}}},
 code('Route',ROUTE,220,300), pgn('DB',440,300,onError='continueRegularOutput'), code('Shape',SHAPE,660,300),
 resp('Respond',880,300,'={{ JSON.stringify($json.resp) }}'), sw,
 execwf('Run generator',1320,200,wid('gen')), execwf('Run sender',1320,320,wid('send')), execwf('Run collector',1320,440,wid('collect'))]
conns={'Page':{'main':[[C('Send page')]]},'API':{'main':[[C('Route')]]},'Route':{'main':[[C('DB')]]},'DB':{'main':[[C('Shape')]]},'Shape':{'main':[[C('Respond')]]},'Respond':{'main':[[C('Trigger')]]},
 'Trigger':{'main':[[C('Run generator')],[C('Run sender')],[C('Run collector')]]}}
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'all','saveManualExecutions':False,'executionTimeout':120}
if __name__=='__main__':
    check(nodes)
    name='Kuts Lab — страница и API (v2, база + очереди)'
    w=req('PUT','/api/v1/workflows/obwIPcyjiqdCTNCn',{'name':name,'nodes':nodes,'connections':conns,'settings':st})
    print(w['updatedAt'], req('POST','/api/v1/workflows/obwIPcyjiqdCTNCn/activate')['active'])
