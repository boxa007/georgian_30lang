# FB Comment CTA API v2 — node code for workflow QZDeuqqlJUeFhHkZ (and its temporary test copy)
COMMON = open('/home/user/ops/cta/v13/common.js', encoding='utf-8').read()

PREP_GET = r"""
const b = $input.first().json.body || {};
const key = keyOf(b.url);
if (!key) return [{ json: { bad: true, sql: 'select 1 as bad' } }];
const v2 = parseInt(b.v) >= 2;
const hint = normLang(b.lang_hint || b.lang) || 'ru';        // v2: fallback only (site setting); v1: the old site language
const story = String(b.text || '').slice(0, 8000);
const dev = /mobi|android|iphone/i.test(String(b.ua || $input.first().json.headers['user-agent'] || '')) ? 'mobile' : 'desktop';
const fbUrl = (u) => /^https:\/\/([a-z0-9-]+\.)*(facebook\.com|fb\.com|fb\.me)\//i.test(String(u || '').trim()) ? String(u).trim().slice(0, 500) : null;
const reqPost = v2 ? fbUrl(b.fb_post) : null, reqPage = v2 ? fbUrl(b.fb_page) : null;
/* v2 never writes the site's language into the article (the article language comes from Baserow or is detected from the story) */
const insLang = v2 ? null : hint;
const sql = `with up as (
 insert into cta_posts(post_key,url,site,lang,title,story,fb_post_url,fb_page_url) values (${q(key)},${q(b.url)},${q(b.site)},${q(insLang)},${q(b.title)},${q(story)},${q(reqPost)},${q(reqPage)})
 on conflict (post_key) do update set url=excluded.url, site=excluded.site,
   lang=coalesce(cta_posts.lang, excluded.lang), title=coalesce(nullif(cta_posts.title,''), excluded.title),
   story=case when coalesce(length(cta_posts.story),0) < 200 then excluded.story else cta_posts.story end,
   fb_post_url=coalesce(nullif(cta_posts.fb_post_url,''), excluded.fb_post_url),
   fb_page_url=coalesce(nullif(cta_posts.fb_page_url,''), excluded.fb_page_url)
 returning lang, title, story, fb_page_url, fb_post_url, refill_at),
m as (select case when coalesce((select fb_post_url from up),'')<>'' then 'comments'
                  when coalesce((select fb_page_url from up),'')<>'' then 'page'
                  else ${v2 ? "'none'" : "'comments'"} end as mode),
pop as (update cta_pool set shown=coalesce(shown,0)+1 where (select mode from m)='comments' and id=(select id from cta_pool where post_key=${q(key)} and issued_at is null order by coalesce(shown,0), random() limit 1 for update skip locked) returning id, comments),
v as (${v2 ? `select 0 as nr, ''::text as title, ''::text as body` : (parseInt(b.nr) > 0 ? `select ${parseInt(b.nr)} as nr, ''::text as title, ''::text as body` : `select nr,title,body from cta_variants where active and lang=(case when exists(select 1 from cta_variants where lang=${q(hint)} and active) then ${q(hint)} else 'ru' end) order by random() limit 1`)}),
tx as (select lang, title, body from cta_texts where ${v2 ? 'true' : 'false'} and post_key=${q(key)} and mode=(select mode from m)),
ui as (select coalesce(json_object_agg(lang, labels), '{}'::json) as u from cta_ui where ${v2 ? 'true' : 'false'} and mode=(select mode from m)
        and lang in (coalesce((select lang from up), (select lang from tx), ${q(hint)}), ${q(hint)}, 'en')),
ev as (insert into cta_events(event,post_key,site,lang,variant,has_post,device,mode,api_v)
 select 'view', ${q(key)}, ${q(b.site)}, coalesce((select lang from up), (select lang from tx), ${q(hint)}), (select nr from v), (select fb_post_url is not null and fb_post_url<>'' from up), ${q(dev)}, (select mode from m), ${v2 ? 2 : 1} returning 1)
select (select row_to_json(up) from up) as post, (select mode from m) as mode, (select comments from pop) as comments, (select id from pop) as set_id, (select row_to_json(v) from v) as variant,
 (select row_to_json(tx) from tx) as texts, (select u from ui) as ui,
 (select count(*) from cta_pool where post_key=${q(key)} and issued_at is null)::int as free, (select count(*) from ev)::int as logged`;
return [{ json: { key, v2, hint, sql } }];
"""

