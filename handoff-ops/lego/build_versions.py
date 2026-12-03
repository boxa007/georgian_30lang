# LEGO · versions: страница «Версии блоков» + кнопка отката. Вход как у lego-config (тот же пароль). Данные: lego_blocks + lego_versions (Postgres).
# Откат: версия из lego_versions -> PUT в n8n API (credential LEGO_AUTH) с предварительным снимком текущего состояния и последующим снимком результата.
import sys,json,os,copy,uuid,re; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
from n8n import req
PATH='lego-versions'; IDF='/home/user/ops/lego/versions.id'; CFG=open('/home/user/ops/lego/config.id').read().strip()
KEYCRED={'httpHeaderAuth':{'id':'IzjsRlukNFPyYBXt','name':'LEGO_AUTH'}}
SETK="['executionOrder','timezone','saveManualExecutions','executionTimeout','errorWorkflow','saveDataSuccessExecution','saveDataErrorExecution','saveExecutionProgress','callerPolicy']"
def http(name,method,url,body=None,err=None):
    p={'method':method,'url':url,'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':60000}}
    if body: p.update({'sendBody':True,'specifyBody':'json','jsonBody':body})
    d={'name':name,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'parameters':p,'credentials':KEYCRED}
    if err: d['onError']=err
    return d
