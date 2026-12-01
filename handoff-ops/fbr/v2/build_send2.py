# Kuts Lab sending, v2: a dispatcher (every minute) starts one sender per Facebook page; each page sender posts its replies one by one at their planned time.
from common import *
TOKCMD=PSQL+r"""
const page = String($input.first().json.page_id || '').replace(/[^0-9]/g, '');
return [{ json: { page, t0: Date.now(), cmd: psql(`select token from "Integration" where "providerIdentifier"='facebook' and "deletedAt" is null and "internalId"='${page}' limit 1`) } }];
"""
TOKEN=r"""
const i = $input.first().json;
return [{ json: { page: String(i.page_id || '').replace(/[^0-9]/g, ''), t0: Date.now(), token: String(i.token || '') } }];
"""
PLAN=r"""
const s = $('Token').first().json; const r = $input.first().json;
// one run works up to ~3.5 min, then frees the page; the dispatcher starts it again next minute
if (!r.comment_id || Date.now() - s.t0 > 120000) return [{ json: { done: true, page: s.page } }];
let stop = '';
if (r.en !== 'true') stop = 'Публикация выключена владельцем.';
else if (!s.token) stop = 'Нет токена этой страницы в Postiz (страница отключена или удалена). Переподключите её в Postiz.';
else if (!String(r.send_text || '').trim()) stop = 'Пустой ответ.';
// a reply inside a thread goes to the thread (Facebook keeps replies two levels deep)
return [{ json: { ...r, done: false, stop, go: !stop, w: stop ? 0 : Math.min(Number(r.w) || 0, 60), target: r.parent_id || r.comment_id, token: s.token } }];
"""
RESULT=Q+FBERR+r"""
const d = $('Plan').first().json; const r = $input.first().json;
const ok = !!(r && r.id) && !r.error;
const fe = r && r.error ? (r.error.error || r.error) : null;
const msg = ok ? '' : fbErr(fe || { message: JSON.stringify(r).slice(0, 200) });
let sql;
if (ok) sql = `insert into fbr_replies(comment_id,page_id,post_id,author,comment,reply,published_at,published_by,fb_reply_id) values (${q(d.comment_id)},${q(d.page_id)},${q(d.post_id)},${q(d.author)},${q(d.ctext)},${q(d.send_text)},now(),${q(d.send_who)},${q(r.id)})
 on conflict (comment_id) do update set reply=excluded.reply, published_at=now(), published_by=excluded.published_by, fb_reply_id=excluded.fb_reply_id, error=null;
 update fbr_comments set send_state='sent', send_error=null, answered_fb=true where comment_id=${q(d.comment_id)};`;
else if (/does not exist|error_subcode\\?"?:\s*33\b/i.test(JSON.stringify(fe || r || ''))) {
  // the reader deleted the comment (or the post is gone): nothing to answer, the comment leaves the list
  sql = `update fbr_comments set send_state='gone', answered_fb=true, send_error='Комментарий удалён в Facebook' where comment_id=${q(d.comment_id)};`;
}
else {
  sql = `update fbr_comments set send_state='error', send_error=${q(msg)} where comment_id=${q(d.comment_id)}; update fbr_replies set error=${q(msg)} where comment_id=${q(d.comment_id)};`;
  if (fe && (fe.code === 190 || fe.code === 10 || fe.code === 200 || (fe.code > 200 && fe.code < 300))) sql += ` update fbr_comments set send_state='error', send_error=${q(msg)} where page_id=${q(d.page_id)} and send_state='queued';`;
}
sql += ` insert into fbr_log(page_id,post_id,comment_id,who,text,result) values (${q(d.page_id)},${q(d.post_id)},${q(d.comment_id)},${q(d.send_who)},${q(d.send_text)},${q(ok ? 'published ' + r.id : msg)})`;
return [{ json: { sql } }];
"""
SKIP=Q+r"""
const d = $input.first().json;
return [{ json: { sql: `update fbr_comments set send_state='error', send_error=${q(d.stop)} where comment_id=${q(d.comment_id)}` } }];
"""
DTOK=PSQL+r"""
const rows = $input.all().map(i => i.json).filter(r => r.page_id);
if (!rows.length) return [];
return [{ json: { cmd: psql(`select "internalId", token from "Integration" where "providerIdentifier"='facebook' and "deletedAt" is null and "internalId" in (${rows.map(r => "'" + String(r.page_id).replace(/[^0-9]/g, '') + "'").join(',')})`) } }];
"""
DITEMS=r"""
const out = String($input.first().json.stdout || '');
if ($input.first().json.error || !out.trim()) throw new Error('Postiz tokens not read');
const tok = {}; for (const l of out.split('\n')) { const i = l.indexOf('|'); if (i > 0) tok[l.slice(0, i)] = l.slice(i + 1); }
return $('Due pages').all().map(i => i.json).filter(r => r.page_id).map(r => ({ json: { page_id: r.page_id, token: tok[r.page_id] || '' } }));
"""
NEXTQ="={{ \"select * from fbr_next_send('\" + $('Token').first().json.page + \"', 55)\" }}"
runner=[subtrig('Start',0,100),
 code('Token',TOKEN,660,100),
 pgn('Next',880,100,query=NEXTQ),
 code('Plan',PLAN,1100,100),
 iff('Done?',1320,100,'={{ $json.done }}'),
 pgn('Release',1540,0,query="={{ \"update fbr_send_lock set locked_until=now() where page_id='\" + $json.page + \"'\" }}"),
 {'name':'Wait','type':'n8n-nodes-base.wait','typeVersion':1.1,'position':[1540,200],'webhookId':'fbr-page-wait','parameters':{'amount':'={{ $json.w }}'}},
 iff('Send?',1760,200,'={{ $json.go }}'),
 http('Graph reply',1980,120,"="+G+"{{ $json.target }}/comments",'POST','={{ JSON.stringify({ message: $json.send_text, access_token: $json.token }) }}'),
 code('Result',RESULT,2200,120), pgn('Write',2420,120),
 code('Skip',SKIP,1980,300), pgn('Write skip',2200,300)]
