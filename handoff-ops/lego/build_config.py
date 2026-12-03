# LEGO · config: копия конфигуратора gen-config с селектором «Версия скрипта» сверху (v1 = боевой диспетчер, v2_LEGO = lego-dispatch).
# Прод-конфигуратор (nEzyUmuYCTpZe4PR, /webhook/gen-config) НЕ трогается: берётся его JS из modular/build_config.py и патчится. Страница: /webhook/lego-config (тот же логин).
import sys,json,os,subprocess
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/modular'); sys.path.insert(0,'/home/user/ops/fbr/v2')
from n8n import req
LIVE=req('GET','/api/v1/workflows/nEzyUmuYCTpZe4PR')
LN={n['name']:n for n in LIVE['nodes']}
IDF='/home/user/ops/lego/config.id'; PATH='lego-config'
SQL="""select 'prod' as src, p.name, p.table_id::text as table_id, p.parallel::text as parallel,
 (select max(j.started_at) from jobs j where j.type=p.name) as last_run,
 (select count(*) from jobs j where j.type=p.name and j.status in ('queued','starting','running')) as active_jobs,
 null::text as format, null::text as cta_mode, null::text as image_module, null::text as image_ratio, null::text as publish, null::text as note, true as runnable
from pipelines p
union all
select 'lego', l.name, l.table_id::text, l.parallel::text,
 (select max(j.started_at) from lego_jobs j where j.type=l.name),
 (select count(*) from lego_jobs j where j.type=l.name and j.status in ('running','paused')),
 l.format, l.cta_mode, l.image_module, l.image_ratio, l.publish, l.note, (l.worker_wf_id is not null and l.table_id is not null)
from lego_pipelines l order by 1,2"""
js=LN['Build page']['parameters']['jsCode']
# 1) данные: прод как было + LEGO из lego_pipelines
a=js.index('const rows ='); b=js.index('const html')
data=r"""const rows = $input.all().map(i => i.json).filter(r => r && r.name);
const fmtL = { '4parts': 'site', article: 'article', fb: 'fb' };
const infoP = {}, infoL = {}, dimL = {};
for (const r of rows) {
  const last = r.last_run ? new Date(r.last_run).toISOString().slice(0, 16).replace('T', ' ') + ' UTC' : '';
  if (r.src === 'prod') { if (DIM[r.name]) infoP[r.name] = { par: Number(r.parallel) || 3, last, act: Number(r.active_jobs) || 0 }; continue; }
  if (r.runnable !== true) continue;
  dimL[r.name] = [fmtL[r.format] || 'site', r.cta_mode === 'discussion' ? 'disc' : 'da', !r.image_module ? 'none' : (/text/.test(r.image_module) ? 'text' : 'ref'), r.image_ratio === '4:5' ? '45' : 'n', ''];
  infoL[r.name] = { par: Number(r.parallel) || 1, last, act: Number(r.active_jobs) || 0, pub: r.publish || 'dry', tbl: r.table_id || '', note: r.note || '' };
}
const DATA = JSON.stringify({ dim: DIM, info: infoP, dimL, infoL });
"""
js=js[:a]+data+js[b:]
# 2) HTML: селектор версии сверху
ver_html='<label>Версия скрипта</label><select id="ver"><option value="v1">v1 — боевой диспетчер (как сейчас)</option><option value="lego">v2_LEGO — новый диспетчер на LEGO-модулях</option></select><div class="meta" id="verhint"></div>\n<label>1. Куда публикуем</label>'
assert '<label>1. Куда публикуем</label>' in js
js=js.replace('<label>1. Куда публикуем</label>',ver_html,1)
lego_box='<div id="legobox" style="display:none"><label>Вариант LEGO (текст · воркер)</label><select id="lv"></select><div class="meta" id="lvnote"></div><label>Публикация</label><select id="pub"><option value="dry">dry — только проверка, ничего не пишет</option><option value="live">live — запись в Baserow/WordPress (только разрешённые таблицы/сайты)</option></select></div>\n<div class="row"><div><label>Номер таблицы</label>'
assert '<div class="row"><div><label>Номер таблицы</label>' in js
js=js.replace('<div class="row"><div><label>Номер таблицы</label>',lego_box,1)
# 3) логика: find/url/переключатель версии
js=js.replace('function find(f,c,i,s,lab){','function findP(f,c,i,s,lab){',1)
extra=r"""
let VER='v1';const DP=D.dim,IP=D.info;
function findL(f,c,i,s){const arr=Object.entries(D.dim).filter(([n,d])=>D.info[n]&&d[0]==f&&d[1]==c&&d[2]==i&&d[3]==s).map(e=>e[0]);
 const sel=$('lv'),old=sel.value;const sig=arr.join('|');if(sel.dataset.sig!==sig){sel.innerHTML='';arr.forEach(n=>{const o=document.createElement('option');o.value=n;o.textContent=n;sel.appendChild(o);});sel.dataset.sig=sig;}
 if(arr.includes(old))sel.value=old;const t=arr.length?(arr.includes(sel.value)?sel.value:arr[0]):null;if(t){sel.value=t;const inf=D.info[t];$('lvnote').textContent=inf.note||'';}return t;}
function find(f,c,i,s,lab){return VER=='lego'?findL(f,c,i,s):findP(f,c,i,s,lab);}
function setVer(v){VER=v;D.dim=v=='lego'?D.dimL:DP;D.info=v=='lego'?D.infoL:IP;$('legobox').style.display=v=='lego'?'block':'none';$('lim').value=v=='lego'?'3':'400';
 $('verhint').textContent=v=='lego'?'Новый диспетчер: ссылки идут на /webhook/lego-dispatch. Сначала dry; live — только на тестовой таблице 974 и сайте prykmeta.com.ua.':'Боевой диспетчер dispatch-v2-go (как раньше).';
 try{localStorage.setItem('gcv',v);}catch(e){}upd();}
"""
anchor='function labAvail(){'
assert anchor in js
js=js.replace(anchor,extra+anchor,1)
oldu="let u=B+'dispatch-v2-go?type='+encodeURIComponent(x.type)+'&tableId='+tb+'&parallel='+$('par').value;"
newu="let u=VER=='lego'?B+'lego-dispatch?type='+encodeURIComponent(x.type)+'&tableId='+tb+'&parallel='+$('par').value+'&publish='+$('pub').value:B+'dispatch-v2-go?type='+encodeURIComponent(x.type)+'&tableId='+tb+'&parallel='+$('par').value;"
assert oldu in js; js=js.replace(oldu,newu,1)
js=js.replace("<h1>Конфигуратор ссылок</h1>","<h1>Конфигуратор ссылок</h1>",1)
# старт: версия из localStorage, инициализация после upd()
tail="document.querySelectorAll('select,input').forEach(e=>e.addEventListener('input',upd));upd();"
assert tail in js
js=js.replace(tail,"$('ver').addEventListener('input',()=>setVer($('ver').value));document.querySelectorAll('select,input').forEach(e=>e.addEventListener('input',upd));try{const v=localStorage.getItem('gcv');if(v=='lego'){$('ver').value='lego';}}catch(e){}setVer($('ver').value);",1)
js=js.replace("<title>Конфигуратор ссылок</title>","<title>Конфигуратор ссылок · v1 / v2_LEGO</title>",1)
js=js.replace("<a href=\"/webhook/queue-panel\">Панель очереди →</a>","<a href=\"/webhook/queue-panel\">Панель очереди →</a> · <a href=\"/webhook/lego-dispatch?status=1\">Статус LEGO-диспетчера →</a>",1)
import copy,uuid
def build():
    nodes=copy.deepcopy(LIVE['nodes'])
    for n in nodes:
        if n['type'].endswith('.webhook'):
            n['parameters']['path']=PATH; n['webhookId']=PATH+'-'+n['name'].split()[-1].lower(); n.pop('id',None)
        if n['name']=='Read registry': n['parameters']['query']=SQL
        if n['name']=='Check': n['parameters']['jsCode']=n['parameters']['jsCode'].replace('Path=/webhook/gen-config','Path=/webhook/'+PATH)
        if n['name']=='Build page': n['parameters']['jsCode']='// JS-ИСКЛЮЧЕНИЕ: собирает HTML-страницу из реестров pipelines и lego_pipelines\n'+js
        n['id']=str(uuid.uuid4())
    nodes.append({'id':str(uuid.uuid4()),'name':'Note','type':'n8n-nodes-base.stickyNote','typeVersion':1,'position':[0,400],'parameters':{'content':'LEGO · config: КЛОН живого gen-config (nEzyUmuYCTpZe4PR: вход по паролю/cookie, тот же пароль) с селектором версии v1 / v2_LEGO. Прод-конфигуратор не тронут. Build page — JS-исключение (HTML страницы).'}})
    open('/tmp/x.js','w').write('async function f(){'+js+'\n}')
    r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,r.stderr
    body={'name':'LEGO · config (версия v1/v2_LEGO · формат · концовка · картинка · размер · потоки)','nodes':nodes,'connections':LIVE['connections'],'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none'}}
    if os.path.exists(IDF): wid=open(IDF).read().strip(); req('PUT','/api/v1/workflows/'+wid,body)
    else: wid=req('POST','/api/v1/workflows',body)['id']; open(IDF,'w').write(wid)
    req('POST',f'/api/v1/workflows/{wid}/activate'); return wid
if __name__=='__main__': print(build())
