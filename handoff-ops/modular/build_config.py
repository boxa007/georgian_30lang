# Конфигуратор ссылок генерации: выбираешь формат / концовку / картинку / размер / потоки -> готовая ссылка диспетчера (копировать).
# Новый отдельный workflow (веб-страница GET /webhook/gen-config), реестр pipelines только читается. Прод не трогается.
import sys,json,os,subprocess
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/fbr/v2')
from n8n import req
from common import pgn, code
A=json.load(open('/home/user/ops/fbr/auth_cred.json')); AUTH={'httpBasicAuth':{'id':A['id'],'name':'FB Comments page login'}}
IDF='/home/user/ops/modular/config.id'; PATH='gen-config'
# имя типа в pipelines -> [формат, концовка, картинка, размер, пометка]
DIM={
 '4parts':['site','da','none','n',''], '4parts-remake-da':['site','da','ref','n',''], '4parts-textimg-da':['site','da','text','n',''],
 'pruna':['site','da','pruna','n',''],
 '4parts-remake-da-4x5':['site','da','ref','45',''], '4parts-textimg-da-4x5':['site','da','text','45',''],
 '4parts-remake-disc':['site','disc','ref','n',''], '4parts-textimg':['site','disc','text','n',''],
 '4parts-remake-4x5':['site','disc','ref','45',''], '4parts-textimg-4x5':['site','disc','text','45',''],
 '4parts-remake-luna6':['site','disc','ref','n','lab'],
 'article':['article','da','none','n',''], 'article-remake-da':['article','da','ref','n',''], 'article-textimg-da':['article','da','text','n',''],
 'article-remake-da-4x5':['article','da','ref','45',''], 'article-textimg-da-4x5':['article','da','text','45',''],
 'article-remake':['article','disc','ref','n',''], 'article-textimg':['article','disc','text','n',''],
 'article-remake-4x5':['article','disc','ref','45',''], 'article-textimg-4x5':['article','disc','text','45',''],
 'fb':['fb','da','none','n',''], 'fb-remake':['fb','da','ref','n',''], 'fb-textimg':['fb','da','text','n',''],
 'fb-remake-4x5':['fb','da','ref','45',''], 'fb-textimg-4x5':['fb','da','text','45',''],
}
SQL="""select p.name, p.table_id, p.parallel,
 (select max(j.started_at) from jobs j where j.type=p.name) as last_run,
 (select count(*) from jobs j where j.type=p.name and j.status in ('queued','starting','running')) as active_jobs
from pipelines p order by p.id"""
JS="const DIM = "+json.dumps(DIM,ensure_ascii=False)+";\n"+r"""
const rows = $input.all().map(i => i.json).filter(r => r && r.name);
const info = {}; for (const r of rows) if (DIM[r.name]) info[r.name] = { par: Number(r.parallel) || 3, last: r.last_run ? new Date(r.last_run).toISOString().slice(0, 16).replace('T', ' ') + ' UTC' : '', act: Number(r.active_jobs) || 0 };
const DATA = JSON.stringify({ dim: DIM, info });
const html = `<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Конфигуратор ссылок</title>
<style>
:root{--bg:#f5f6f8;--card:#fff;--fg:#1b1e23;--mut:#667;--line:#dfe3e8;--acc:#2563eb;--ok:#047857;--bad:#b91c1c}
@media (prefers-color-scheme:dark){:root{--bg:#121417;--card:#1b1e23;--fg:#e8eaed;--mut:#9aa3ad;--line:#2b3037;--acc:#60a5fa;--ok:#34d399;--bad:#f87171}}
*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:16px/1.45 -apple-system,Segoe UI,Roboto,Arial,sans-serif}
.wrap{max-width:720px;margin:0 auto}h1{font-size:22px;margin:4px 0 2px}.sub{color:var(--mut);font-size:14px;margin-bottom:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin-top:12px}
label{display:block;font-size:13px;color:var(--mut);margin:10px 0 4px}
select,input{width:100%;padding:11px;border:1px solid var(--line);border-radius:10px;background:var(--bg);color:var(--fg);font-size:16px}
.row{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media (max-width:520px){.row{grid-template-columns:1fr}}
.res{font:13px ui-monospace,Menlo,monospace;word-break:break-all;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:10px;margin-top:8px;min-height:40px}
.desc{margin-top:10px;font-weight:600}.meta{color:var(--mut);font-size:13px;margin-top:4px}.err{color:var(--bad);margin-top:10px}.ok{color:var(--ok)}
.btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}button{padding:11px 14px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer;font-size:15px}
button.main{background:var(--acc);border-color:var(--acc);color:#fff}button:disabled{opacity:.45;cursor:default}
details{margin-top:10px;color:var(--mut)}summary{cursor:pointer}.alts button{margin:4px 6px 0 0;font-size:13px;padding:6px 10px}a{color:var(--acc)}
</style></head><body><div class="wrap">
<h1>Конфигуратор ссылок</h1><div class="sub">Выберите четыре пункта и номер таблицы. Ссылка меняется сразу. Остальное — по умолчанию.</div>
<div class="card">
<label>1. Куда публикуем</label><select id="fmt"><option value="site">Сайт · 4 части (грузинские сайты)</option><option value="article">Статья (Грузия)</option><option value="fb">Facebook-статья</option></select>
<label>2. Концовка</label><select id="cta"><option value="da">«Да» — лайк и напишите «Да» в комментариях</option><option value="disc">Предложение комментарию (споры «Одни скажут / Другие возразят»)</option></select>
<label>3. Картинка</label><select id="img"><option value="ref">Генерировать с референса</option><option value="text">Генерировать по тексту</option><option value="none">Без картинки-модуля (как в оригинале)</option><option value="pruna">PRUNA (старый способ)</option></select>
<label>4. Размер картинки</label><select id="size"><option value="n">Обычный</option><option value="45">4:5 (1080×1350)</option></select>
<div id="labbox" style="display:none"><label>Текст</label><select id="lab"><option value="">Как обычно (5.6-luna)</option><option value="1">Тест: 6-luna + план + редактор</option></select></div>
<div class="row"><div><label>Номер таблицы</label><input id="tbl" inputmode="numeric" placeholder="например 358"></div><div><label>Потоков</label><select id="par"></select></div></div>
<details><summary>Ещё (по умолчанию не трогать)</summary><div class="row"><div><label>Сколько строк (лимит)</label><input id="lim" inputmode="numeric" value="400"></div><div><label>Качество картинки</label><select id="q"><option>low</option><option>medium</option></select></div></div></details>
</div>
<div class="card"><div class="desc" id="desc"></div><div class="meta" id="meta"></div><div class="err" id="err"></div><div class="res" id="link"></div>
<div class="btns"><button class="main" id="copy">Скопировать ссылку</button><button id="copy2">Скопировать с описанием</button><button id="dry">Проверить без запуска</button><button id="go">Запустить</button></div><div class="meta" id="msg"></div><div class="alts" id="alts"></div></div>
<div class="meta" style="margin-top:14px"><a href="/webhook/gen-launcher">Все типы по карточкам →</a> · <a href="/webhook/queue-panel">Панель очереди →</a></div>
</div>
<script>
const D=${DATA};const B='https://kuts.air2.top/webhook/';
const $=id=>document.getElementById(id);
const FMT={site:'Сайт · 4 части',article:'Статья (Грузия)',fb:'Facebook-статья'},CTA={da:'концовка «Да»',disc:'концовка — предложение комментарию (споры)'},IMG={ref:'картинка с референса',text:'картинка по тексту',none:'без картинки-модуля',pruna:'картинка PRUNA'},SZ={n:'обычный размер',45:'4:5'};
function find(f,c,i,s,lab){let hit=null;for(const [n,d] of Object.entries(D.dim)){if(!D.info[n])continue;if(d[0]==f&&d[1]==c&&d[2]==i&&d[3]==s){if(d[4]=='lab'){if(lab)return n;}else{hit=n;}}}return hit;}
function labAvail(){return !!find($('fmt').value,$('cta').value,$('img').value,$('size').value,true)&&find($('fmt').value,$('cta').value,$('img').value,$('size').value,true)!=find($('fmt').value,$('cta').value,$('img').value,$('size').value,false);}
for(let i=1;i<=10;i++){const o=document.createElement('option');o.value=i;o.textContent=i+(i==1?' поток':i<5?' потока':' потоков');$('par').appendChild(o);}
function cur(){const f=$('fmt').value,c=$('cta').value,i=$('img').value,s=$('size').value;const lab=$('lab').value=='1';return {f,c,i,s,type:find(f,c,i,s,lab)};}
function url(dry){const x=cur();if(!x.type)return null;const tb=$('tbl').value.trim();if(!tb||isNaN(Number(tb)))return null;let u=B+'dispatch-v2-go?type='+encodeURIComponent(x.type)+'&tableId='+tb+'&parallel='+$('par').value;const l=$('lim').value.trim();if(l&&!isNaN(Number(l)))u+='&limit='+l;if(x.i=='ref'||x.i=='text')u+='&quality='+$('q').value;if(dry)u+='&dry=1';return u;}
function descr(x){return FMT[x.f]+' · '+CTA[x.c]+' · '+IMG[x.i]+' · '+SZ[x.s]+' · '+$('par').value+' поток(а)';}
function upd(){const x=cur();$('labbox').style.display=labAvail()?'block':'none';if(!labAvail())$('lab').value='';
 const x2=cur();$('err').textContent='';$('alts').innerHTML='';
 if(!x2.type){$('desc').textContent='';$('meta').textContent='';$('link').textContent='';$('err').textContent='Такого сочетания нет: '+descr(x2).replace(/ · \\d+ поток.*$/,'')+'.';
  const alts=Object.entries(D.dim).filter(([n,d])=>D.info[n]&&d[4]!='lab'&&d[0]==x2.f&&d[1]==x2.c);const alt2=Object.entries(D.dim).filter(([n,d])=>D.info[n]&&d[4]!='lab'&&d[0]==x2.f&&d[1]!=x2.c&&d[2]==x2.i&&d[3]==x2.s);
  const box=$('alts');const mk=(n,d)=>{const b=document.createElement('button');b.textContent=FMT[d[0]]+' · '+(d[1]=='da'?'Да':'споры')+' · '+IMG[d[2]]+(d[3]=='45'?' · 4:5':'');b.onclick=()=>{$('fmt').value=d[0];$('cta').value=d[1];$('img').value=d[2];$('size').value=d[3];upd();};box.appendChild(b);};
  if(alts.length||alt2.length){const t=document.createElement('div');t.className='meta';t.textContent='Что есть для этого формата:';box.appendChild(t);(alt2.concat(alts)).slice(0,8).forEach(([n,d])=>mk(n,d));}
  ['copy','copy2','dry','go'].forEach(k=>$(k).disabled=true);return;}
 const inf=D.info[x2.type];$('desc').textContent=descr(x2);$('meta').textContent='тип: '+x2.type+(inf.last?' · последний запуск: '+inf.last:' · ещё не запускался')+(inf.act?' · сейчас в работе: '+inf.act:'');
 const u=url(false);$('link').textContent=u||'Укажите номер таблицы — и здесь появится ссылка';['copy','copy2','dry','go'].forEach(k=>$(k).disabled=!u);
 try{localStorage.setItem('gc',JSON.stringify({f:$('fmt').value,c:$('cta').value,i:$('img').value,s:$('size').value,t:$('tbl').value,p:$('par').value}));}catch(e){}}
function flash(t){$('msg').textContent=t;setTimeout(()=>{if($('msg').textContent==t)$('msg').textContent='';},2500);}
function copy(t){if(navigator.clipboard&&navigator.clipboard.writeText)return navigator.clipboard.writeText(t).then(()=>flash('Скопировано'),()=>fallback(t));fallback(t);}
function fallback(t){const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();try{document.execCommand('copy');flash('Скопировано');}catch(e){flash('Выделите ссылку вручную');}a.remove();}
$('copy').onclick=()=>{const u=url(false);if(u)copy(u);};
$('copy2').onclick=()=>{const u=url(false);if(u)copy(descr(cur())+', таблица '+$('tbl').value+':\\n'+u);};
$('dry').onclick=()=>{const u=url(true);if(u)window.open(u,'_blank');};
$('go').onclick=()=>{const u=url(false);if(u&&confirm('Запустить генерацию?\\n'+descr(cur())+'\\nТаблица '+$('tbl').value))window.open(u,'_blank');};
try{const s=JSON.parse(localStorage.getItem('gc')||'{}');if(s.f)$('fmt').value=s.f;if(s.c)$('cta').value=s.c;if(s.i)$('img').value=s.i;if(s.s)$('size').value=s.s;if(s.t)$('tbl').value=s.t;$('par').value=s.p||3;}catch(e){$('par').value=3;}
if(!$('par').value)$('par').value=3;
document.querySelectorAll('select,input').forEach(e=>e.addEventListener('input',upd));upd();
</script></body></html>`;
return [{ json: { html } }];
"""
def build():
    nodes=[{'name':'Page','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':PATH,'credentials':AUTH,'parameters':{'httpMethod':'GET','path':PATH,'authentication':'basicAuth','responseMode':'responseNode','options':{}}},
      pgn('Read registry',220,0,query=SQL), code('Build page',JS,440,0),
      {'name':'Send page','type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[660,0],'parameters':{'respondWith':'text','responseBody':'={{ $json.html }}','options':{'responseHeaders':{'entries':[{'name':'Content-Type','value':'text/html; charset=utf-8'}]}}}}]
    C=lambda n:{'node':n,'type':'main','index':0}
    conns={'Page':{'main':[[C('Read registry')]]},'Read registry':{'main':[[C('Build page')]]},'Build page':{'main':[[C('Send page')]]}}
    open('/tmp/x.js','w').write('async function f(){'+JS+'\n}')
    r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,r.stderr
    body={'name':'Конфигуратор ссылок генерации (формат · концовка · картинка · размер · потоки)','nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none'}}
    if os.path.exists(IDF): wid=open(IDF).read().strip(); req('PUT','/api/v1/workflows/'+wid,body)
    else: wid=req('POST','/api/v1/workflows',body)['id']; open(IDF,'w').write(wid)
    req('POST',f'/api/v1/workflows/{wid}/activate'); return wid
if __name__=='__main__': print(build())
