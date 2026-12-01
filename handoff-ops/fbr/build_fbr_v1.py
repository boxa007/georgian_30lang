import sys,json,subprocess,os,secrets
sys.path.insert(0,'/home/user/ops')
from n8n import req
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
SSH={'sshPrivateKey':{'id':'TMOWWqrcetg6ELmE','name':'Postiz server SSH'}}
FBKEY={'httpHeaderAuth':{'id':'jAdHzPiooXqzZAQr','name':'FB Reply Assistant webhook key'}}
G='https://graph.facebook.com/v21.0/'
# --- basic auth credential for the page (created once) ---
idf='/home/user/ops/fbr/auth_cred.json'
if not os.path.exists(idf):
    pw=secrets.token_urlsafe(12)
    c=req('POST','/api/v1/credentials',{'name':'FB Comments page login','type':'httpBasicAuth','data':{'user':'manager','password':pw}})
    json.dump({'id':c['id'],'user':'manager','password':pw},open(idf,'w')); os.chmod(idf,0o600)
AUTH={'httpBasicAuth':{'id':json.load(open(idf))['id'],'name':'FB Comments page login'}}
Q="const q = (s) => (s === null || s === undefined) ? 'NULL' : \"'\" + String(s).replace(/\\u0000/g,'').replace(/'/g, \"''\") + \"'\";\nconst num = (s) => /^[0-9_]+$/.test(String(s || '')) ? String(s) : '';\n"
PSQL="const psql = (sql) => 'echo ' + Buffer.from(sql).toString('base64') + \" | base64 -d | sudo -n docker exec -i postiz-postgres sh -c 'psql -U \\\"$POSTGRES_USER\\\" -d \\\"$POSTGRES_DB\\\" -At -F \\\"|\\\" -f -'\";\n"
ROUTE=Q+PSQL+"const KEY = "+json.dumps(json.load(open('/home/user/ops/fbr/auth_cred.json'))['api_key'])+";\n"+r"""
// The page is served in n8n's sandbox (no cookies/basic auth for its requests), so the API checks the key embedded in the password-protected page.
if (String(($input.first().json.headers || {})['x-fbr-key'] || '') !== KEY) return [{ json: { action: 'error', error: 'Нет доступа: обновите страницу.' } }];
const b = $input.first().json.body || {};
const a = String(b.action || '');
const page = num(b.page), post = num(b.post);
const out = { action: a, page, post, body: b };
if (a === 'inbox') out.cmd = psql(`select "internalId", name, token from "Integration" where "providerIdentifier"='facebook' and "deletedAt" is null and disabled=false ${page ? `and "internalId"='${page}'` : ''} order by name`);
else if (a === 'pages') out.cmd = psql(`select "internalId", name, coalesce(picture,'') from "Integration" where "providerIdentifier"='facebook' and "deletedAt" is null and disabled=false order by name`);
else if (['posts','comments','publish'].includes(a)) {
  if (!page) return [{ json: { action: 'error', error: 'Не выбрана страница' } }];
  out.cmd = psql(`select token from "Integration" where "internalId"='${page}' and "providerIdentifier"='facebook' and "deletedAt" is null limit 1`);
}
out.ssh = !!out.cmd;
return [{ json: out }];
"""
WITH=r"""
const r = $('Route').first().json; const s = $input.first().json;
const raw = String(s.stdout || '').trim();
if (r.action === 'pages') return [{ json: { ...r, cmd: undefined, rows: raw } }];
if (r.action === 'inbox') {
  const rows = raw.split('\n').filter(Boolean).map(l => { const i = l.indexOf('|'), j = l.indexOf('|', i + 1); return { page: l.slice(0, i), name: l.slice(i + 1, j), token: l.slice(j + 1) }; }).filter(x => x.token);
  if (!rows.length) return [{ json: { action: 'error', error: 'Нет токенов страниц в Postiz.' } }];
  return rows.map(x => ({ json: { action: 'inbox', page: x.page, name: x.name, token: x.token } }));
}
if (!raw) return [{ json: { action: 'error', error: 'Нет токена этой страницы в Postiz (страница отключена или удалена). Переподключите её в Postiz.' } }];
return [{ json: { ...r, cmd: undefined, token: raw } }];
"""
FBERR=r"""
const fbErr = (e) => { if (!e) return ''; const c = e.code;
  if (c === 190) return 'Токен страницы истёк или отозван. Переподключите страницу в Postiz.';
  if (c === 10 || c === 200 || (c >= 200 && c < 300)) return 'Не хватает прав у приложения Facebook: ' + (e.message || '');
  if (c === 4 || c === 17 || c === 32 || c === 613) return 'Facebook ограничил частоту запросов. Подождите несколько минут.';
  return 'Ошибка Facebook: ' + (e.message || JSON.stringify(e)).slice(0, 200); };
"""
PAGES=r"""
const rows = String($input.first().json.rows || '').split('\n').filter(Boolean).map(l => { const [id, name, pic] = l.split('|'); return { id, name, picture: pic || '' }; });
return [{ json: { ok: true, pages: rows } }];
"""
POSTS=FBERR+r"""
const r = $input.first().json;
if (r.error) return [{ json: { ok: false, error: fbErr(r.error) } }];
return [{ json: { ok: true, posts: (r.data || []).map(p => ({ id: p.id, text: p.message || '', created: p.created_time, url: p.permalink_url })) } }];
"""
CQ=Q+FBERR+r"""
const all = $input.all().map(i => i.json);
const err = all.find(x => x.error);
if (err) return [{ json: { fail: fbErr(err.error), sql: 'select 1 as x' } }];
const list = []; for (const r of all) for (const c of (r.data || [])) list.push(c);
const ids = list.map(c => q(c.id)).join(',');
return [{ json: { list, sql: ids ? `select comment_id, reply, edited, published_at, published_by from fbr_replies where comment_id in (${ids})` : 'select null as comment_id where false' } }];
"""
CMERGE=r"""
const prev = $('Comments prep').first().json;
if (prev.fail) return [{ json: { ok: false, error: prev.fail } }];
const page = $('Route').first().json.page;
const cache = {}; for (const i of $input.all()) if (i.json.comment_id) cache[i.json.comment_id] = i.json;
const comments = prev.list.map(c => {
  const replies = (c.comments && c.comments.data) || [];
  const pageReplied = replies.some(x => x.from && String(x.from.id) === String(page));
  const k = cache[c.id] || {};
  return { id: c.id, author: (c.from && c.from.name) || '', author_id: (c.from && c.from.id) || '', text: c.message || '', created: c.created_time,
    can_comment: c.can_comment !== false, is_page: !!(c.from && String(c.from.id) === String(page)),
    answered: pageReplied || !!k.published_at, reply: k.reply || '', edited: !!k.edited, published_at: k.published_at || null, published_by: k.published_by || '' };
}).filter(c => !c.is_page);
return [{ json: { ok: true, comments } }];
"""
GPREP=Q+r"""
const b = $('Route').first().json.body; const cs = (b.comments || []).filter(c => c && c.id).slice(0, 60);
return [{ json: { cs, postText: String(b.postText || '').slice(0, 6000), page: num(b.page), post: num(b.post) || String(b.post || ''),
  sql: cs.length ? `select comment_id, reply, translation, spam, attention, note from fbr_replies where comment_id in (${cs.map(c => q(c.id)).join(',')}) and (coalesce(reply,'')<>'' or spam)` : 'select null as comment_id where false' } }];
"""
GDEC=r"""
const p = $('Gen prep').first().json; const have = {};
for (const i of $input.all()) if (i.json.comment_id) have[i.json.comment_id] = { reply: i.json.reply || '', translation: i.json.translation || '', spam: !!i.json.spam, attention: !!i.json.attention, note: i.json.note || '' };
const again = !!$('Route').first().json.body.again;
const todo = p.cs.filter(c => again || !have[c.id]).map(c => ({ id: String(c.id), author: String(c.author || ''), text: String(c.text || '') }));
// Half of the replies end with a question about the story, half are a warm thank-you only (shuffled within the batch; a single comment gets a coin flip).
{ const modes = todo.map((_, i) => i % 2 === 0 ? 'question' : 'thanks'); for (let i = modes.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [modes[i], modes[j]] = [modes[j], modes[i]]; }
  if (todo.length === 1) modes[0] = Math.random() < 0.5 ? 'question' : 'thanks'; todo.forEach((c, i) => { c.mode = modes[i]; }); }
const SYS = """+json.dumps(open("/home/user/ops/fbr/prompt_v2.txt").read())+""";
return [{ json: { have, todo, need: todo.length > 0, body: { model: 'gpt-6-luna', reasoning: { effort: 'low' }, max_output_tokens: 8000, text: { format: { type: 'json_object' } },
  input: [ { role: 'system', content: SYS }, { role: 'user', content: JSON.stringify({ postText: p.postText, comments: todo }) } ] } } }];
"""
GSAVE=Q+r"""
const p = $('Gen prep').first().json; const d = $('Gen decide').first().json; const r = $input.first().json;
let replies = null;
try { const t = (r.output || []).filter(o => o.type === 'message').map(o => (o.content || []).map(c => c.text || '').join('')).join(''); replies = JSON.parse(t).replies; } catch (e) {}
if (r.error || !Array.isArray(replies)) return [{ json: { fail: 'Генератор ответов не ответил, попробуйте ещё раз. ' + (r.error ? String(r.error.message || r.error).slice(0, 160) : ''), sql: 'select 1 as x' } }];
const by = {}; for (const c of p.cs) by[c.id] = c;
const again = !!$('Route').first().json.body.again;
const ok = replies.filter(x => x && x.id && by[x.id] && (x.reply || x.spam));
const vals = ok.map(x => `(${q(x.id)},${q(p.page)},${q(p.post)},${q(by[x.id].author)},${q(by[x.id].text)},${q(x.spam ? '' : x.reply)},now(),${q(x.translation_ru || '')},${x.spam ? 'true' : 'false'},${x.attention ? 'true' : 'false'},${q(x.note || '')},${q(x.lang || '')})`);
const out = { ...d.have }; for (const x of ok) out[x.id] = { reply: x.spam ? '' : (x.reply || ''), translation: x.translation_ru || '', spam: !!x.spam, attention: !!x.attention, note: x.note || '' };
return [{ json: { out, sql: vals.length ? `insert into fbr_replies(comment_id,page_id,post_id,author,comment,reply,generated_at,translation,spam,attention,note,lang) values ${vals.join(',')}
 on conflict (comment_id) do update set reply=case when fbr_replies.edited and not ${again ? 'true' : 'false'} then fbr_replies.reply else excluded.reply end, edited=case when ${again ? 'true' : 'false'} then false else fbr_replies.edited end,
 translation=excluded.translation, spam=excluded.spam, attention=excluded.attention, note=excluded.note, lang=excluded.lang, generated_at=now() returning comment_id` : 'select 1 as x' } }];
"""
GOUT=r"""
const s = $('Gen save prep').isExecuted ? $('Gen save prep').first().json : null;
if (s && s.fail) return [{ json: { ok: false, error: s.fail } }];
return [{ json: { ok: true, replies: s ? s.out : $('Gen decide').first().json.have } }];
"""
SAVE=Q+r"""
const b = $('Route').first().json.body;
if (!b.comment_id) return [{ json: { sql: 'select 1 as x' } }];
return [{ json: { sql: `insert into fbr_replies(comment_id,page_id,post_id,author,comment,reply,edited,generated_at) values (${q(b.comment_id)},${q(num(b.page))},${q(b.post)},${q(b.author)},${q(b.text)},${q(b.reply)},true,now())
 on conflict (comment_id) do update set reply=excluded.reply, edited=true` } }];
"""
PPREP=Q+r"""
const r = $input.first().json; const b = r.body;
return [{ json: { ...r, sql: `select (select v from fbr_config where k='publish_enabled') en, coalesce((select v from fbr_config where k='max_per_min'),'3')::int mx,
 extract(epoch from (select max(published_at) from fbr_replies where page_id=${q(r.page)}))::float last,
 (select count(*) from fbr_replies where page_id=${q(r.page)} and published_at > now() - interval '60 seconds')::int cnt,
 extract(epoch from (select min(published_at) from (select published_at from fbr_replies where page_id=${q(r.page)} and published_at > now() - interval '60 seconds') z))::float oldest,
 (select published_at is not null from fbr_replies where comment_id=${q(b.comment_id)}) already, extract(epoch from now())::float now` } }];
"""
PDEC=r"""
const r = $('Pub prep').first().json; const s = $input.first().json; const b = r.body;
const text = String(b.text || '').trim();
let stop = '';
if (s.en !== 'true') stop = 'Публикация пока выключена (режим «только копировать»). Включается после проверки владельцем.';
else if (s.already) stop = 'На этот комментарий уже опубликован ответ.';
else if (!text) stop = 'Пустой ответ.';
else if (b.can_comment === false) stop = 'Facebook не разрешает отвечать на этот комментарий.';
let wait = 0;
if (s.last) wait = Math.max(0, s.last + 10 - s.now); // the page spaces replies of one Facebook page 10–30 s; the server guarantees at least 10 s per page
if (s.cnt >= s.mx && s.oldest) wait = Math.max(wait, s.oldest + 61 - s.now);
return [{ json: { stop, wait: Math.ceil(wait), token: r.token, comment_id: String(b.comment_id), text, page: r.page, post: String(b.post || ''), who: String(b.who || '').slice(0, 60), author: b.author, ctext: b.ctext } }];
"""
PRES=Q+FBERR+r"""
const d = $('Pub decide').first().json; const r = $input.first().json;
const ok = !!(r && r.id) && !r.error;
const msg = ok ? 'ok' : fbErr(r.error || { message: JSON.stringify(r).slice(0, 200) });
const sql = (ok ? `insert into fbr_replies(comment_id,page_id,post_id,author,comment,reply,published_at,published_by,fb_reply_id) values (${q(d.comment_id)},${q(d.page)},${q(d.post)},${q(d.author)},${q(d.ctext)},${q(d.text)},now(),${q(d.who)},${q(r.id)})
 on conflict (comment_id) do update set reply=excluded.reply, published_at=now(), published_by=excluded.published_by, fb_reply_id=excluded.fb_reply_id, error=null;` : `update fbr_replies set error=${q(msg)} where comment_id=${q(d.comment_id)};`)
 + ` insert into fbr_log(page_id,post_id,comment_id,who,text,result) values (${q(d.page)},${q(d.post)},${q(d.comment_id)},${q(d.who)},${q(d.text)},${q(ok ? 'published ' + r.id : msg)})`;
return [{ json: { sql, resp: ok ? { ok: true, waited: d.wait } : { ok: false, error: msg } } }];
"""