rconns={'Start':{'main':[[C('Token')]]},'Token':{'main':[[C('Next')]]},'Next':{'main':[[C('Plan')]]},'Plan':{'main':[[C('Done?')]]},
 'Done?':{'main':[[C('Release')],[C('Wait')]]},'Wait':{'main':[[C('Send?')]]},'Send?':{'main':[[C('Graph reply')],[C('Skip')]]},'Graph reply':{'main':[[C('Result')]]},'Result':{'main':[[C('Write')]]},'Write':{'main':[[C('Next')]]},
 'Skip':{'main':[[C('Write skip')]]},'Write skip':{'main':[[C('Next')]]}}
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none','saveManualExecutions':False,'executionTimeout':300}
if __name__=='__main__':
    rid=deploy('send_page','Kuts Lab — отправка одной страницы',runner,rconns,st,activate=True)
    disp=[cron('Every minute',0,0,1), subtrig('Run now',0,200),
     pgn('Due pages',220,100,query="select * from fbr_lock_due_pages(55)",executeOnce=True),
     code('Tokens cmd',DTOK,440,100),
     {'name':'Postiz tokens','type':'n8n-nodes-base.ssh','typeVersion':1,'position':[660,100],'credentials':SSH,'parameters':{'authentication':'privateKey','command':'={{ $json.cmd }}','cwd':'/'},'retryOnFail':True,'maxTries':3,'waitBetweenTries':3000},
     code('Items',DITEMS,880,100),
     dict(execwf('Start page senders',1100,60,rid), parameters={'source':'database','workflowId':{'__rl':True,'value':rid,'mode':'id'},'mode':'each','options':{'waitForSubWorkflow':False}})]
    dconns={'Every minute':{'main':[[C('Due pages')]]},'Run now':{'main':[[C('Due pages')]]},'Due pages':{'main':[[C('Tokens cmd')]]},'Tokens cmd':{'main':[[C('Postiz tokens')]]},'Postiz tokens':{'main':[[C('Items')]]},'Items':{'main':[[C('Start page senders')]]}}
    print(rid, deploy('send','Kuts Lab — отправка ответов (диспетчер по страницам)',disp,dconns,st,activate=True))
