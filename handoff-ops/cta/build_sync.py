import json,sys,subprocess
sys.path.insert(0,'/home/user/ops')
from n8n import req
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
BR={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
BUILD = r"""
const q = (s) => (s === null || s === undefined || s === '') ? 'NULL' : "'" + String(s).replace(/'/g, "''") + "'";
const keyOf = (u) => String(u || '').trim().toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '').replace(/[?#].*$/, '').replace(/\/+$/, '');
const val = (v) => { while (Array.isArray(v)) v = v[0]; return (v && typeof v === 'object') ? (v.value || v.url || '') : (v || ''); };
const L = { russian:'ru', ukrainian:'uk', english:'en', germany:'de', german:'de', france:'fr', french:'fr', spanish:'es', portuguese:'pt', romunian:'ro', romanian:'ro', hungerian:'hu', hungarian:'hu', czech:'cs', polish:'pl', italian:'it', bulgarian:'bg', turkish:'tr' };
const rows = new Map();
for (const it of $input.all()) {
  const tbl = it.json.__table || null;
  for (const r of (it.json.results || [])) {
    const u = String(r['blog_url-4'] || '').trim(); const k = keyOf(u);
    if (!k || !/^https?:/i.test(u)) continue;
    const fbPost = String(r['fb_post_url'] || '').trim();
    rows.set(k, `(${q(k)},${q(u)},${q(L[String(val(r.lang)).toLowerCase()] || null)},${q(String(r['FB Page URL'] || '').trim())},${q(/^https?:/i.test(fbPost) ? fbPost : null)},${r.id})`);
  }
}
if (!rows.size) return [{ json: { sql: 'select 0 as n' } }];
const sql = `with src(post_key,url,lang,fb_page_url,fb_post_url,br_row) as (values ${[...rows.values()].join(',')}),
ins as (insert into cta_posts(post_key,url,lang,fb_page_url,fb_post_url,br_row)
 select post_key,url,lang,fb_page_url,fb_post_url,br_row from src
 on conflict (post_key) do update set fb_page_url=coalesce(excluded.fb_page_url, cta_posts.fb_page_url),
   fb_post_url=coalesce(excluded.fb_post_url, cta_posts.fb_post_url), br_row=excluded.br_row,
   lang=coalesce(cta_posts.lang, excluded.lang), updated_at=now()
 where cta_posts.fb_page_url is distinct from coalesce(excluded.fb_page_url, cta_posts.fb_page_url)
    or cta_posts.fb_post_url is distinct from coalesce(excluded.fb_post_url, cta_posts.fb_post_url)
    or cta_posts.br_row is distinct from excluded.br_row
 returning 1)
select ${rows.size} as seen, (select count(*) from ins)::int as changed`;
return [{ json: { sql } }];
"""

VJS = r"""
const q = (s) => (s === null || s === undefined) ? 'NULL' : "'" + String(s).replace(/'/g, "''") + "'";
const val = (v) => { while (Array.isArray(v)) v = v[0]; return (v && typeof v === 'object') ? (v.value ?? '') : (v ?? ''); };
const on = (v) => { v = val(v); return v === true || /^(true|1|да|yes|y|вкл|on|\+)$/i.test(String(v).trim()); };
const rows = [];
for (const it of $input.all()) for (const r of (it.json.results || [])) {
  const nr = parseInt(val(r.nr)); const lang = String(val(r.lang) || '').trim().toLowerCase();
  const title = String(val(r.title) || '').trim(), body = String(val(r.body) || '').trim();
  if (!nr || !lang || !title || !body) continue;
  rows.push(`(${q(lang)},${nr},${q(title)},${q(body)},${on(r.active) ? 'true' : 'false'})`);
}
if (!rows.length) return [{ json: { sql: 'select 0 as n' } }];
return [{ json: { sql: `with src(lang,nr,title,body,active) as (values ${rows.join(',')}),
up as (insert into cta_variants(lang,nr,title,body,active) select * from src
  on conflict (lang,nr) do update set title=excluded.title, body=excluded.body, active=excluded.active returning 1),
del as (delete from cta_variants v where not exists (select 1 from src where src.lang=v.lang and src.nr=v.nr) returning 1)
select (select count(*) from up)::int as upserted, (select count(*) from del)::int as removed` } }];
"""


STATJS = r"""
const val = (v) => { while (Array.isArray(v)) v = v[0]; return (v && typeof v === 'object') ? (v.value ?? '') : (v ?? ''); };
const tot = {}; for (const i of $input.all()) if (i.json.lang) tot[i.json.lang + '|' + i.json.nr] = i.json;
const rows = []; for (const it of $('Rows 971').all()) for (const r of (it.json.results || [])) rows.push(r);
if (!rows.length) return [];
const keys = Object.keys(rows[0]);
const find = (...names) => keys.find(k => names.includes(k.trim().toLowerCase()));
const F = { views: find('показы', 'views', 'просмотры'), copies: find('комментарий скопирован', 'скопирован', 'скопировано', 'копирования', 'copies'), clicks: find('переход в фб', 'переход в fb', 'переходы в фб', 'переходы', 'клики', 'clicks'), ctr: find('стр', 'ctr', 'ctr %', 'стр %') };
if (!F.views && !F.copies && !F.clicks && !F.ctr) return [];
const items = rows.map(r => {
  const t = tot[String(val(r.lang)).trim().toLowerCase() + '|' + parseInt(val(r.nr))] || { views: 0, copies: 0, clicks: 0 };
  const o = { id: r.id }; const v = +t.views, c = +t.clicks;
  if (F.views) o[F.views] = String(v); if (F.copies) o[F.copies] = String(+t.copies); if (F.clicks) o[F.clicks] = String(c);
  if (F.ctr) { let dp = 2; try { const f = $('Fields 971').all().map(i => i.json).find(x => x.name === F.ctr); if (f && f.type === 'number') dp = +f.number_decimal_places || 0; } catch (e) {}
    o[F.ctr] = v ? (100 * c / v).toFixed(dp) : (0).toFixed(dp); }
  return o;
});
return [{ json: { body: { items } } }];
"""

nodes=[
 {'name':'Every 10 min','type':'n8n-nodes-base.scheduleTrigger','typeVersion':1.2,'position':[0,0],'parameters':{'rule':{'interval':[{'field':'minutes','minutesInterval':10}]}}},
 {'name':'Tables','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[220,0],'credentials':PG,'parameters':{'operation':'executeQuery','query':"select distinct table_id::int as t from jobs where type like '4parts%' order by 1",'options':{}}},
 {'name':'Rows','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[440,0],'credentials':BR,'onError':'continueRegularOutput',
  'parameters':{'url':"=https://kuts.air2.top:8443/api/database/rows/table/{{ $json.t }}/",'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth',
   'sendQuery':True,'queryParameters':{'parameters':[{'name':'user_field_names','value':'true'},{'name':'size','value':'200'},{'name':'include','value':'blog_url-4,FB Page URL,fb_post_url,lang'}]},
   'options':{'timeout':60000,'pagination':{'pagination':{'parameters':{'parameters':[{'type':'qs','name':'page','value':'={{ $pageCount + 1 }}'}]},'paginationCompleteWhen':'other','completeExpression':'={{ !$response.body.next }}','limitPagesFetched':True,'maxRequests':60,'requestInterval':200}}}}},
 {'name':'Build upsert','type':'n8n-nodes-base.code','typeVersion':2,'position':[660,0],'parameters':{'jsCode':BUILD}},
 {'name':'Variants 971','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[440,220],'credentials':BR,'onError':'continueRegularOutput',
  'parameters':{'url':'https://kuts.air2.top:8443/api/database/rows/table/971/','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth',
   'sendQuery':True,'queryParameters':{'parameters':[{'name':'user_field_names','value':'true'},{'name':'size','value':'200'}]},'options':{'timeout':60000}}},
 {'name':'Build variants','type':'n8n-nodes-base.code','typeVersion':2,'position':[660,220],'parameters':{'jsCode':VJS}},
 {'name':'Upsert variants','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[880,220],'credentials':PG,'parameters':{'operation':'executeQuery','query':'={{ $json.sql }}','options':{}}},
 {'name':'Rows 971','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[220,420],'credentials':BR,'onError':'continueRegularOutput',
  'parameters':{'url':'https://kuts.air2.top:8443/api/database/rows/table/971/','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','sendQuery':True,'queryParameters':{'parameters':[{'name':'user_field_names','value':'true'},{'name':'size','value':'200'}]},'options':{'timeout':60000}}},
 {'name':'Fields 971','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[330,520],'credentials':BR,'executeOnce':True,'onError':'continueRegularOutput',
  'parameters':{'url':'https://kuts.air2.top:8443/api/database/fields/table/971/','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':30000}}},
 {'name':'CTA totals','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[440,420],'credentials':PG,'executeOnce':True,'alwaysOutputData':True,'parameters':{'operation':'executeQuery','query':"select lang, variant as nr, count(*) filter (where event='view') views, count(*) filter (where event='copy') copies, count(*) filter (where event='click') clicks from cta_events where variant > 0 group by 1,2",'options':{}}},
 {'name':'Stats 971','type':'n8n-nodes-base.code','typeVersion':2,'position':[660,420],'parameters':{'jsCode':STATJS}},
 {'name':'Write 971','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[880,420],'credentials':BR,'onError':'continueRegularOutput',
  'parameters':{'method':'PATCH','url':'https://kuts.air2.top:8443/api/database/rows/table/971/batch/?user_field_names=true','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':60000}}},
 {'name':'Upsert','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[880,0],'credentials':PG,'parameters':{'operation':'executeQuery','query':'={{ $json.sql }}','options':{}}},
]
C=lambda b:{'node':b,'type':'main','index':0}
conns={'Every 10 min':{'main':[[C('Tables'),C('Rows 971')]]},'Rows 971':{'main':[[C('Fields 971')]]},'Fields 971':{'main':[[C('CTA totals')]]},'CTA totals':{'main':[[C('Stats 971')]]},'Stats 971':{'main':[[C('Write 971')]]},'Tables':{'main':[[C('Rows')]]},'Rows':{'main':[[C('Build upsert')]]},'Build upsert':{'main':[[C('Upsert')]]}}
name='FB Comment CTA — sync fb_post_url (Baserow → Postgres, 10 мин)'
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'all','executionTimeout':900}
open('/tmp/x.js','w').write('async function f(){'+BUILD+'\n}'+'async function g(){'+VJS+'\n}')
assert subprocess.run(['node','--check','/tmp/x.js']).returncode==0
nodes=[n for n in nodes if n['name'] not in ('Variants 971','Build variants','Upsert variants')]
import subprocess as _sp
open('/tmp/z.js','w').write('async function f(){'+STATJS+'\n}'); assert _sp.run(['node','--check','/tmp/z.js']).returncode==0
wid='5YyViCVrNnTyv7jQ'; req('PUT','/api/v1/workflows/'+wid,{'name':name,'nodes':nodes,'connections':conns,'settings':st})
print(wid)
