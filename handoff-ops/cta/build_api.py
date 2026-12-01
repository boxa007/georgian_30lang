import json,sys
sys.path.insert(0,'/home/user/ops')
from n8n import req
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
AI={'openAiApi':{'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}}
COMMON = r"""
const q = (s) => (s === null || s === undefined) ? 'NULL' : "'" + String(s).replace(/\u0000/g, '').replace(/'/g, "''") + "'";
const keyOf = (u) => String(u || '').trim().toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '').replace(/[?#].*$/, '').replace(/\/+$/, '');
const LANGS = { ru:'Russian', uk:'Ukrainian', en:'English', de:'German', fr:'French', es:'Spanish', pt:'Portuguese', ro:'Romanian', hu:'Hungarian', cs:'Czech', pl:'Polish', it:'Italian', bg:'Bulgarian', tr:'Turkish', sk:'Slovak', nl:'Dutch' };
function aiBody(lang, title, story, n) {
  const sys = 'You write short Facebook comments that real readers could leave under a story. Output strictly JSON.';
  const user = 'Story title: ' + (title || '') + '\n\nStory (ending part):\n' + String(story || '').slice(0, 6000) +
    '\n\nWrite ' + n + ' sets of 3 comments in ' + (LANGS[lang] || 'Russian') + '. In every set: comment 1 takes one side of the conflict (supports a character), comment 2 is calm and neutral/life-wise, comment 3 takes the opposite side or criticises a character. ' +
    'Each comment 5-20 words, natural spoken language of an ordinary adult reader, first person or addressing the hero by name, different wording and rhythm in every comment; vary openings, length and tone; no two comments alike across all sets. ' +
    'No emojis, no hashtags, no links, no quotes around the text, no mention of the website, editors, likes, subscribing or "comments". Do not invent facts that contradict the story. ' +
    'Return JSON: {"sets":[["c1","c2","c3"], ...]} with exactly ' + n + ' sets.';
  return { model: 'gpt-5.6-luna', max_output_tokens: n > 3 ? 9000 : 1500, text: { format: { type: 'json_object' } }, input: [ { role: 'system', content: sys }, { role: 'user', content: user } ] };
}
function parseSets(r) {
  let t = '';
  try { t = (r.output || []).filter(o => o.type === 'message').map(o => (o.content || []).map(c => c.text || '').join('')).join(''); } catch (e) {}
  let j = {}; try { j = JSON.parse(t); } catch (e) { const m = t.match(/\{[\s\S]*\}/); if (m) { try { j = JSON.parse(m[0]); } catch (e2) {} } }
  const seen = new Set(); const out = [];
  for (const s of (j.sets || [])) {
    if (!Array.isArray(s) || s.length < 3) continue;
    const c = s.slice(0, 3).map(x => String(x || '').replace(/^["«»\s]+|["«»\s]+$/g, '').replace(/https?:\/\/\S+/g, '').trim().slice(0, 240));
    if (c.some(x => x.length < 3)) continue;
    const k = c.map(x => x.toLowerCase()).join('|'); if (c.some(x => seen.has(x.toLowerCase()))) continue;
    c.forEach(x => seen.add(x.toLowerCase())); out.push(c);
  }
  return out;
}
"""
PREP_GET = COMMON + r"""
const b = $input.first().json.body || {};
const key = keyOf(b.url);
if (!key) return [{ json: { bad: true, sql: 'select 1 as bad' } }];
const lang = String(b.lang || 'ru').toLowerCase().slice(0, 5);
const story = String(b.text || '').slice(0, 8000);
const dev = /mobi|android|iphone/i.test(String(b.ua || $input.first().json.headers['user-agent'] || '')) ? 'mobile' : 'desktop';
const sql = `with up as (
 insert into cta_posts(post_key,url,site,lang,title,story) values (${q(key)},${q(b.url)},${q(b.site)},${q(lang)},${q(b.title)},${q(story)})
 on conflict (post_key) do update set url=excluded.url, site=excluded.site,
   lang=coalesce(cta_posts.lang, excluded.lang), title=coalesce(nullif(cta_posts.title,''), excluded.title),
   story=case when coalesce(length(cta_posts.story),0) < 200 then excluded.story else cta_posts.story end
 returning lang, title, story, fb_page_url, fb_post_url, refill_at),
pop as (update cta_pool set shown=coalesce(shown,0)+1 where id=(select id from cta_pool where post_key=${q(key)} and issued_at is null order by coalesce(shown,0), random() limit 1 for update skip locked) returning id, comments),
v as (${parseInt(b.nr) > 0 ? `select ${parseInt(b.nr)} as nr, ''::text as title, ''::text as body` : `select nr,title,body from cta_variants where active and lang=(case when exists(select 1 from cta_variants where lang=${q(lang)} and active) then ${q(lang)} else 'ru' end) order by random() limit 1`}),
ev as (insert into cta_events(event,post_key,site,lang,variant,has_post,device)
 select 'view', ${q(key)}, ${q(b.site)}, ${q(lang)}, (select nr from v), (select fb_post_url is not null and fb_post_url<>'' from up), ${q(dev)} returning 1)
select (select row_to_json(up) from up) as post, (select comments from pop) as comments, (select id from pop) as set_id, (select row_to_json(v) from v) as variant,
 (select count(*) from cta_pool where post_key=${q(key)} and issued_at is null)::int as free, (select count(*) from ev)::int as logged`;
return [{ json: { key, lang, sql } }];
"""
OUT_GET = COMMON + r"""
const p = $('Prep get').first().json; const r = $input.first().json;
const post = r.post || {}; const v = r.variant || {};
const comments = Array.isArray(r.comments) ? r.comments : null;
const freeAfter = r.free || 0; // a set leaves the pool only when the reader goes to Facebook
const stale = !post.refill_at || (Date.now() - new Date(post.refill_at).getTime() > 3 * 60 * 1000);
return [{ json: {
  key: p.key, lang: post.lang || p.lang, title: post.title, story: post.story,
  need_gen: !comments, need_refill: freeAfter < 5 && stale, // comments are always there: written on first view, topped up to 20 when fewer than 5 are free; used up only by copy + go to Facebook
  resp: { ok: true, set_id: r.set_id || 0, nr: v.nr || 0, title: v.title || '', body: v.body || '', comments: comments || [],
          fb_post_url: post.fb_post_url || '', fb_page_url: post.fb_page_url || '' }
} }];
"""
GEN1 = COMMON + r"""
const o = $('Out get').first().json;
return [{ json: { body: aiBody(o.lang, o.title, o.story, 1) } }];
"""
SAVE1 = COMMON + r"""
const o = $('Out get').first().json; const sets = parseSets($input.first().json);
const c = sets[0] || [];
const sql = c.length ? `insert into cta_pool(post_key,comments,shown) values (${q(o.key)}, ${q(JSON.stringify(c))}::jsonb, 1) returning id` : 'select 0 as id';
return [{ json: { sql, resp: Object.assign({}, o.resp, { comments: c }) } }];
"""
PREP_HIT = COMMON + r"""
const x = $input.first().json.query || {};
const ev = ['click','copy','open'].includes(x.e) ? x.e : 'click';
const dev = /mobi|android|iphone/i.test(String($input.first().json.headers['user-agent'] || '')) ? 'mobile' : 'desktop';
const key = keyOf(x.u);
if (!key) return [{ json: { sql: 'select 1' } }];
const setId = parseInt(x.c) || 0;
const burn = (ev === 'click' && setId) ? `update cta_pool set issued_at=now() where id=${setId} and issued_at is null; ` : '';
const kick = ev === 'click' ? `; select ${q(key)} as key, (select count(*) from cta_pool where post_key=${q(key)} and issued_at is null)::int as free,
  (select refill_at is null or refill_at < now() - interval '3 minutes' from cta_posts where post_key=${q(key)}) as stale` : '';
const sql = burn + `insert into cta_events(event,post_key,site,lang,variant,has_post,device) values (${q(ev)},${q(key)},${q(x.s)},${q(x.l)},${parseInt(x.v) || 0},${x.p === '1' ? 'true' : 'false'},${q(dev)})` + kick;
return [{ json: { sql } }];
"""
PREP_REFILL = COMMON + r"""
const b = $input.first().json.body || {};
const key = keyOf(b.key || b.url);
const sql = `update cta_posts set refill_at=now() where post_key=${q(key)} and (refill_at is null or refill_at < now() - interval '3 minutes')
 and (select count(*) from cta_pool where post_key=${q(key)} and issued_at is null) < 5 returning post_key, lang, title, story`;
return [{ json: { sql } }];
"""
BODY_REFILL = COMMON + r"""
const r = $input.first().json;
if (!r.post_key || !r.story) return [];
return [{ json: { key: r.post_key, body: aiBody(r.lang || 'ru', r.title, r.story, 20) } }];
"""
SAVE_REFILL = COMMON + r"""
const key = $('Body refill').first().json.key; const sets = parseSets($input.first().json);
if (!sets.length) return [{ json: { sql: `update cta_posts set refill_at=null where post_key=${q(key)}` } }];
const vals = sets.map(c => `(${q(key)}, ${q(JSON.stringify(c))}::jsonb)`).join(',');
return [{ json: { sql: `insert into cta_pool(post_key,comments) values ${vals}`, n: sets.length } }];
"""
def code(name,js,x,y,**kw):
    n={'name':name,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x,y],'parameters':{'jsCode':js}}; n.update(kw); return n
def pgn(name,x,y,**kw):
    n={'name':name,'type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[x,y],'parameters':{'operation':'executeQuery','query':'={{ $json.sql }}','options':{}},'credentials':PG}; n.update(kw); return n
def ai(name,x,y,timeout):
    return {'name':name,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x,y],'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':timeout}},'credentials':AI,'retryOnFail':True,'maxTries':2,'waitBetweenTries':2000,'onError':'continueRegularOutput'}
