# Kuts Lab collector: every 5 min pulls the latest posts of every Facebook page in Postiz with comments and reply threads into Postgres.
from common import *
FIELDS="id,message,from{id,name},created_time,can_comment,comments.limit(50){id,message,from{id,name},created_time,can_comment}"
TOK=PSQL+r"""
return [{ json: { cmd: psql(`select "internalId", token, name, coalesce(picture,'') from "Integration" where "providerIdentifier"='facebook' and "deletedAt" is null and disabled=false order by name`) } }];
"""
PAGES=r"""
const raw = String($input.first().json.stdout || '').trim();
const out = []; const seen = {};
for (const l of raw.split('\n')) { if (!l) continue; const a = l.split('|'); if (!a[0] || !a[1] || seen[a[0]]) continue; seen[a[0]] = 1; out.push({ json: { page: a[0], token: a[1], name: a[2] || '', picture: a.slice(3).join('|') } }); }
return out;
"""
# shared: turns one post's comment list (top-level with nested replies) into rows; works out which messages still need our answer
ROWS=r"""
function rowsOf(page, postId, comments) {
  const rows = [];
  for (const c of comments || []) {
    const fromId = c.from && String(c.from.id);
    const topPage = fromId === String(page);
    const reps = ((c.comments && c.comments.data) || []).slice().sort((a, b) => String(a.created_time).localeCompare(String(b.created_time)));
    const pageTimes = reps.filter(r => r.from && String(r.from.id) === String(page)).map(r => String(r.created_time));
    rows.push({ id: c.id, page, post: postId, parent: null, author: (c.from && c.from.name) || '', author_id: fromId || '', text: c.message || '', created: c.created_time,
      can: c.can_comment !== false, is_page: topPage, answered: topPage || pageTimes.length > 0 });
    for (const r of reps) {
      const rp = !!(r.from && String(r.from.id) === String(page)); const t = String(r.created_time);
      // a reader's reply inside a thread needs us only if the page already took part in the thread before it and has not answered after it
      const answered = rp || !pageTimes.some(x => x < t) || pageTimes.some(x => x > t);
      rows.push({ id: r.id, page, post: postId, parent: c.id, author: (r.from && r.from.name) || '', author_id: (r.from && r.from.id) || '', text: r.message || '', created: r.created_time,
        can: c.can_comment !== false, is_page: rp, answered });
    }
  }
  return rows;
}
function sqlOf(all) {
  const out = []; const seen = {}; const rows = all.filter(r => !seen[r.id] && (seen[r.id] = 1));
  for (let i = 0; i < rows.length; i += 400) {
    const v = rows.slice(i, i + 400).map(r => `(${q(r.id)},${q(r.page)},${q(r.post)},${q(r.parent)},${q(r.author)},${q(r.author_id)},${q(r.text)},${q(r.created)},${!!r.can},${!!r.is_page},${!!r.answered})`);
    out.push(`insert into fbr_comments(comment_id,page_id,post_id,parent_id,author,author_id,text,created_time,can_comment,is_page,answered_fb) values ${v.join(',')}
 on conflict (comment_id) do update set text=excluded.text, author=excluded.author, can_comment=excluded.can_comment, is_page=excluded.is_page, parent_id=excluded.parent_id, answered_fb=excluded.answered_fb, last_seen=now()`);
  }
  return out;
}
"""
COLLECT=Q+FBERR+ROWS+r"""
const metas = $('Pages').all().map(i => i.json); const res = $input.all().map(i => i.json);
const sql = []; const rows = []; const posts = []; const pageVals = [];
res.forEach((r, k) => {
  const m = metas[k] || {};
  if (!m.page) return;
  const err = r.error ? fbErr(r.error.error || r.error) : '';
  pageVals.push(`(${q(m.page)},${q(m.name)},${q(m.picture)},true,now(),${err ? 'null' : 'now()'},${q(err || null)})`);
  if (err) return;
  for (const p of (r.data || [])) {
    posts.push(`(${q(p.id)},${q(m.page)},${q(p.message || '')},${q(p.permalink_url || '')},${q(p.created_time)})`);
    for (const x of rowsOf(m.page, p.id, (p.comments && p.comments.data) || [])) rows.push(x);
  }
});
if (pageVals.length) {
  sql.push(`insert into fbr_pages(page_id,name,picture,active,synced_at,collected_at,collect_error) values ${pageVals.join(',')}
 on conflict (page_id) do update set name=excluded.name, picture=excluded.picture, active=true, synced_at=now(), collected_at=coalesce(excluded.collected_at, fbr_pages.collected_at), collect_error=excluded.collect_error`);
  sql.push(`update fbr_pages set active=false where page_id not in (${metas.map(m => q(m.page)).join(',')})`);
}
{ const sp = {}; for (let i = posts.length - 1; i >= 0; i--) { const k = posts[i].slice(0, posts[i].indexOf(',')); if (sp[k]) posts.splice(i, 1); else sp[k] = 1; } }
for (let i = 0; i < posts.length; i += 300) sql.push(`insert into fbr_posts(post_id,page_id,text,url,created_time) values ${posts.slice(i, i + 300).join(',')} on conflict (post_id) do update set text=excluded.text, url=excluded.url, seen_at=now()`);
for (const s of sqlOf(rows)) sql.push(s);
return sql.map(s => ({ json: { sql: s } }));
"""
# posts with more than 100 comments in the last 7 days get a full paged fetch
BIG=r"""
const metas = $('Pages').all().map(i => i.json); const res = $input.all().map(i => i.json); const out = [];
const weekAgo = new Date(Date.now() - 7 * 864e5).toISOString();
res.forEach((r, k) => { const m = metas[k] || {}; if (r.error || !m.page) return;
  for (const p of (r.data || [])) { const tot = p.comments && p.comments.summary && p.comments.summary.total_count;
    if (tot > 100 && String(p.created_time) > weekAgo) out.push({ json: { page: m.page, post: p.id, token: m.token } }); } });
return out;
"""
BIGROWS=Q+ROWS+r"""
const bigs = $('Big posts').all().map(i => i.json); const bySuffix = {};
for (const b of bigs) bySuffix[String(b.post).split('_').pop()] = b;
const groups = {};
for (const it of $input.all()) { const r = it.json; if (r.error) continue;
  for (const c of (r.data || [])) { const b = bySuffix[String(c.id).split('_')[0]]; if (!b) continue; (groups[b.post] = groups[b.post] || { b, cs: [] }).cs.push(c); } }
const rows = []; for (const k in groups) for (const x of rowsOf(groups[k].b.page, k, groups[k].cs)) rows.push(x);
return sqlOf(rows).map(s => ({ json: { sql: s } }));
"""
nodes=[cron('Every 5 min',0,0,30), subtrig('Run now',0,200),
 {'name':'Postiz tokens','type':'n8n-nodes-base.ssh','typeVersion':1,'position':[440,100],'credentials':SSH,'parameters':{'authentication':'privateKey','command':'={{ $json.cmd }}','cwd':'/'}},
 code('Tokens cmd',TOK,220,100,executeOnce=True),
 code('Pages',PAGES,660,100),
 http('Graph inbox',880,100,"="+G+"{{ $json.page }}/posts?fields=id,message,created_time,permalink_url,comments.limit(100).summary(true).order(reverse_chronological){"+FIELDS+"}&limit=50&access_token={{ $json.token }}",
      extra={'batching':{'batch':{'batchSize':5,'batchInterval':300}},'timeout':90000}),
 code('Collect',COLLECT,1100,0), pgn('Write',1320,0),
 code('Big posts',BIG,1100,220),
 http('Graph big post',1320,220,"="+G+"{{ $json.post }}/comments?fields="+FIELDS+"&order=reverse_chronological&limit=100&access_token={{ $json.token }}",
      extra={'pagination':{'pagination':{'paginationMode':'responseContainsNextURL','nextURL':'={{ $response.body.paging && $response.body.paging.next }}','paginationCompleteWhen':'other','completeExpression':'={{ !($response.body.paging && $response.body.paging.next) }}','limitPagesFetched':True,'maxRequests':10}}}),
 code('Big rows',BIGROWS,1540,220), pgn('Write big',1760,220)]
conns={'Every 5 min':{'main':[[C('Tokens cmd')]]},'Run now':{'main':[[C('Tokens cmd')]]},'Tokens cmd':{'main':[[C('Postiz tokens')]]},'Postiz tokens':{'main':[[C('Pages')]]},
 'Pages':{'main':[[C('Graph inbox')]]},'Graph inbox':{'main':[[C('Collect'),C('Big posts')]]},'Collect':{'main':[[C('Write')]]},
 'Big posts':{'main':[[C('Graph big post')]]},'Graph big post':{'main':[[C('Big rows')]]},'Big rows':{'main':[[C('Write big')]]}}
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'none','saveManualExecutions':False,'executionTimeout':280}
if __name__=='__main__':
    print(deploy('collect','Kuts Lab — сборщик комментариев (каждые 30 мин + по кнопке «Обновить»)',nodes,conns,st, activate=('--on' in sys.argv)))