OUT_GET = r"""
const p = $('Prep get').first().json; const r = $input.first().json;
const post = r.post || {}; const v = r.variant || {}; const mode = r.mode || 'comments';
const comments = Array.isArray(r.comments) ? r.comments : null;
const freeAfter = r.free || 0; // a set leaves the pool only when the reader goes to Facebook
const stale = !post.refill_at || (Date.now() - new Date(post.refill_at).getTime() > 3 * 60 * 1000);
const need_refill = mode === 'comments' && freeAfter < 2 && stale;   // page mode: never write comments
if (!p.v2) {
  /* old plugins (1.0–1.2): same answer as before; in page mode no comments (the plugin then asks to go to Facebook) */
  return [{ json: {
    key: p.key, v2: false, mode, lang: post.lang || p.hint, title: post.title, story: post.story,
    need_gen: mode === 'comments' && !comments, need_refill, timeout: 25000,
    resp: { ok: true, set_id: r.set_id || 0, nr: v.nr || 0, title: v.title || '', body: v.body || '', comments: comments || [],
            fb_post_url: post.fb_post_url || '', fb_page_url: post.fb_page_url || '' }
  } }];
}
if (mode === 'none') {
  return [{ json: { key: p.key, v2: true, mode, need_gen: false, need_refill: false, resp: { ok: false, v: 2, mode: 'none', error: 'no facebook link' } } }];
}
const tx = r.texts || null; const uiAll = r.ui || {};
const lang = normLang(post.lang) || (tx && normLang(tx.lang)) || '';
const ui = lang && uiAll[lang] ? uiAll[lang] : null;
const need_texts = !tx, need_set = mode === 'comments' && !comments, need_ui = !ui;
const fbLang = lang || p.hint;
const fbUi = ui || uiAll[fbLang] || uiAll.en || EN_UI[mode];
return [{ json: {
  key: p.key, v2: true, mode, lang, hint: p.hint, title: post.title, story: post.story, post_lang_null: !normLang(post.lang),
  need_texts, need_set, need_ui, need_gen: need_texts || need_set || need_ui, need_refill, timeout: 9000,
  resp: { ok: true, v: 2, mode, lang: lang || fbLang, set_id: r.set_id || 0, nr: 0,
          title: tx ? tx.title : (fbUi.title || ''), body: tx ? tx.body : (fbUi.body || ''), comments: comments || [],
          fb_post_url: post.fb_post_url || '', fb_page_url: post.fb_page_url || '', ui: fbUi,
          src: { texts: tx ? 'db' : 'fallback', ui: ui ? 'db' : 'fallback' } }
} }];
"""

GEN_BODY = r"""
const o = $('Out get').first().json;
if (!o.v2) return [{ json: { body: aiBody(o.lang, o.title, o.story, 1), timeout: 25000 } }];
return [{ json: { body: aiBody2(o), timeout: o.timeout || 9000 } }];
"""

SAVE_PREP = r"""
const o = $('Out get').first().json; const res = $input.first().json;
if (!o.v2) {
  const sets = parseSets(res, o.lang);
  const c = sets[0] || [];
  const sql = c.length ? `insert into cta_pool(post_key,comments,shown) values (${q(o.key)}, ${q(JSON.stringify(c))}::jsonb, 1) returning id` : 'select 0 as id';
  return [{ json: { sql, resp: Object.assign({}, o.resp, { comments: c }) } }];
}
const j = parseJson(res) || {};
const usage = res.usage || null;
/* language: the article's (Baserow) language wins; the detected one is used only when the article has none */
let lang = o.lang;
if (!lang) { const d = normLang(j.lang); if (d) lang = d; }
const resp = JSON.parse(JSON.stringify(o.resp));
const ctes = [];
if (lang) resp.lang = lang;
if (o.need_texts && lang) {
  const t = textsOk(lang, j);
  if (t) {
    resp.title = t.title; resp.body = t.body; resp.src.texts = 'llm';
    ctes.push(`t as (insert into cta_texts(post_key,mode,lang,title,body,src,model,usage) values (${q(o.key)},${q(o.mode)},${q(lang)},${q(t.title)},${q(t.body)},'llm','gpt-6-luna',${q(JSON.stringify(usage))}::jsonb) on conflict do nothing returning 1)`);
  }
}
if (lang) {
  if (o.need_ui) {
    const u = uiOk(lang, o.mode, j.ui);
    if (u) { resp.ui = u; resp.src.ui = 'llm'; ctes.push(`u as (insert into cta_ui(lang,mode,labels,src) values (${q(lang)},${q(o.mode)},${q(JSON.stringify(u))}::jsonb,'llm') on conflict do nothing returning 1)`); }
  }
  if (o.post_lang_null && normLang(j.lang) === lang) ctes.push(`l as (update cta_posts set lang=${q(lang)} where post_key=${q(o.key)} and lang is null returning 1)`);
  /* texts generated by the model were rejected (wrong alphabet / length): keep the stored generic texts of this language when we have them */
  if (resp.src.texts === 'fallback' && resp.src.ui !== 'fallback' && resp.ui.title) { resp.title = resp.ui.title; resp.body = resp.ui.body; }
}
let set = null;
if (o.need_set && lang) { const sets = parseSets(res, lang); set = sets[0] || null; }
if (set) { resp.comments = set; ctes.push(`p as (insert into cta_pool(post_key,comments,shown) values (${q(o.key)}, ${q(JSON.stringify(set))}::jsonb, 1) returning id)`); }
resp.usage = usage ? { in: usage.input_tokens || 0, out: usage.output_tokens || 0 } : null;
const sql = ctes.length ? `with ${ctes.join(',\n')} select ${set ? '(select id from p)' : '0'} as id` : 'select 0 as id';
return [{ json: { sql, resp } }];
"""

