# Kuts Lab sender: sends queued replies at their scheduled time (10–30 s apart inside one Facebook page, pages in parallel). Runs every minute and on demand.
from common import *
PREP=PSQL+r"""
const rows = $input.all().map(i => i.json).filter(r => r.comment_id);
if (!rows.length) return [];
const pages = [...new Set(rows.map(r => r.page_id))].filter(p => /^[0-9]+$/.test(p));
return [{ json: { cmd: psql(`select "internalId", token from "Integration" where "providerIdentifier"='facebook' and "deletedAt" is null and "internalId" in (${pages.map(p => "'" + p + "'").join(',')})`) } }];
"""
ITEMS=r"""
const tok = {}; for (const l of String($input.first().json.stdout || '').split('\n')) { const i = l.indexOf('|'); if (i > 0) tok[l.slice(0, i)] = l.slice(i + 1); }
const rows = $('Claim').all().map(i => i.json).filter(r => r.comment_id).sort((a, b) => String(a.send_after).localeCompare(String(b.send_after)));
return rows.map(r => ({ json: { ...r, token: tok[r.page_id] || '' } }));
"""
DELAY=r"""
const x = $input.first().json;
return [{ json: { ...x, w: Math.max(0, Math.ceil((new Date(x.send_after).getTime() - Date.now()) / 1000)) } }];
"""
GUARD=Q+r"""
const x = $('Delay').first().json;
return [{ json: { sql: `select (select v from fbr_config where k='publish_enabled') en,
 (select published_at is not null from fbr_replies where comment_id=${q(x.comment_id)}) already,
 (select send_state from fbr_comments where comment_id=${q(x.comment_id)}) st,
 extract(epoch from now() - (select max(published_at) from fbr_replies where page_id=${q(x.page_id)}))::float since` } }];
"""
DECIDE=Q+r"""
const x = $('Delay').first().json; const g = $input.first().json;
let stop = '', later = 0;
if (g.st !== 'sending') stop = 'cancelled';
else if (g.en !== 'true') stop = 'Публикация выключена владельцем.';
else if (g.already === true || g.already === 'true') stop = 'already';
else if (!x.token) stop = 'Нет токена этой страницы в Postiz (страница отключена или удалена). Переподключите её в Postiz.';
else if (!String(x.send_text || '').trim()) stop = 'Пустой ответ.';
else if (g.since !== null && g.since !== undefined && Number(g.since) < 10) later = Math.ceil(10 - Number(g.since) + Math.random() * 20);
// a reply inside a thread goes to the thread (Facebook keeps replies two levels deep)
return [{ json: { ...x, stop, later, target: x.parent_id || x.comment_id, go: !stop && !later } }];
"""
RESULT=Q+FBERR+r"""
const d = $('Decide').first().json; const r = $input.first().json;
const ok = !!(r && r.id) && !r.error;
const fe = r && r.error ? (r.error.error || r.error) : null;
const msg = ok ? '' : fbErr(fe || { message: JSON.stringify(r).slice(0, 200) });
let sql;
if (ok) sql = `insert into fbr_replies(comment_id,page_id,post_id,author,comment,reply,published_at,published_by,fb_reply_id) values (${q(d.comment_id)},${q(d.page_id)},${q(d.post_id)},${q(d.author)},${q(d.ctext)},${q(d.send_text)},now(),${q(d.send_who)},${q(r.id)})
 on conflict (comment_id) do update set reply=excluded.reply, published_at=now(), published_by=excluded.published_by, fb_reply_id=excluded.fb_reply_id, error=null;
 update fbr_comments set send_state='sent', send_error=null, answered_fb=true where comment_id=${q(d.comment_id)};`;
else {
  sql = `update fbr_comments set send_state='error', send_error=${q(msg)} where comment_id=${q(d.comment_id)}; update fbr_replies set error=${q(msg)} where comment_id=${q(d.comment_id)};`;
  // a dead token or missing permission stops the whole queue of that page
  if (fe && (fe.code === 190 || fe.code === 10 || fe.code === 200 || (fe.code > 200 && fe.code < 300))) sql += ` update fbr_comments set send_state='error', send_error=${q(msg)} where page_id=${q(d.page_id)} and send_state='queued';`;
}
sql += ` insert into fbr_log(page_id,post_id,comment_id,who,text,result) values (${q(d.page_id)},${q(d.post_id)},${q(d.comment_id)},${q(d.send_who)},${q(d.send_text)},${q(ok ? 'published ' + r.id : msg)})`;
return [{ json: { sql } }];
"""
SKIP=Q+r"""
const d = $input.first().json; let sql;
if (d.later) sql = `update fbr_comments set send_state='queued', send_after=now() + interval '${d.later} seconds' where comment_id=${q(d.comment_id)} and send_state='sending'`;
else if (d.stop === 'cancelled') sql = 'select 1';
else if (d.stop === 'already') sql = `update fbr_comments set send_state='sent', answered_fb=true where comment_id=${q(d.comment_id)}`;
else sql = `update fbr_comments set send_state='error', send_error=${q(d.stop)} where comment_id=${q(d.comment_id)}`;
return [{ json: { sql } }];
"""
nodes=[cron('Every minute',0,0,1), subtrig('Run now',0,200),
 pgn('Claim',220,100,query="select * from fbr_claim_send(55)",executeOnce=True),
 code('Tokens cmd',PREP,440,100),
 {'name':'Postiz tokens','type':'n8n-nodes-base.ssh','typeVersion':1,'position':[660,100],'credentials':SSH,'parameters':{'authentication':'privateKey','command':'={{ $json.cmd }}','cwd':'/'}},
 code('Items',ITEMS,880,100),
 {'name':'Loop','type':'n8n-nodes-base.splitInBatches','typeVersion':3,'position':[1100,100],'parameters':{'batchSize':1,'options':{}}},
 code('Delay',DELAY,1320,200),
 {'name':'Wait','type':'n8n-nodes-base.wait','typeVersion':1.1,'position':[1540,200],'webhookId':'fbr-send-wait','parameters':{'amount':'={{ $json.w }}'}},
 code('Guard sql',GUARD,1760,200), pgn('Guard',1980,200), code('Decide',DECIDE,2200,200), iff('Send?',2420,200,'={{ $json.go }}'),
 http('Graph reply',2640,120,"="+G+"{{ $json.target }}/comments",'POST','={{ JSON.stringify({ message: $json.send_text, access_token: $json.token }) }}'),
 code('Result',RESULT,2860,120), pgn('Write',3080,120),
 code('Skip',SKIP,2640,300), pgn('Write skip',2860,300)]
conns={'Every minute':{'main':[[C('Claim')]]},'Run now':{'main':[[C('Claim')]]},'Claim':{'main':[[C('Tokens cmd')]]},'Tokens cmd':{'main':[[C('Postiz tokens')]]},'Postiz tokens':{'main':[[C('Items')]]},
 'Items':{'main':[[C('Loop')]]},'Loop':{'main':[[],[C('Delay')]]},'Delay':{'main':[[C('Wait')]]},'Wait':{'main':[[C('Guard sql')]]},'Guard sql':{'main':[[C('Guard')]]},'Guard':{'main':[[C('Decide')]]},
 'Decide':{'main':[[C('Send?')]]},'Send?':{'main':[[C('Graph reply')],[C('Skip')]]},'Graph reply':{'main':[[C('Result')]]},'Result':{'main':[[C('Write')]]},'Write':{'main':[[C('Loop')]]},
 'Skip':{'main':[[C('Write skip')]]},'Write skip':{'main':[[C('Loop')]]}}
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none','saveManualExecutions':False,'executionTimeout':290}
if __name__=='__main__':
    print(deploy('send','Kuts Lab — отправка ответов (очередь)',nodes,conns,st,activate=('--on' in sys.argv)))