HTML=r"""const rows = $input.all().map(i => i.json).filter(r => r && r.key);
const blocks = {}; for (const r of rows) { const b = blocks[r.key] || (blocks[r.key] = { key: r.key, title: r.title, kind: r.kind, vc: r.vc_key, vs: [] }); if (r.n) b.vs.push({ n: Number(r.n), ts: r.ts, msg: r.msg, nodes: Number(r.node_count) || 0 }); }
const DATA = JSON.stringify(Object.values(blocks));
const html = `<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Версии блоков LEGO</title>
<style>:root{--bg:#f5f6f8;--card:#fff;--fg:#1b1e23;--mut:#667;--line:#dfe3e8;--acc:#2563eb;--ok:#047857;--bad:#b91c1c}@media (prefers-color-scheme:dark){:root{--bg:#121417;--card:#1b1e23;--fg:#e8eaed;--mut:#9aa3ad;--line:#2b3037;--acc:#60a5fa;--ok:#34d399;--bad:#f87171}}
*{box-sizing:border-box}body{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:16px/1.45 -apple-system,Segoe UI,Roboto,Arial,sans-serif}.wrap{max-width:760px;margin:0 auto}h1{font-size:22px;margin:4px 0 2px}.sub{color:var(--mut);font-size:14px;margin-bottom:10px}
.kind{margin:18px 0 6px;font-weight:700;text-transform:uppercase;font-size:13px;color:var(--mut)}.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px;margin-top:8px}
.top{display:flex;justify-content:space-between;gap:8px;align-items:center}.t{font-weight:600}.k{color:var(--mut);font-size:13px}.cur{font-size:13px;color:var(--ok)}
details{margin-top:8px}summary{cursor:pointer;color:var(--acc)}.v{display:flex;justify-content:space-between;gap:8px;align-items:center;padding:8px 0;border-top:1px solid var(--line);font-size:14px}.v .m{color:var(--mut);font-size:13px}
button{padding:8px 12px;border-radius:10px;border:1px solid var(--line);background:var(--bg);color:var(--fg);cursor:pointer;font-size:14px}button.rb{border-color:var(--acc);color:var(--acc)}button:disabled{opacity:.5}
#msg{position:sticky;top:0;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px;margin-bottom:8px;display:none}a{color:var(--acc)}</style></head><body><div class="wrap">
<h1>Версии блоков LEGO</h1><div class="sub">Каждый блок хранит историю изменений. «Откатить» возвращает блок на выбранную версию; перед откатом текущее состояние сохраняется (его можно вернуть тем же способом).</div>
<div id="msg"></div><div id="list"></div>
<div class="sub" style="margin-top:16px"><a href="/webhook/lego-config">Конфигуратор ссылок →</a> · <a href="/webhook/lego-dispatch?status=1">Статус диспетчера →</a></div></div>
<script>
const D=${DATA};const KIND={text:'Текст',cta:'Концовка',image:'Картинка',layout:'Верстка',publish:'Публикация',worker:'Воркер'};const $=id=>document.getElementById(id);
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function render(){const by={};D.forEach(b=>(by[b.kind]=by[b.kind]||[]).push(b));let h='';
 for(const k of Object.keys(KIND)){if(!by[k])continue;h+='<div class="kind">'+KIND[k]+'</div>';
  for(const b of by[k]){const vs=b.vs.slice().sort((a,c)=>c.n-a.n);const last=vs[0];
   h+='<div class="card"><div class="top"><div><div class="t">'+esc(b.title)+'</div><div class="k">'+esc(b.key)+'</div></div><div class="cur">'+(last?'версия '+last.n+' · '+esc(last.ts):'нет снимков')+'</div></div>';
   if(vs.length){h+='<details><summary>История ('+vs.length+')</summary>';
    for(const v of vs){h+='<div class="v"><div><b>v'+v.n+'</b> · '+esc(v.ts)+' · узлов '+v.nodes+'<div class="m">'+esc(v.msg)+'</div></div><button class="rb" data-k="'+esc(b.vc)+'" data-n="'+v.n+'" data-t="'+esc(b.title)+'">Откатить</button></div>';}
    h+='</details>';}
   h+='</div>';}}
 $('list').innerHTML=h||'<div class="card">Блоков пока нет.</div>';
 document.querySelectorAll('button.rb').forEach(btn=>btn.onclick=async()=>{const k=btn.dataset.k,n=Number(btn.dataset.n);
  if(!confirm('Откатить «'+btn.dataset.t+'» на версию '+n+'?\\nТекущее состояние будет сохранено отдельной версией.'))return;
  document.querySelectorAll('button').forEach(x=>x.disabled=true);const m=$('msg');m.style.display='block';m.textContent='Откатываю…';
  try{const r=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({act:'rollback',key:k,n:n})});const j=await r.json();
   m.textContent=j.ok?('Готово: «'+btn.dataset.t+'» откатан на версию '+n+'. Страница обновится.'):('Не получилось: '+(j.error||'ошибка'));if(j.ok)setTimeout(()=>location.reload(),1500);else document.querySelectorAll('button').forEach(x=>x.disabled=false);}
  catch(e){m.textContent='Ошибка связи: '+e;document.querySelectorAll('button').forEach(x=>x.disabled=false);}});}
render();
</script></body></html>`;
const sc = ($('Check').first().json || {}).setcookie || '';
return [{ json: { html, sc, has: !!sc } }];
"""
READ="""select b.kind,b.key,b.title,b.vc_key,v.n,v.ts,v.msg,v.node_count from lego_blocks b left join lego_versions v on v.key=b.vc_key where b.enabled order by b.kind,b.key,v.n desc"""
def build():
    cfg=req('GET','/api/v1/workflows/'+CFG); keep=['Page GET','Page POST','Check','Is page?','Login page','Send login','New cookie?','Send page + cookie','Send page']
    nodes=[copy.deepcopy(n) for n in cfg['nodes'] if n['name'] in keep]
    for n in nodes:
        if n['type'].endswith('.webhook'): n['parameters']['path']=PATH; n['webhookId']=PATH+'-'+n['name'].split()[-1].lower()
        if n['name']=='Check': n['parameters']['jsCode']=n['parameters']['jsCode'].replace('/webhook/lego-config','/webhook/'+PATH).replace('Path=/webhook/gen-config','Path=/webhook/'+PATH)
        n['id']=str(uuid.uuid4())
    y=lambda i:[880+220*i,0]
    def put(d,x,yy): d['id']=str(uuid.uuid4()); d['position']=[x,yy]; nodes.append(d)
    BODY="(() => { try { return $('Page POST').first().json.body || {}; } catch (e) { return {}; } })()"
    put(ifn('Is rollback?',[cond('={{ ('+BODY+').act }}','equals','rollback')]),660,0)
    put(pg('Read versions',READ),880,-160)
    put({'name':'Build page','type':'n8n-nodes-base.code','typeVersion':2,'parameters':{'jsCode':'// JS-ИСКЛЮЧЕНИЕ: собирает HTML-страницу версий из строк БД\n'+HTML}},1100,-160)
    put(pg('Rb get',"select b.wf_id, b.vc_key as key, v.n, v.wf, v.active, (select coalesce(max(n),0)+1 from lego_versions where key=b.vc_key) as nxt from lego_blocks b join lego_versions v on v.key=b.vc_key where b.vc_key=$1 and v.n=$2::int and b.enabled",
        "={{ [ "+BODY+".key, "+BODY+".n ] }}"),880,160)
    put(ifn('Rb ok?',[cond('={{ $json.wf_id }}','notEmpty'),cond("={{ ($json.wf||{}).name }}",'startsWith','LEGO')]),1100,160)
    put(http('Rb current','GET',"=https://kuts.air2.top/api/v1/workflows/{{ $('Rb get').first().json.wf_id }}"),1320,100)
    CUR="$('Rb current').first().json"
    put(pg('Rb save pre',"insert into lego_versions(key,n,sha,ts,msg,node_count,active,wf) values($1,$2::int,left(md5($6::text),12),to_char(now(),'YYYY-MM-DD HH24:MI:SS'),$3,$4::int,$5::boolean,$6::jsonb) on conflict (key,n) do nothing returning n",
        "={{ [ $('Rb get').first().json.key, $('Rb get').first().json.nxt, 'авто: перед откатом на v'+$('Rb get').first().json.n, ("+CUR+".nodes||[]).length, !!"+CUR+".active, JSON.stringify({name:"+CUR+".name,nodes:"+CUR+".nodes,connections:"+CUR+".connections,settings:Object.fromEntries(Object.entries("+CUR+".settings||{}).filter(([k])=>"+SETK+".includes(k)))}) ] }}"),1540,100)
    put(http('Rb deactivate','POST',"=https://kuts.air2.top/api/v1/workflows/{{ $('Rb get').first().json.wf_id }}/deactivate",err='continueRegularOutput'),1760,100)
    put(http('Rb put','PUT',"=https://kuts.air2.top/api/v1/workflows/{{ $('Rb get').first().json.wf_id }}","={{ JSON.stringify($('Rb get').first().json.wf) }}"),1980,100)
    put(ifn('Was active?',[cond("={{ !!"+CUR+".active || !!$('Rb get').first().json.active }}",'true',typ='boolean')]),2200,100)
    put(http('Rb activate','POST',"=https://kuts.air2.top/api/v1/workflows/{{ $('Rb get').first().json.wf_id }}/activate",err='continueRegularOutput'),2420,40)
    put(pg('Rb save post',"insert into lego_versions(key,n,sha,ts,msg,node_count,active,wf) values($1,$2::int,left(md5($5::text),12),to_char(now(),'YYYY-MM-DD HH24:MI:SS'),$3,$4::int,$6::boolean,$5::jsonb) on conflict (key,n) do nothing returning n",
        "={{ [ $('Rb get').first().json.key, $('Rb get').first().json.nxt + 1, 'откат на v'+$('Rb get').first().json.n+' (кнопка на странице)', ($('Rb get').first().json.wf.nodes||[]).length, JSON.stringify($('Rb get').first().json.wf), !!$('Rb get').first().json.active || !!"+CUR+".active ] }}"),2640,100)
    put(setn('Rb reply',[('ok','={{ true }}','boolean'),('key',"={{ $('Rb get').first().json.key }}",'string'),('to',"={{ $('Rb get').first().json.n }}",'number')],keep=False),2860,100)
    put(setn('Rb denied',[('ok','={{ false }}','boolean'),('error','блок не найден в реестре, версия отсутствует или это не LEGO-workflow','string')],keep=False),1320,260)
    put({'name':'Send json','type':'n8n-nodes-base.respondToWebhook','typeVersion':1.1,'parameters':{'respondWith':'json','responseBody':'={{ $json }}','options':{}}},3080,160)
    put(sticky('Sticky','LEGO · versions: страница версий блоков + откат. Вход по паролю (как lego-config). Откат: версия из lego_versions -> PUT в n8n API через credential LEGO_AUTH; до и после — снимки. Откатывать можно только блоки из lego_blocks и только workflow с именем «LEGO…».\nJS-ИСКЛЮЧЕНИЕ: Build page (HTML).',w=520,h=200),0,300)
    C=cfg['connections']; conn={k:copy.deepcopy(C[k]) for k in('Page GET','Page POST','Check','Login page','New cookie?') if k in C}
    conn['Is page?']={'main':[[{'node':'Is rollback?','type':'main','index':0}],[{'node':'Login page','type':'main','index':0}]]}
    L=lambda a,b,i=0:conn.setdefault(a,{'main':[]})['main'].append([{'node':b,'type':'main','index':0}]) if False else None
    def link(a,b,out=0):
        o=conn.setdefault(a,{'main':[]})['main']
        while len(o)<=out: o.append([])
        o[out].append({'node':b,'type':'main','index':0})
    link('Is rollback?','Rb get',0); link('Is rollback?','Read versions',1); link('Read versions','Build page'); link('Build page','New cookie?')
    link('Rb get','Rb ok?'); link('Rb ok?','Rb current',0); link('Rb ok?','Rb denied',1); link('Rb current','Rb save pre'); link('Rb save pre','Rb deactivate'); link('Rb deactivate','Rb put'); link('Rb put','Was active?')
    link('Was active?','Rb activate',0); link('Was active?','Rb save post',1); link('Rb activate','Rb save post'); link('Rb save post','Rb reply'); link('Rb reply','Send json'); link('Rb denied','Send json')
    body={'name':'LEGO · versions (версии блоков и откат)','nodes':nodes,'connections':conn,'settings':{'executionOrder':'v1','saveDataSuccessExecution':'none'}}
    if os.path.exists(IDF): wid=open(IDF).read().strip(); req('PUT','/api/v1/workflows/'+wid,body)
    else: wid=req('POST','/api/v1/workflows',body)['id']; open(IDF,'w').write(wid)
    req('POST',f'/api/v1/workflows/{wid}/activate'); return wid
if __name__=='__main__': print(build())