RESPOND_GEN = "={{ JSON.stringify(Object.assign({}, $('Save1 prep').first().json.resp, $('Save1 prep').first().json.resp.comments.length && $json.id ? { set_id: $json.id } : {})) }}"

PREP_HIT = r"""
const x = $input.first().json.query || {};
const ev = ['click','copy','open'].includes(x.e) ? x.e : 'click';
const dev = /mobi|android|iphone/i.test(String($input.first().json.headers['user-agent'] || '')) ? 'mobile' : 'desktop';
const key = keyOf(x.u);
if (!key) return [{ json: { sql: 'select 1' } }];
const setId = parseInt(x.c) || 0;
const mode = ['comments','page'].includes(x.m) ? x.m : null;
const burn = (ev === 'click' && setId) ? `update cta_pool set issued_at=now() where id=${setId} and issued_at is null; ` : '';
/* refill only for articles that have a Facebook post (page-only articles never get comments) */
const kick = ev === 'click' ? `; select ${q(key)} as key, (select count(*) from cta_pool where post_key=${q(key)} and issued_at is null)::int as free,
  (select (refill_at is null or refill_at < now() - interval '3 minutes') and (coalesce(fb_post_url,'')<>'' or coalesce(fb_page_url,'')='') from cta_posts where post_key=${q(key)}) as stale` : '';
const sql = burn + `insert into cta_events(event,post_key,site,lang,variant,has_post,device,mode,api_v) values (${q(ev)},${q(key)},${q(x.s)},${q(normLang(x.l) || x.l || null)},${parseInt(x.v) || 0},${x.p === '1' ? 'true' : 'false'},${q(dev)},${q(mode)},${parseInt(x.x) || 1})` + kick;
return [{ json: { sql } }];
"""

PREP_REFILL = r"""
const b = $input.first().json.body || {};
const key = keyOf(b.key || b.url);
const sql = `update cta_posts set refill_at=now() where post_key=${q(key)} and (refill_at is null or refill_at < now() - interval '3 minutes')
 and (coalesce(fb_post_url,'')<>'' or coalesce(fb_page_url,'')='')
 and (select count(*) from cta_pool where post_key=${q(key)} and issued_at is null) < 2 returning post_key, lang, title, story`;
return [{ json: { sql } }];
"""

BODY_REFILL = r"""
const r = $input.first().json;
if (!r.post_key || !r.story) return [];
const lang = normLang(r.lang) || 'ru';
return [{ json: { key: r.post_key, lang, body: aiBody(lang, r.title, r.story, 5) } }];
"""

SAVE_REFILL_PREP = r"""
const b = $('Body refill').first().json; const key = b.key; const sets = parseSets($input.first().json, b.lang);
if (!sets.length) return [{ json: { sql: `update cta_posts set refill_at=null where post_key=${q(key)}` } }];
const vals = sets.map(c => `(${q(key)}, ${q(JSON.stringify(c))}::jsonb)`).join(',');
return [{ json: { sql: `insert into cta_pool(post_key,comments) values ${vals}`, n: sets.length } }];
"""

CODE = {'Prep get': PREP_GET, 'Out get': OUT_GET, 'Gen1 body': GEN_BODY, 'Save1 prep': SAVE_PREP,
        'Prep hit': PREP_HIT, 'Prep refill': PREP_REFILL, 'Body refill': BODY_REFILL, 'Save refill prep': SAVE_REFILL_PREP}


def apply(wf, suffix=''):
    """Patch workflow dict in place. suffix: '' for production, e.g. '-test-ab12' for the temporary copy."""
    names = {n['name'] for n in wf['nodes']}
    assert set(CODE) <= names, set(CODE) - names
    for n in wf['nodes']:
        nm = n['name']
        if nm in CODE:
            n['parameters']['jsCode'] = COMMON + '\n' + CODE[nm]
        if nm == 'Respond gen':
            n['parameters']['responseBody'] = RESPOND_GEN
        if nm == 'Gen1 AI':
            n['parameters']['options']['timeout'] = '={{ $json.timeout || 25000 }}'
            n['retryOnFail'] = False
        if n['type'] == 'n8n-nodes-base.webhook' and suffix:
            p = n['parameters']['path'] + suffix
            n['parameters']['path'] = p
            n['webhookId'] = p
        if nm in ('Kick refill', 'Kick refill hit') and suffix:
            n['parameters']['url'] = 'https://kuts.air2.top/webhook/cta-refill' + suffix
    return wf
