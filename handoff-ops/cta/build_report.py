import json
import sys,subprocess
sys.path.insert(0,'/home/user/ops')
from n8n import req
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
TG={'telegramApi':{'id':'55eRwFLWBp5FzgVW','name':'work_anketa_profigent'}}
SQL="""select 'v' as k, e.variant::text as name, count(*) filter (where event='view') views, count(*) filter (where event='copy') copies, count(*) filter (where event='click') clicks
 from cta_events e where ts > now() - interval '24 hours' group by e.variant
union all
select 's', coalesce(site,'?'), count(*) filter (where event='view'), count(*) filter (where event='copy'), count(*) filter (where event='click')
 from cta_events where ts > now() - interval '24 hours' group by site
union all
select 'a', e.variant::text, count(*) filter (where event='view'), count(*) filter (where event='copy'), count(*) filter (where event='click')
 from cta_events e group by e.variant
union all
select 'p', 'pool', (select count(*) from cta_posts), (select count(*) from cta_pool where issued_at is null), (select count(*) from cta_pool where issued_at > now() - interval '24 hours')"""
TXT=r"""
const rows = $input.all().map(i => i.json);
const pct = (a, b) => b ? (100 * a / b).toFixed(1) + '%' : '—';
const line = (r) => `${r.name}: показы ${r.views}, скопировано ${r.copies} (${pct(+r.copies, +r.views)}), переходов ${r.clicks} (${pct(+r.clicks, +r.views)})`;
const by = (k) => rows.filter(r => r.k === k).sort((a, b) => (+b.views) - (+a.views));
const v = by('v'), s = by('s').slice(0, 10), a = by('a'), p = rows.find(r => r.k === 'p') || {};
const tot = v.reduce((t, r) => ({ views: t.views + +r.views, copies: t.copies + +r.copies, clicks: t.clicks + +r.clicks }), { views: 0, copies: 0, clicks: 0 });
let t = '📊 Призывы к комментариям — за 24 ч\n';
t += `Всего: показы ${tot.views}, скопировано ${tot.copies} (${pct(tot.copies, tot.views)}), переходов в FB ${tot.clicks} (${pct(tot.clicks, tot.views)})\n\n`;
t += 'По призывам (24 ч):\n' + (v.length ? v.map(r => '№' + line(r)).join('\n') : 'нет данных') + '\n\n';
t += 'Сайты (топ-10, 24 ч):\n' + (s.length ? s.map(line).join('\n') : 'нет данных') + '\n\n';
t += 'По призывам (всё время):\n' + (a.length ? a.map(r => '№' + line(r)).join('\n') : 'нет данных') + '\n\n';
t += `Статей в системе: ${p.views || 0}; комментариев в запасе (наборов): ${p.copies || 0}; выдано за 24 ч: ${p.clicks || 0}`;
return [{ json: { text: t.slice(0, 4000) } }];
"""

SQL2="""select to_char(now() at time zone 'Europe/Kiev','YYYY-MM-DD') as date, coalesce(variant,0) as nr, coalesce(lang,'?') as lang,
 count(*) filter (where event='view') views, count(*) filter (where event='copy') copies, count(*) filter (where event='click') clicks
 from cta_events where ts > now() - interval '24 hours' group by 2,3 order by 2"""
BJS = r"""
const pct = (a, b) => b ? (100 * a / b).toFixed(1) : '0';
const items = $input.all().map(i => i.json).filter(r => r.date).map(r => ({ date: r.date, nr: String(r.nr), lang: r.lang,
  views: String(r.views), copies: String(r.copies), clicks: String(r.clicks), copy_rate: pct(+r.copies, +r.views), click_rate: pct(+r.clicks, +r.views) }));
return items.length ? [{ json: { body: { items } } }] : [];
"""
BR={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}

nodes=[
 {'name':'Daily','type':'n8n-nodes-base.scheduleTrigger','typeVersion':1.2,'position':[0,0],'parameters':{'rule':{'interval':[{'field':'days','triggerAtHour':9,'triggerAtMinute':7}]}}},
 {'name':'Stats','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[220,0],'credentials':PG,'parameters':{'operation':'executeQuery','query':SQL,'options':{}}},
 {'name':'Text','type':'n8n-nodes-base.code','typeVersion':2,'position':[440,0],'parameters':{'jsCode':TXT}},
 {'name':'Stats by variant','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[220,220],'credentials':PG,'parameters':{'operation':'executeQuery','query':SQL2,'options':{}}},
 {'name':'Rows 970','type':'n8n-nodes-base.code','typeVersion':2,'position':[440,220],'parameters':{'jsCode':BJS}},
 {'name':'Write 970','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[660,220],'credentials':BR,'onError':'continueRegularOutput','parameters':{'method':'POST','url':'https://kuts.air2.top:8443/api/database/rows/table/970/batch/?user_field_names=true','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':60000}}},
 {'name':'Telegram','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[660,0],'onError':'continueRegularOutput','retryOnFail':True,'maxTries':3,'waitBetweenTries':5000,
  'parameters':{'method':'POST','url':json.load(open('/home/user/ops/ops_tg.json'))['url'],'sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify({ text: $json.text }) }}','options':{'timeout':30000}}},
]
C=lambda b:{'node':b,'type':'main','index':0}
conns={'Daily':{'main':[[C('Stats'),C('Stats by variant')]]},'Stats by variant':{'main':[[C('Rows 970')]]},'Rows 970':{'main':[[C('Write 970')]]},'Stats':{'main':[[C('Text')]]},'Text':{'main':[[C('Telegram')]]}}
name='FB Comment CTA — ежедневная статистика (Telegram)'
st={'executionOrder':'v1','timezone':'Europe/Kiev','saveDataErrorExecution':'all'}
open('/tmp/x.js','w').write('async function f(){'+TXT+'\n}'); assert subprocess.run(['node','--check','/tmp/x.js']).returncode==0
open('/tmp/y.js','w').write('async function f(){'+BJS+'\n}'); assert subprocess.run(['node','--check','/tmp/y.js']).returncode==0
wid='trbulFctyKowPd3x'; req('PUT','/api/v1/workflows/'+wid,{'name':name,'nodes':nodes,'connections':conns,'settings':st})
print(wid)