def hook(name,path,method,mode,x,y):
    p={'httpMethod':method,'path':path,'responseMode':mode,'options':{'allowedOrigins':'*'}}
    if mode=='onReceived': p['options']['responseData']='noData' if False else None; p['options'].pop('responseData')
    return {'name':name,'type':'n8n-nodes-base.webhook','typeVersion':2,'position':[x,y],'webhookId':path,'parameters':p}
def respond(name,x,y,expr):
    return {'name':name,'type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[x,y],'parameters':{'respondWith':'json','responseBody':expr,'options':{'responseHeaders':{'entries':[{'name':'Access-Control-Allow-Origin','value':'*'},{'name':'Cache-Control','value':'no-store'}]}}}}
def iff(name,x,y,expr):
    return {'name':name,'type':'n8n-nodes-base.if','typeVersion':2.2,'position':[x,y],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':name,'leftValue':expr,'rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}}}
nodes=[
 hook('Webhook get','cta-get','POST','responseNode',0,0),
 code('Prep get',PREP_GET,220,0),
 pgn('Take',440,0),
 code('Out get',OUT_GET,660,0),
 iff('Need gen?',880,0,'={{ $json.need_gen }}'),
 code('Gen1 body',GEN1,1100,-120),
 ai('Gen1 AI',1320,-120,25000),
 code('Save1 prep',SAVE1,1540,-120),
 pgn('Save1',1760,-120,alwaysOutputData=True),
 respond('Respond gen',1980,-120,"={{ JSON.stringify(Object.assign({}, $('Save1 prep').first().json.resp, { set_id: $json.id || 0 })) }}"),
 respond('Respond pool',1100,100,"={{ JSON.stringify($json.resp) }}"),
 iff('Need refill?',880,260,'={{ $json.need_refill }}'),
 {'name':'Kick refill','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[1100,260],'parameters':{'method':'POST','url':'https://kuts.air2.top/webhook/cta-refill','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify({ key: $json.key }) }}','options':{'timeout':5000}},'onError':'continueRegularOutput'},
 hook('Webhook hit','cta-hit','GET','onReceived',0,500),
 code('Prep hit',PREP_HIT,220,500),
 pgn('Log hit',440,500),
 iff('Low pool?',660,500,'={{ $json.key !== undefined && $json.free < 5 && $json.stale !== false }}'),
 {'name':'Kick refill hit','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[880,500],'parameters':{'method':'POST','url':'https://kuts.air2.top/webhook/cta-refill','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify({ key: $json.key }) }}','options':{'timeout':5000}},'onError':'continueRegularOutput'},
 hook('Webhook refill','cta-refill','POST','onReceived',0,800),
 code('Prep refill',PREP_REFILL,220,800),
 pgn('Lock',440,800),
 code('Body refill',BODY_REFILL,660,800),
 ai('Refill AI',880,800,240000),
 code('Save refill prep',SAVE_REFILL,1100,800),
 pgn('Save refill',1320,800),
]
C=lambda a,b,i=0:{'node':b,'type':'main','index':i}
conns={
 'Webhook get':{'main':[[C(0,'Prep get')]]},'Prep get':{'main':[[C(0,'Take')]]},'Take':{'main':[[C(0,'Out get')]]},
 'Out get':{'main':[[C(0,'Need gen?'),C(0,'Need refill?')]]},
 'Need gen?':{'main':[[C(0,'Gen1 body')],[C(0,'Respond pool')]]},
 'Gen1 body':{'main':[[C(0,'Gen1 AI')]]},'Gen1 AI':{'main':[[C(0,'Save1 prep')]]},'Save1 prep':{'main':[[C(0,'Save1')]]},'Save1':{'main':[[C(0,'Respond gen')]]},
 'Need refill?':{'main':[[C(0,'Kick refill')],[]]},
 'Webhook hit':{'main':[[C(0,'Prep hit')]]},'Prep hit':{'main':[[C(0,'Log hit')]]},'Log hit':{'main':[[C(0,'Low pool?')]]},'Low pool?':{'main':[[C(0,'Kick refill hit')],[]]},
 'Webhook refill':{'main':[[C(0,'Prep refill')]]},'Prep refill':{'main':[[C(0,'Lock')]]},'Lock':{'main':[[C(0,'Body refill')]]},
 'Body refill':{'main':[[C(0,'Refill AI')]]},'Refill AI':{'main':[[C(0,'Save refill prep')]]},'Save refill prep':{'main':[[C(0,'Save refill')]]},
}
wf={'name':'FB Comment CTA — API (cta-get / cta-hit / cta-refill)','nodes':nodes,'connections':conns,
    'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'all','saveManualExecutions':False,'executionTimeout':600}}
if __name__=='__main__':
    # syntax check
    import subprocess
    for n in nodes:
        if n['type'].endswith('.code'):
            open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
            r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True)
            if r.returncode: print(n['name'],r.stderr[:500]); sys.exit(1)
    wid='QZDeuqqlJUeFhHkZ'
    json.dump(req('GET','/api/v1/workflows/'+wid),open('/home/user/ops/backups/QZDeuqqlJUeFhHkZ_pre_v11.json','w'),ensure_ascii=False)
    req('PUT','/api/v1/workflows/'+wid,{'name':wf['name'],'nodes':nodes,'connections':conns,'settings':wf['settings']})
    a=req('POST',f'/api/v1/workflows/{wid}/activate'); print('wf',wid,'active',a.get('active'))