INBOX_COLLECT = Q + FBERR + r"""
// all items = one Graph response per page (posts with nested comments)
const metas = $('Action').all().map(i => i.json);
const res = $input.all().map(i => i.json);
const groups = [], errors = [], ids = [];
res.forEach((r, k) => {
  const m = metas[k] || {};
  if (r.error) { errors.push(m.name + ': ' + fbErr(r.error)); return; }
  for (const p of (r.data || [])) {
    const cs = ((p.comments && p.comments.data) || []).filter(c => !(c.from && String(c.from.id) === String(m.page)))
      .filter(c => !(((c.comments && c.comments.data) || []).some(x => x.from && String(x.from.id) === String(m.page))))
      .map(c => ({ id: c.id, author: (c.from && c.from.name) || '', text: c.message || '', created: c.created_time, can_comment: c.can_comment !== false }));
    if (!cs.length) continue;
    cs.forEach(c => ids.push(q(c.id)));
    groups.push({ page: m.page, page_name: m.name, post: { id: p.id, text: p.message || '', url: p.permalink_url, created: p.created_time }, comments: cs });
  }
});
return [{ json: { groups, errors, sql: ids.length ? `select comment_id, reply, edited, published_at, translation, spam, attention, note from fbr_replies where comment_id in (${ids.join(',')})` : 'select null as comment_id where false' } }];
"""
INBOX_OUT = r"""
const d = $('Inbox collect').first().json; const cache = {};
for (const i of $input.all()) if (i.json.comment_id) cache[i.json.comment_id] = i.json;
const groups = d.groups.map(g => ({ ...g, comments: g.comments.filter(c => !(cache[c.id] && cache[c.id].published_at)).map(c => { const k = cache[c.id] || {}; return { ...c, reply: k.reply || '', edited: !!k.edited, translation: k.translation || '', spam: !!k.spam, attention: !!k.attention, note: k.note || '' }; }) }))
  .filter(g => g.comments.length).sort((a, b) => String(b.post.created).localeCompare(String(a.post.created)));
return [{ json: { ok: true, groups, errors: d.errors, total: groups.reduce((n, g) => n + g.comments.length, 0) } }];
"""

