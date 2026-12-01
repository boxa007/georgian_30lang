import sys,subprocess,json
sys.path.insert(0,'/home/user/ops')
from n8n import req
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
BR={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
VJS=open('vjs.js').read()
Q="const q = (s) => (s === null || s === undefined || s === '') ? 'NULL' : \"'\" + String(s).replace(/'/g, \"''\").slice(0, 300) + \"'\";\n"
PREP_V = Q + r"""
const x = $input.first().json.query || {};
const site = String(x.site || '').toLowerCase().replace(/^www\./, '').replace(/[^a-z0-9.\-]/g, '').slice(0, 120);
const reg = site ? `insert into cta_sites(site,url,version,lang,last_seen) values (${q(site)},${q(x.url)},${q(x.v)},${q(x.lang)},now())
 on conflict (site) do update set url=coalesce(excluded.url,cta_sites.url), version=coalesce(excluded.version,cta_sites.version), lang=coalesce(excluded.lang,cta_sites.lang), last_seen=now(),
 last_refresh=case when ${x.refresh === '1' ? 'true' : 'false'} then now() else cta_sites.last_refresh end, last_status=case when ${x.refresh === '1' ? 'true' : 'false'} then 'ok' else cta_sites.last_status end;` : '';
return [{ json: { sql: reg + " select coalesce(json_agg(json_build_object('lang',lang,'nr',nr,'title',title,'body',body) order by lang,nr),'[]'::json) as variants from cta_variants where active" } }];
"""
SITES_JS = r"""
const up = $('Upsert variants').first().json;
const list = $input.all().filter(i => i.json.url);
if (!list.length) return [{ json: { refresh: '' } }];
return list.map(i => ({ json: { site: i.json.site, refresh: String(i.json.url).replace(/\/+$/, '') + '/wp-json/fbc/v1/refresh', upserted: up.upserted, removed: up.removed } }));
"""
SUM_JS = Q + r"""
const sites = $('Sites').all().map(i => i.json);
const res = $input.all().map(i => i.json);
const out = sites.map((s, k) => { const r = res[k] || {}; const ok = r && (r.ok === true || r.count !== undefined); return { site: s.site, ok, n: r.count, err: ok ? '' : String((r.error && (r.error.message || r.error)) || r.message || 'нет ответа').slice(0, 120) }; });
const good = out.filter(o => o.ok), bad = out.filter(o => !o.ok);
const up = $('Upsert variants').first().json;
const text = `Призывы обновлены: в таблице активных строк — ${up.upserted}, удалено ${up.removed}.\n` +
  `Сайтов с плагином: ${out.length}; обновились: ${good.length}; не ответили: ${bad.length}.\n` +
  (bad.length ? '\nНе ответили:\n' + bad.map(b => b.site + ' — ' + b.err).join('\n') : '');
const sql = bad.length ? `update cta_sites set last_status='push failed ' || now()::text where site in (${bad.map(b => q(b.site)).join(',')})` : 'select 1';
return [{ json: { text, sql } }];
"""
EMPTY_JS = r"""
const up = $('Upsert variants').first().json;
return [{ json: { text: `Призывы обновлены в базе (${up.upserted} строк), но сайтов с плагином 1.1+ пока нет — они подтянут призывы сами при активации.`, sql: 'select 1' } }];
"""
def code(n,js,x,y): return {'name':n,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x,y],'parameters':{'jsCode':js}}
def pgn(n,x,y,query='={{ $json.sql }}',**kw):
    d={'name':n,'type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[x,y],'credentials':PG,'parameters':{'operation':'executeQuery','query':query,'options':{}}}; d.update(kw); return d
nodes=[
 {'name':'Webhook variants','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':'cta-variants','parameters':{'httpMethod':'GET','path':'cta-variants','responseMode':'responseNode','options':{'allowedOrigins':'*'}}},
 code('Prep variants',PREP_V,220,0),
 pgn('Read variants',440,0),
 {'name':'Respond variants','type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[660,0],'parameters':{'respondWith':'json','responseBody':'={{ JSON.stringify({ ok: true, variants: $json.variants }) }}','options':{'responseHeaders':{'entries':[{'name':'Cache-Control','value':'no-store'}]}}}},
 {'name':'Webhook push','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,300],'webhookId':'cta-push','parameters':{'httpMethod':'GET','path':'cta-push','responseMode':'responseNode','options':{}}},
 {'name':'Table 971','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[220,300],'credentials':BR,
  'parameters':{'url':'https://kuts.air2.top:8443/api/database/rows/table/971/','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','sendQuery':True,'queryParameters':{'parameters':[{'name':'user_field_names','value':'true'},{'name':'size','value':'200'}]},'options':{'timeout':60000}}},
 code('Build variants',VJS,440,300),
 pgn('Upsert variants',660,300),
 pgn('Sites',880,300,query="select site,url from cta_sites where url is not null and version >= '1.1' order by site",alwaysOutputData=True),
 code('Refresh list',SITES_JS,1100,300),
 {'name':'Has sites?','type':'n8n-nodes-base.if','typeVersion':2.2,'position':[1320,300],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':'h','leftValue':'={{ !!$json.refresh }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}},'alwaysOutputData':False},
 {'name':'Call sites','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[1540,220],'onError':'continueRegularOutput',
  'parameters':{'method':'POST','url':'={{ $json.refresh }}','options':{'timeout':25000,'batching':{'batch':{'batchSize':10,'batchInterval':200}}}}},
 code('Summary',SUM_JS,1760,220),
 code('No sites',EMPTY_JS,1540,420),
 pgn('Mark failed',1980,300),
 {'name':'Respond push','type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[2200,300],'parameters':{'respondWith':'text','responseBody':"={{ $('Summary').isExecuted ? $('Summary').first().json.text : $('No sites').first().json.text }}",'options':{'responseHeaders':{'entries':[{'name':'Content-Type','value':'text/plain; charset=utf-8'}]}}}},
]
C=lambda b,i=0:{'node':b,'type':'main','index':i}
conns={'Webhook variants':{'main':[[C('Prep variants')]]},'Prep variants':{'main':[[C('Read variants')]]},'Read variants':{'main':[[C('Respond variants')]]},
 'Webhook push':{'main':[[C('Table 971')]]},'Table 971':{'main':[[C('Build variants')]]},'Build variants':{'main':[[C('Upsert variants')]]},'Upsert variants':{'main':[[C('Sites')]]},
 'Sites':{'main':[[C('Refresh list')]]},'Refresh list':{'main':[[C('Has sites?')]]},'Has sites?':{'main':[[C('Call sites')],[C('No sites')]]},
 'Call sites':{'main':[[C('Summary')]]},'Summary':{'main':[[C('Mark failed')]]},'No sites':{'main':[[C('Mark failed')]]},'Mark failed':{'main':[[C('Respond push')]]}}
name='FB Comment CTA — призывы на сайты (cta-variants / cta-push)'
st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'all','executionTimeout':600}
for n in nodes:
    if n['type'].endswith('.code'):
        open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
        assert subprocess.run(['node','--check','/tmp/x.js']).returncode==0,n['name']
import os
idf='variants_wf_id.txt'
if os.path.exists(idf):
    wid=open(idf).read().strip(); req('PUT','/api/v1/workflows/'+wid,{'name':name,'nodes':nodes,'connections':conns,'settings':st})
else:
    wid=req('POST','/api/v1/workflows',{'name':name,'nodes':nodes,'connections':conns,'settings':st})['id']; open(idf,'w').write(wid)
print(wid, req('POST',f'/api/v1/workflows/{wid}/activate')['active'])
