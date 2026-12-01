import sys,subprocess,os,json
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/cta')
from n8n import req
import build_api
COMMON=build_api.COMMON
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
AI={'openAiApi':{'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}}
PREP = COMMON + r"""
// Site asks for comments for one part 4 (plugin 1.2+). Old sets left on the server are moved first, new ones are generated otherwise.
const b = $input.first().json.body || {};
const key = keyOf(b.url);
const cb = String(b.callback || '');
if (!key || !/^https?:\/\//.test(cb) || !b.secret || !b.post_id) return [];
const lang = String(b.lang || 'ru').toLowerCase().slice(0, 5);
const sql = `with up as (
 insert into cta_posts(post_key,url,site,lang,title,story,wp_id,cb,sec) values (${q(key)},${q(b.url)},${q(b.site)},${q(lang)},${q(b.title)},${q(String(b.text || '').slice(0, 8000))},${parseInt(b.post_id)},${q(cb)},${q(b.secret)})
 on conflict (post_key) do update set url=excluded.url, site=excluded.site, wp_id=excluded.wp_id, cb=excluded.cb, sec=excluded.sec,
   lang=coalesce(cta_posts.lang, excluded.lang), title=coalesce(nullif(cta_posts.title,''), excluded.title),
   story=case when coalesce(length(cta_posts.story),0) < 200 then excluded.story else cta_posts.story end
 returning post_key, lang, title, story, fb_page_url, fb_post_url),
mv as (update cta_pool set issued_at=now(), moved_to_wp=now() where id in (select id from cta_pool where post_key=${q(key)} and issued_at is null order by id limit 20 for update skip locked) returning comments)
select (select row_to_json(up) from up) as post, coalesce((select json_agg(comments) from mv),'[]'::json) as moved`;
return [{ json: { sql, cb, secret: b.secret, post_id: parseInt(b.post_id), lang } }];
"""
DECIDE = COMMON + r"""
const p = $('Prep fill').first().json; const r = $input.first().json; const post = r.post || {};
const moved = Array.isArray(r.moved) ? r.moved : [];
return [{ json: { cb: p.cb, secret: p.secret, post_id: p.post_id, moved, need_ai: moved.length < 5,
  fb_post_url: post.fb_post_url || '', fb_page_url: post.fb_page_url || '',
  body: aiBody(post.lang || p.lang, post.title, post.story, 20) } }];
"""
PACK = COMMON + r"""
const d = $('Decide').first().json;
let sets = d.moved;
try { if (d.need_ai) sets = sets.concat(parseSets($input.first().json)); } catch (e) {}
return [{ json: { cb: d.cb, payload: { secret: d.secret, post_id: d.post_id, sets, fb_post_url: d.fb_post_url, fb_page_url: d.fb_page_url } } }];
"""
def code(n,js,x,y): return {'name':n,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x,y],'parameters':{'jsCode':js}}
nodes=[
 {'name':'Webhook fill','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':'cta-fill','parameters':{'httpMethod':'POST','path':'cta-fill','responseMode':'onReceived','options':{}}},
 code('Prep fill',PREP,220,0),
 {'name':'Take post','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[440,0],'credentials':PG,'parameters':{'operation':'executeQuery','query':'={{ $json.sql }}','options':{}}},
 code('Decide',DECIDE,660,0),
 {'name':'Need AI?','type':'n8n-nodes-base.if','typeVersion':2.2,'position':[880,0],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':'a','leftValue':'={{ $json.need_ai }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}}},
 {'name':'Write comments','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[1100,-100],'credentials':AI,'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput',
  'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':240000}}},
 code('Pack',PACK,1320,0),
 # deliver to the site; retried if the site does not answer
 {'name':'Send to site','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[1540,0],'retryOnFail':True,'maxTries':4,'waitBetweenTries':5000,'onError':'continueRegularOutput',
  'parameters':{'method':'POST','url':'={{ $json.cb }}','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.payload) }}','options':{'timeout':30000}}},
]
C=lambda b:{'node':b,'type':'main','index':0}
conns={'Webhook fill':{'main':[[C('Prep fill')]]},'Prep fill':{'main':[[C('Take post')]]},'Take post':{'main':[[C('Decide')]]},'Decide':{'main':[[C('Need AI?')]]},
 'Need AI?':{'main':[[C('Write comments')],[C('Pack')]]},'Write comments':{'main':[[C('Pack')]]},'Pack':{'main':[[C('Send to site')]]}}
name='FB Comment CTA — комментарии на сайты (cta-fill)'
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'all','executionTimeout':600}
for n in nodes:
    if n['type'].endswith('.code'):
        open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
        assert subprocess.run(['node','--check','/tmp/x.js']).returncode==0,n['name']
idf='/home/user/ops/cta/fill_wf_id.txt'
if os.path.exists(idf):
    wid=open(idf).read().strip(); req('PUT','/api/v1/workflows/'+wid,{'name':name,'nodes':nodes,'connections':conns,'settings':st})
else:
    wid=req('POST','/api/v1/workflows',{'name':name,'nodes':nodes,'connections':conns,'settings':st})['id']; open(idf,'w').write(wid)
print(wid, req('POST',f'/api/v1/workflows/{wid}/activate')['active'])