def code(n,js,x,y,**kw):
    d={'name':n,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x,y],'parameters':{'jsCode':js}}; d.update(kw); return d
def pgn(n,x,y,**kw):
    d={'name':n,'type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[x,y],'credentials':PG,'parameters':{'operation':'executeQuery','query':'={{ $json.sql }}','options':{}},'alwaysOutputData':True}; d.update(kw); return d
def http(n,x,y,url,method='GET',body=None,extra=None):
    p={'method':method,'url':url,'options':{'timeout':60000}}
    if body: p.update({'sendBody':True,'specifyBody':'json','jsonBody':body})
    if extra: p['options'].update(extra)
    return {'name':n,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x,y],'parameters':p,'onError':'continueRegularOutput'}
def resp(n,x,y,expr):
    return {'name':n,'type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[x,y],'parameters':{'respondWith':'json','responseBody':expr,'options':{'responseHeaders':{'entries':[{'name':'Cache-Control','value':'no-store'},{'name':'Access-Control-Allow-Origin','value':'*'}]}}}}
def iff(n,x,y,expr):
    return {'name':n,'type':'n8n-nodes-base.if','typeVersion':2.2,'position':[x,y],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':n,'leftValue':expr,'rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}}}
ACTIONS=['pages','posts','comments','generate','save','publish','error','inbox']
switch={'name':'Action','type':'n8n-nodes-base.switch','typeVersion':3.2,'position':[1100,300],'parameters':{'rules':{'values':[
  {'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'strict'},'conditions':[{'leftValue':'={{ $json.action }}','rightValue':a,'operator':{'type':'string','operation':'equals'}}],'combinator':'and'},'renameOutput':True,'outputKey':a} for a in ACTIONS]},'options':{'fallbackOutput':'extra'}}}
HTML=open('/home/user/ops/fbr/fbr.html').read().replace('__FBR_KEY__',json.load(open('/home/user/ops/fbr/auth_cred.json'))['api_key'])
assert '{{' not in HTML
nodes=[
 {'name':'Page','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':'fbr','credentials':AUTH,'parameters':{'httpMethod':'GET','path':'fbr','authentication':'basicAuth','responseMode':'responseNode','options':{}}},
 {'name':'Send page','type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[220,0],'parameters':{'respondWith':'text','responseBody':HTML,'options':{'responseHeaders':{'entries':[{'name':'Content-Type','value':'text/html; charset=utf-8'},{'name':'Cache-Control','value':'no-store'}]}}}},
 {'name':'API','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,300],'webhookId':'fbr-api','parameters':{'httpMethod':'POST','path':'fbr-api','responseMode':'responseNode','options':{'allowedOrigins':'*'}}},
 code('Route',ROUTE,220,300),
 iff('Needs Postiz?',440,300,'={{ $json.ssh }}'),
 {'name':'Postiz DB','type':'n8n-nodes-base.ssh','typeVersion':1,'position':[660,220],'credentials':SSH,'parameters':{'authentication':'privateKey','command':'={{ $json.cmd }}','cwd':'/'},'onError':'continueRegularOutput'},
 code('With token',WITH,880,220),
 switch,
 code('Pages out',PAGES,1320,0), resp('R pages',1540,0,'={{ JSON.stringify($json) }}'),
 http('Graph posts',1320,120,"="+G+"{{ $json.page }}/posts?fields=id,message,created_time,permalink_url&limit=20&access_token={{ $json.token }}"),
 code('Posts out',POSTS,1540,120), resp('R posts',1760,120,'={{ JSON.stringify($json) }}'),
 http('Graph comments',1320,240,"="+G+"{{ $json.post }}/comments?fields=id,message,from{id,name},created_time,can_comment,comments.limit(50){id,from{id}}&order=reverse_chronological&limit=100&access_token={{ $json.token }}",
      extra={'pagination':{'pagination':{'paginationMode':'responseContainsNextURL','nextURL':'={{ $response.body.paging && $response.body.paging.next }}','paginationCompleteWhen':'other','completeExpression':'={{ !($response.body.paging && $response.body.paging.next) }}','limitPagesFetched':True,'maxRequests':5}}}),
 code('Comments prep',CQ,1540,240), pgn('Cache read',1760,240), code('Comments out',CMERGE,1980,240), resp('R comments',2200,240,'={{ JSON.stringify($json) }}'),
 code('Gen prep',GPREP,1320,380), pgn('Gen cache',1540,380), code('Gen decide',GDEC,1760,380), iff('Need AI?',1980,380,'={{ $json.need }}'),
 {'name':'FB Reply Assistant','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[2200,320],'credentials':{'openAiApi':{'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}},'onError':'continueRegularOutput','retryOnFail':True,'maxTries':2,'waitBetweenTries':2000,
  'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':120000}}},
 code('Gen save prep',GSAVE,2420,320), pgn('Gen save',2640,320), code('Gen out',GOUT,2860,380), resp('R gen',3080,380,'={{ JSON.stringify($json) }}'),
 code('Save prep',SAVE,1320,500), pgn('Save',1540,500), resp('R save',1760,500,'={{ JSON.stringify({ ok: true }) }}'),
 code('Pub prep',PPREP,1320,620), pgn('Pub check',1540,620), code('Pub decide',PDEC,1760,620), iff('Can publish?',1980,620,"={{ !$json.stop }}"),
 {'name':'Pause','type':'n8n-nodes-base.wait','typeVersion':1.1,'position':[2200,560],'webhookId':'fbr-wait','parameters':{'amount':'={{ $json.wait }}'}},
 http('Graph reply',2420,560,"="+G+"{{ $('Pub decide').first().json.comment_id }}/comments",'POST',
      '={{ JSON.stringify({ message: $("Pub decide").first().json.text, access_token: $("Pub decide").first().json.token }) }}'),
 code('Pub result',PRES,2640,560), pgn('Pub log',2860,560), resp('R pub',3080,560,"={{ JSON.stringify($('Pub result').first().json.resp) }}"),
 resp('R stop',2200,700,"={{ JSON.stringify({ ok: false, error: $json.stop }) }}"),
 http('Graph inbox',1320,920,"="+G+"{{ $json.page }}/posts?fields=id,message,created_time,permalink_url,comments.limit(100).order(reverse_chronological){id,message,from{id,name},created_time,can_comment,comments.limit(50){from{id}}}&limit=25&access_token={{ $json.token }}"),
 code('Inbox collect',INBOX_COLLECT,1540,920), pgn('Inbox cache',1760,920), code('Inbox out',INBOX_OUT,1980,920), resp('R inbox',2200,920,'={{ JSON.stringify($json) }}'),
 resp('R error',1320,800,"={{ JSON.stringify({ ok: false, error: $json.error || 'Неизвестное действие' }) }}"),
]
C=lambda b,i=0:{'node':b,'type':'main','index':i}
conns={'Page':{'main':[[C('Send page')]]},'API':{'main':[[C('Route')]]},'Route':{'main':[[C('Needs Postiz?')]]},
 'Needs Postiz?':{'main':[[C('Postiz DB')],[C('Action')]]},'Postiz DB':{'main':[[C('With token')]]},'With token':{'main':[[C('Action')]]},
 'Action':{'main':[[C('Pages out')],[C('Graph posts')],[C('Graph comments')],[C('Gen prep')],[C('Save prep')],[C('Pub prep')],[C('R error')],[C('Graph inbox')],[C('R error')]]},'Graph inbox':{'main':[[C('Inbox collect')]]},'Inbox collect':{'main':[[C('Inbox cache')]]},'Inbox cache':{'main':[[C('Inbox out')]]},'Inbox out':{'main':[[C('R inbox')]]},
 'Pages out':{'main':[[C('R pages')]]},'Graph posts':{'main':[[C('Posts out')]]},'Posts out':{'main':[[C('R posts')]]},
 'Graph comments':{'main':[[C('Comments prep')]]},'Comments prep':{'main':[[C('Cache read')]]},'Cache read':{'main':[[C('Comments out')]]},'Comments out':{'main':[[C('R comments')]]},
 'Gen prep':{'main':[[C('Gen cache')]]},'Gen cache':{'main':[[C('Gen decide')]]},'Gen decide':{'main':[[C('Need AI?')]]},'Need AI?':{'main':[[C('FB Reply Assistant')],[C('Gen out')]]},
 'FB Reply Assistant':{'main':[[C('Gen save prep')]]},'Gen save prep':{'main':[[C('Gen save')]]},'Gen save':{'main':[[C('Gen out')]]},'Gen out':{'main':[[C('R gen')]]},
 'Save prep':{'main':[[C('Save')]]},'Save':{'main':[[C('R save')]]},
 'Pub prep':{'main':[[C('Pub check')]]},'Pub check':{'main':[[C('Pub decide')]]},'Pub decide':{'main':[[C('Can publish?')]]},'Can publish?':{'main':[[C('Pause')],[C('R stop')]]},
 'Pause':{'main':[[C('Graph reply')]]},'Graph reply':{'main':[[C('Pub result')]]},'Pub result':{'main':[[C('Pub log')]]},'Pub log':{'main':[[C('R pub')]]}}
name='FB Comments — страница ответов на комментарии (fbr)'
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none','saveManualExecutions':False,'executionTimeout':300}
for n in nodes:
    if n['type'].endswith('.code'):
        open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
        r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,(n['name'],r.stderr)
wf_idf='/home/user/ops/fbr/wf_id.txt'
if os.path.exists(wf_idf):
    wid=open(wf_idf).read().strip(); req('PUT','/api/v1/workflows/'+wid,{'name':name,'nodes':nodes,'connections':conns,'settings':st})
else:
    wid=req('POST','/api/v1/workflows',{'name':name,'nodes':nodes,'connections':conns,'settings':st})['id']; open(wf_idf,'w').write(wid)
print(wid, req('POST',f'/api/v1/workflows/{wid}/activate')['active'])
