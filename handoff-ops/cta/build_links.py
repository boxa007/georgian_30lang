import sys,subprocess,os
sys.path.insert(0,'/home/user/ops')
from n8n import req
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
BR={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
NEED="""select post_key, url, coalesce(fb_page_url,'') page, coalesce(fb_post_url,'') post from cta_posts
 where url ~ '^https?://' and (coalesce(fb_page_url,'')<>'' or coalesce(fb_post_url,'')<>'')
   and (coalesce(fb_page_url,'') is distinct from coalesce(fb_pushed_page,'') or coalesce(fb_post_url,'') is distinct from coalesce(fb_pushed_post,''))
   and (fb_push_err is null or fb_push_at < now() - interval '1 hour')
 order by fb_push_at nulls first limit 60"""
PLAN=r"""
// Which WordPress post is behind each part-4 address, and with which site token to write to it.
const sites = {};
for (const it of $('Sites').all()) for (const r of (it.json.results || [])) {
  const name = String(r.Name || '').trim().replace(/\/+$/, ''); if (!name) continue;
  const host = name.toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '');
  sites[host] = { base: name, token: String(r.Token || '').trim() };
}
return $('Need push').all().filter(i => i.json.post_key).map(i => {
  const r = i.json; const mm = String(r.url).match(/^https?:\/\/([^\/?#]+)([^?#]*)/i);
  const u = mm ? { host: mm[1], pathname: mm[2] || '/' } : null;
  const host = u ? u.host.toLowerCase().replace(/^www\./, '') : '';
  const s = sites[host];
  const m = r.url.match(/\/archives\/(\d+)/) || r.url.match(/[?&]p=(\d+)/);
  const slug = u ? decodeURIComponent(u.pathname.replace(/\/+$/, '').split('/').pop() || '') : '';
  return { json: { key: r.post_key, page: r.page, post: r.post, base: s ? s.base : '', token: s ? s.token : '', id: m ? m[1] : '', slug,
    err: !u ? 'плохой адрес' : (!s ? 'сайта нет в таблице сайтов (124)' : '') } };
});
"""
FOUND=r"""
const plan = $('Plan').all().map(i => i.json);
return $input.all().map((it, k) => {
  const p = plan[k] || {}; const r = it.json; const b = r.body !== undefined ? r.body : r; const arr = Array.isArray(b) ? b : (b && b.id ? [b] : null);
  const id = arr && arr[0] && arr[0].id ? arr[0].id : '';
  return { json: { ...p, wp_id: id, err: p.err || (id ? '' : 'статья не найдена на сайте') } };
});
"""
RES=r"""
const q = (s) => (s === null || s === undefined) ? 'NULL' : "'" + String(s).replace(/'/g, "''") + "'";
const items = $('Found').all().map(i => i.json);
const outs = $input.all().map(i => i.json);
const sql = items.map((p, k) => {
  const r = outs[k] || {}; const meta = r.meta || {};
  let err = p.err;
  if (!err) {
    if (r.code || r.message && !r.id) err = 'WordPress: ' + String(r.message || r.code).slice(0, 150);
    else if (String(meta.fbc_fb_page || '') !== String(p.page || '') || String(meta.fbc_fb_post || '') !== String(p.post || '')) err = 'на сайте нет плагина FB Comment CTA 1.2+ (поля не сохранились)';
  }
  return err ? `update cta_posts set fb_push_at=now(), fb_push_err=${q(err)}, wp_id=coalesce(${p.wp_id ? +p.wp_id : 'NULL'}, wp_id) where post_key=${q(p.key)}`
             : `update cta_posts set fb_push_at=now(), fb_push_err=null, fb_pushed_page=${q(p.page)}, fb_pushed_post=${q(p.post)}, wp_id=${+p.wp_id} where post_key=${q(p.key)}`;
}).join(';\n');
return [{ json: { sql: sql || 'select 1', pushed: items.filter((p, k) => !p.err).length } }];
"""
def code(n,js,x,y): return {'name':n,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x,y],'parameters':{'jsCode':js}}
nodes=[
 {'name':'Every 10 min','type':'n8n-nodes-base.scheduleTrigger','typeVersion':1.2,'position':[0,0],'parameters':{'rule':{'interval':[{'field':'minutes','minutesInterval':10}]}}},
 {'name':'Need push','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[220,0],'credentials':PG,'parameters':{'operation':'executeQuery','query':NEED,'options':{}}},
 {'name':'Sites','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[440,0],'credentials':BR,'executeOnce':True,
  'parameters':{'url':'https://kuts.air2.top:8443/api/database/rows/table/124/?user_field_names=true&size=200&include=Name,Token','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':30000}}},
 code('Plan',PLAN,660,0),
 {'name':'Find post','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[880,0],'onError':'continueRegularOutput',
  'parameters':{'url':"={{ $json.err ? 'https://kuts.air2.top/healthz' : $json.base + '/wp-json/wp/v2/posts?' + ($json.id ? 'include=' + $json.id : 'slug=' + encodeURIComponent($json.slug)) + '&_fields=id&context=edit&status=publish' }}",
   'sendHeaders':True,'headerParameters':{'parameters':[{'name':'Authorization','value':'={{ $json.token }}'}]},'options':{'timeout':30000,'response':{'response':{'neverError':True,'fullResponse':True}}}}},
 code('Found',FOUND,1100,0),
 {'name':'Write links','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[1320,0],'onError':'continueRegularOutput',
  'parameters':{'method':'POST','url':"={{ $json.err ? 'https://kuts.air2.top/healthz' : $json.base + '/wp-json/wp/v2/posts/' + $json.wp_id + '?_fields=id,meta' }}",
   'sendHeaders':True,'headerParameters':{'parameters':[{'name':'Authorization','value':'={{ $json.token }}'}]},
   'sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify({ meta: { fbc_fb_page: $json.page || "", fbc_fb_post: $json.post || "" } }) }}','options':{'timeout':30000,'response':{'response':{'neverError':True}}}}},
 code('Result',RES,1540,0),
 {'name':'Save','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[1760,0],'credentials':PG,'parameters':{'operation':'executeQuery','query':'={{ $json.sql }}','options':{}}},
]
C=lambda b:{'node':b,'type':'main','index':0}
conns={'Every 10 min':{'main':[[C('Need push')]]},'Need push':{'main':[[C('Sites')]]},'Sites':{'main':[[C('Plan')]]},'Plan':{'main':[[C('Find post')]]},'Find post':{'main':[[C('Found')]]},'Found':{'main':[[C('Write links')]]},'Write links':{'main':[[C('Result')]]},'Result':{'main':[[C('Save')]]}}
name='FB Comment CTA — ссылки FB в статьи WordPress (10 мин)'
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'all','executionTimeout':900}
for n in nodes:
    if n['type'].endswith('.code'):
        open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
        r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,(n['name'],r.stderr)
idf='/home/user/ops/cta/links_wf_id.txt'
if os.path.exists(idf): wid=open(idf).read().strip(); req('PUT','/api/v1/workflows/'+wid,{'name':name,'nodes':nodes,'connections':conns,'settings':st})
else: wid=req('POST','/api/v1/workflows',{'name':name,'nodes':nodes,'connections':conns,'settings':st})['id']; open(idf,'w').write(wid)
print(wid)
