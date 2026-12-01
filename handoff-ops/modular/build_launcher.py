# Launcher page: one place with launch links for every generation type. New, separate workflow (prod untouched).
import sys,json,os
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/fbr/v2')
from n8n import req
from common import pgn, code, PG
A=json.load(open('/home/user/ops/fbr/auth_cred.json')); AUTH={'httpBasicAuth':{'id':A['id'],'name':'FB Comments page login'}}
IDF='/home/user/ops/modular/launcher.id'; PATH='gen-launcher'
# human descriptions per dispatcher type (from inventory 01.12); unknown new types still appear with their note
META={
 '4parts':            {'g':'Сайт · 4 части','t':'Сайт 4 части (оригинал)','img':'без картинки-модуля','f':'','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'MjMH0iRoOzuJbLej'},
 '4parts-remake':     {'g':'Сайт · 4 части','t':'Сайт 4 части + картинка с референса','img':'с референса','f':'обычная','cta':'Споры','txt':'5.6-luna','wf':'b9crSDPva1ILFdk2','note':'то же, что 4parts-remake-disc'},
 '4parts-remake-disc':{'g':'Сайт · 4 части','t':'Сайт 4 части + картинка с референса + споры','img':'с референса','f':'обычная','cta':'Споры','txt':'5.6-luna','wf':'b9crSDPva1ILFdk2'},
 '4parts-textimg':    {'g':'Сайт · 4 части','t':'Сайт 4 части + картинка по тексту','img':'по тексту','f':'обычная','cta':'Споры','txt':'5.6-luna','wf':'SJRXQ8StMsm7xHuQ'},
 '4parts-remake-4x5': {'g':'Сайт · 4 части','t':'Сайт 4 части + картинка с референса 4:5','img':'с референса','f':'4:5','cta':'Споры','txt':'5.6-luna','wf':'nUdjRofK6QwQVPoN'},
 '4parts-textimg-4x5':{'g':'Сайт · 4 части','t':'Сайт 4 части + картинка по тексту 4:5','img':'по тексту','f':'4:5','cta':'Споры','txt':'5.6-luna','wf':'msoWI9zZkB9gude7'},
 '4parts-remake-da':  {'g':'Сайт · 4 части','t':'Сайт 4 части + картинка с референса + «Да»','img':'с референса','f':'обычная','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'RVlvOaAwXpwhSfdO'},
 '4parts-textimg-da': {'g':'Сайт · 4 части','t':'Сайт 4 части + картинка по тексту + «Да»','img':'по тексту','f':'обычная','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'RkrZKhEInU523FzO'},
 '4parts-remake-da-4x5':{'g':'Сайт · 4 части','t':'Сайт 4 части + референс 4:5 + «Да»','img':'с референса','f':'4:5','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'dSfkltZhLfdK1nhZ'},
 '4parts-textimg-da-4x5':{'g':'Сайт · 4 части','t':'Сайт 4 части + по тексту 4:5 + «Да»','img':'по тексту','f':'4:5','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'icmNiVYbr8zDUJmX'},
 'article-remake-da': {'g':'Статья (Грузия)','t':'Статья + референс + «Да»','img':'с референса','f':'обычная','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'AkV9gsTV0YiY9MUL'},
 'article-textimg-da':{'g':'Статья (Грузия)','t':'Статья + по тексту + «Да»','img':'по тексту','f':'обычная','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'UFUbCEGDuPLCiOq7'},
 'article-remake-da-4x5':{'g':'Статья (Грузия)','t':'Статья + референс 4:5 + «Да»','img':'с референса','f':'4:5','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'ql9yQ260z7eog26j'},
 'article-textimg-da-4x5':{'g':'Статья (Грузия)','t':'Статья + по тексту 4:5 + «Да»','img':'по тексту','f':'4:5','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'mnwSYUVQzXpIdThK'},
 '4parts-remake-luna6':{'g':'Сайт · 4 части','t':'ТЕСТ: 6-luna + план + редактор (картинка с референса)','img':'с референса','f':'обычная','cta':'Споры','txt':'6-luna, 2 черновика, редактор, проверка фактов','wf':'oWsrehUhpezu7SMu','test':True},
 'pruna':             {'g':'Сайт · 4 части','t':'Сайт 4 части PRUNA (старый)','img':'PRUNA','f':'','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'q8KMMev2zMuKoJG2'},
 'article':           {'g':'Статья (Грузия)','t':'Статья (оригинал, imgjs)','img':'imgjs','f':'','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'ye78sZ2foRTQTRxd'},
 'article-remake':    {'g':'Статья (Грузия)','t':'Статья + картинка с референса','img':'с референса','f':'обычная','cta':'Споры','txt':'5.6-luna','wf':'PMtkf1sN3kWDg35F'},
 'article-textimg':   {'g':'Статья (Грузия)','t':'Статья + картинка по тексту','img':'по тексту','f':'обычная','cta':'Споры','txt':'5.6-luna','wf':'SCmk4Z2avk9fxc2B'},
 'article-remake-4x5':{'g':'Статья (Грузия)','t':'Статья + картинка с референса 4:5','img':'с референса','f':'4:5','cta':'Споры','txt':'5.6-luna','wf':'D7jLLDYPUuHNO1NC'},
 'article-textimg-4x5':{'g':'Статья (Грузия)','t':'Статья + картинка по тексту 4:5','img':'по тексту','f':'4:5','cta':'Споры','txt':'5.6-luna','wf':'k1fUNLvZYlOrHq5R'},
 'fb':                {'g':'FB-статья','t':'FB-статья (без картинки-модуля)','img':'без картинки-модуля','f':'','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'N15uCiA6vtuw9ksv'},
 'fb-remake':         {'g':'FB-статья','t':'FB-статья + картинка с референса','img':'с референса','f':'обычная','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'6BCyUdOypyUznHKu'},
 'fb-textimg':        {'g':'FB-статья','t':'FB-статья + картинка по тексту','img':'по тексту','f':'обычная','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'6qFITNr3uAcKIMcM'},
 'fb-remake-4x5':     {'g':'FB-статья','t':'FB-статья + картинка с референса 4:5','img':'с референса','f':'4:5','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'g3XsxMcRq71wb9LF'},
 'fb-textimg-4x5':    {'g':'FB-статья','t':'FB-статья + картинка по тексту 4:5','img':'по тексту','f':'4:5','cta':'«Лайк и Да»','txt':'5.6-luna','wf':'2fhPgOdL6EZ1YLZU'},
}
SQL="""select p.name, p.table_id, p.parallel, p.max_rows, coalesce(p.note,'') as note,
 (select max(j.started_at) from jobs j where j.type=p.name) as last_run,
 (select count(*) from jobs j where j.type=p.name and j.status='done') as done_jobs,
 (select count(*) from jobs j where j.type=p.name and j.status in ('queued','starting','running')) as active_jobs
from pipelines p order by p.id"""
JS="const META = "+json.dumps(META,ensure_ascii=False)+";\n"+r"""
const rows = $input.all().map(i => i.json).filter(r => r && r.name);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const B = 'https://kuts.air2.top/webhook/';
const groups = {};
for (const r of rows) { const m = META[r.name] || { g: 'Прочие типы', t: r.name, img: '', f: '', cta: '', txt: '', note: r.note };
  (groups[m.g] = groups[m.g] || []).push({ r, m }); }
const order = ['Сайт · 4 части', 'Статья (Грузия)', 'FB-статья', 'Прочие типы'];
const chip = (t, cls) => t ? '<span class="chip ' + (cls || '') + '">' + esc(t) + '</span>' : '';
let cards = '';
for (const g of order) { if (!groups[g]) continue; cards += '<h2>' + esc(g) + '</h2><div class="grid">';
  for (const { r, m } of groups[g]) {
    const hasImg = /референс|тексту/.test(m.img || '');
    const last = r.last_run ? new Date(r.last_run).toISOString().slice(0, 16).replace('T', ' ') + ' UTC' : 'не запускался';
    cards += '<div class="card' + (m.test ? ' test' : '') + '" data-type="' + esc(r.name) + '">'
      + '<div class="ttl">' + esc(m.t) + '</div><div class="type">type=' + esc(r.name) + '</div>'
      + '<div class="chips">' + chip(m.cta, m.cta && m.cta.includes('Да') ? 'da' : 'disc') + chip(m.img ? 'картинка: ' + m.img : '') + chip(m.f === '4:5' ? '4:5' : '') + chip(m.txt ? 'текст: ' + m.txt : '') + (m.test ? chip('ТЕСТ', 'testc') : '') + '</div>'
      + (m.note || r.note ? '<div class="note">' + esc(m.note || r.note) + '</div>' : '')
      + '<div class="meta">последний запуск: ' + esc(last) + ' · заданий выполнено: ' + esc(r.done_jobs) + (Number(r.active_jobs) ? ' · <b>сейчас в работе: ' + esc(r.active_jobs) + '</b>' : '') + (m.wf ? ' · workflow ' + esc(m.wf) : '') + '</div>'
      + '<div class="form"><label>Таблица <input class="tbl" inputmode="numeric" placeholder="номер" value="' + esc(r.table_id && r.table_id !== 123 ? r.table_id : '') + '"></label>'
      + '<label>Потоков <input class="par" inputmode="numeric" value="' + esc(r.parallel || 3) + '"></label>'
      + '<label>Строк <input class="lim" inputmode="numeric" value="400"></label>'
      + (hasImg ? '<label>Качество <select class="q"><option>low</option><option>medium</option></select></label>' : '') + '</div>'
      + '<div class="link"></div><div class="btns"><button class="dry">Проверить без запуска</button><button class="copy">Скопировать ссылку</button><button class="go">Запустить</button></div></div>'; }
  cards += '</div>'; }
const html = `<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Пульт генерации</title>
<style>
:root{--bg:#f5f6f8;--card:#fff;--fg:#1b1e23;--mut:#677;--line:#e4e7ec;--acc:#2563eb;--da:#b45309;--disc:#047857;--test:#7c3aed}
@media (prefers-color-scheme:dark){:root{--bg:#121417;--card:#1b1e23;--fg:#e8eaed;--mut:#9aa3ad;--line:#2b3037;--acc:#60a5fa;--da:#f59e0b;--disc:#34d399;--test:#a78bfa}}
*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:15px/1.45 -apple-system,Segoe UI,Roboto,Arial,sans-serif}
h1{font-size:22px;margin:4px 0}h2{font-size:17px;margin:22px 0 8px}.sub{color:var(--mut);margin-bottom:8px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}.card.test{border-color:var(--test)}
.ttl{font-weight:600}.type{font:12px ui-monospace,monospace;color:var(--mut)}.note{color:var(--mut);font-size:13px;margin-top:4px}.meta{color:var(--mut);font-size:12px;margin-top:6px}
.chips{margin-top:6px;display:flex;flex-wrap:wrap;gap:4px}.chip{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 8px}.chip.da{color:var(--da);border-color:var(--da)}.chip.disc{color:var(--disc);border-color:var(--disc)}.chip.testc{color:var(--test);border-color:var(--test)}
.form{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}.form label{font-size:12px;color:var(--mut);display:flex;flex-direction:column}
input,select{width:88px;padding:6px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg);font-size:14px}
.link{font:12px ui-monospace,monospace;word-break:break-all;color:var(--mut);margin-top:8px;min-height:16px}
.btns{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}button{padding:7px 10px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer;font-size:13px}button.go{background:var(--acc);color:#fff;border-color:var(--acc)}
.box{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;margin-top:8px}a{color:var(--acc)}
</style></head><body>
<h1>Пульт генерации</h1><div class="sub">Все типы из реестра диспетчера (таблица pipelines), страница каждый раз читает его заново. «Проверить без запуска» — ссылка с dry=1, ничего не запускает. «Запустить» ставит задание в очередь. <a href="${B}queue-panel" target="_blank">Панель очереди →</a></div>
${cards}
<h2>Перегенерация картинок</h2><div class="box"><div class="form" id="rg">
<label>Таблица <input id="rg_t" inputmode="numeric" placeholder="номер"></label>
<label>Способ <select id="rg_m"><option value="ref">с референса</option><option value="text">по тексту</option></select></label>
<label>Потоков <input id="rg_s" inputmode="numeric" value="4"></label>
<label>Качество <select id="rg_q"><option>low</option><option>medium</option></select></label>
<label>Формат <select id="rg_f"><option value="">обычный</option><option value="4x5">4:5</option></select></label></div>
<div class="link" id="rg_l"></div><div class="btns"><button id="rg_dry">Проверить без запуска</button><button id="rg_copy">Скопировать ссылку</button><button class="go" id="rg_go">Запустить</button></div></div>
<h2>Без ссылки в диспетчере</h2><div class="box note">Эти генераторы с «Лайк и Да» работают только прямым вебхуком (POST с данными строки), из браузера не запускаются: «Сайт 4 части + картинка с референса», оригинал — RVlvOaAwXpwhSfdO (get-post-4parts-sync-remake-br); «Sergey 3.1 website 4 parts» — 7agDMtiZL1FQqGP6; «Sergey 3.0 website only» — P93LFihtThF1NnRm.</div>
<script>
const B='${B}';
function cardUrl(c,dry){const t=c.dataset.type,tb=c.querySelector('.tbl').value.trim(),p=c.querySelector('.par').value.trim(),l=c.querySelector('.lim').value.trim(),q=c.querySelector('.q');
 if(!/^\\d+$/.test(tb))return null;let u=B+'dispatch-v2-go?type='+encodeURIComponent(t)+'&tableId='+tb;if(/^\\d+$/.test(p))u+='&parallel='+p;if(/^\\d+$/.test(l))u+='&limit='+l;if(q)u+='&quality='+q.value;if(dry)u+='&dry=1';return u;}
function rgUrl(dry){const t=document.getElementById('rg_t').value.trim();if(!/^\\d+$/.test(t))return null;const f=document.getElementById('rg_f').value;
 let u=B+(f?'regen-4x5-go':'regen-go')+'?table='+t+'&method='+document.getElementById('rg_m').value+'&streams='+(document.getElementById('rg_s').value.trim()||4)+'&quality='+document.getElementById('rg_q').value;if(dry)u+='&dry=1';return u;}
function upd(c){const u=cardUrl(c,false);c.querySelector('.link').textContent=u||'укажите номер таблицы';}
document.querySelectorAll('.card').forEach(c=>{c.querySelectorAll('input,select').forEach(e=>e.addEventListener('input',()=>upd(c)));upd(c);
 c.querySelector('.dry').onclick=()=>{const u=cardUrl(c,true);if(!u)return alert('Укажите номер таблицы');window.open(u,'_blank');};
 c.querySelector('.copy').onclick=()=>{const u=cardUrl(c,false);if(!u)return alert('Укажите номер таблицы');navigator.clipboard.writeText(u).then(()=>{c.querySelector('.copy').textContent='Скопировано';setTimeout(()=>c.querySelector('.copy').textContent='Скопировать ссылку',1500);});};
 c.querySelector('.go').onclick=()=>{const u=cardUrl(c,false);if(!u)return alert('Укажите номер таблицы');if(confirm('Запустить генерацию?\\n'+c.dataset.type+', таблица '+c.querySelector('.tbl').value))window.open(u,'_blank');};});
function rgupd(){document.getElementById('rg_l').textContent=rgUrl(false)||'укажите номер таблицы';}
document.querySelectorAll('#rg input,#rg select').forEach(e=>e.addEventListener('input',rgupd));rgupd();
document.getElementById('rg_dry').onclick=()=>{const u=rgUrl(true);if(!u)return alert('Укажите номер таблицы');window.open(u,'_blank');};
document.getElementById('rg_copy').onclick=()=>{const u=rgUrl(false);if(!u)return alert('Укажите номер таблицы');navigator.clipboard.writeText(u);};
document.getElementById('rg_go').onclick=()=>{const u=rgUrl(false);if(!u)return alert('Укажите номер таблицы');if(confirm('Запустить перегенерацию картинок?\\n'+u))window.open(u,'_blank');};
</script></body></html>`;
return [{ json: { html } }];
"""
def build():
    nodes=[{'name':'Page','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':PATH,'credentials':AUTH,'parameters':{'httpMethod':'GET','path':PATH,'authentication':'basicAuth','responseMode':'responseNode','options':{}}},
      pgn('Read registry',220,0,query=SQL), code('Build page',JS,440,0),
      {'name':'Send page','type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'position':[660,0],'parameters':{'respondWith':'text','responseBody':'={{ $json.html }}','options':{'responseHeaders':{'entries':[{'name':'Content-Type','value':'text/html; charset=utf-8'},{'name':'Cache-Control','value':'no-store'}]}}}}]
    C=lambda n:{'node':n,'type':'main','index':0}
    conns={'Page':{'main':[[C('Read registry')]]},'Read registry':{'main':[[C('Build page')]]},'Build page':{'main':[[C('Send page')]]}}
    open('/tmp/x.js','w').write('async function f(){'+JS+'\n}')
    import subprocess; r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,r.stderr
    body={'name':'Пульт генерации — ссылки на все типы (новый, только чтение реестра)','nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none'}}
    if os.path.exists(IDF): wid=open(IDF).read().strip(); req('PUT','/api/v1/workflows/'+wid,body)
    else: wid=req('POST','/api/v1/workflows',body)['id']; open(IDF,'w').write(wid)
    req('POST',f'/api/v1/workflows/{wid}/activate'); return wid
if __name__=='__main__': print(build())
