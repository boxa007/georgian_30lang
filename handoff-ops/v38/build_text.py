"""LEGO 3.8 · text [full article]: статья -> план -> 4..10 частей -> заголовок (строка 203) -> блок перехода."""
import json,sys,uuid
sys.path.insert(0,'/home/user/ops')
from n8n import req
D='/home/user/ops/v38/'
ids=json.load(open(D+'ids.json'))
PLAN=open(D+'prompt_plan.txt').read(); WRITE=open(D+'prompt_write.txt').read()
BR='https://kuts.air2.top:8443/api/database'
TOKC={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
OAI={'openAiApi':{'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}}
nodes=[];con={};x=[0]
def add(name,typ,ver,params,cred=None,**kw):
    n={'id':str(uuid.uuid4()),'name':name,'type':'n8n-nodes-base.'+typ,'typeVersion':ver,'position':[x[0],0],'parameters':params};x[0]+=220
    if cred:n['credentials']=cred
    n.update(kw);nodes.append(n)
def link(a,b,out=0):
    m=con.setdefault(a,{'main':[]})['main']
    while len(m)<=out: m.append([])
    m[out].append({'node':b,'type':'main','index':0})
code=lambda n,js:add(n,'code',2,{'jsCode':js})
def iff(n,expr): add(n,'if',2.2,{'conditions':{'options':{'caseSensitive':True,'typeValidation':'loose','version':2},'combinator':'and','conditions':[{'id':str(uuid.uuid4()),'leftValue':expr,'rightValue':'','operator':{'type':'boolean','operation':'true','singleValue':True}}]},'options':{}})
add('Start','executeWorkflowTrigger',1.1,{'inputSource':'passthrough'})
add('Источник','executeWorkflow',1.2,{'source':'database','workflowId':{'__rl':True,'value':ids['source'],'mode':'id'},'workflowInputs':{'mappingMode':'defineBelow','value':{}},'mode':'once','options':{'waitForSubWorkflow':True}})
iff('Статья есть?','={{ $json.ok }}')
add('Промпты 980','httpRequest',4.2,{'url':BR+'/rows/table/980/?user_field_names=true&size=200','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':60000}},TOKC,retryOnFail=True)
code('Подготовка','const PLAN='+json.dumps(PLAN,ensure_ascii=False)+';const WRITE='+json.dumps(WRITE,ensure_ascii=False)+r''';
const src=$('Источник').first().json; const row=$('Start').first().json.row||{};
const lang=String(row.lang||'').trim()||'english';
const rows=$input.first().json.results||[]; const p=id=>String((rows.find(r=>r.id===id)||{}).prompt||'');
const paras=src.article_text.split(/\n\s*\n|\n/).map(s=>s.trim()).filter(Boolean);
const blocks=[]; let cur=''; for(const q of paras){ cur+=(cur?'\n':'')+q; if(cur.length>=450){blocks.push(cur);cur='';} } if(cur)blocks.push(cur);
const L=src.article_text.length;
const N=Math.max(4,Math.min(10,Math.round(L*0.5/4000)));
const short=L<N*4000;
const range=i=> i===0?[3000,3800] : i===1?[3000,3600] : i===N-1?[4000,5500] : [3500,4500];
const planMode= short ? 'Статья короче нужного объёма: сюжет и финал не меняй, но каждую сцену сделай подробной (диалог, действия, детали) — равномерно во всех частях, не вводя новых линий и тайн.' : 'Статья длиннее нужного: убери воду, повторы, внутренние монологи и второстепенные линии; не добавляй событий, которых нет.';
const writeMode= short ? 'Расширяй сцены из отрывков диалогами и действиями, сюжет, факты и финал не меняй, новых героев и тайн не добавляй.' : 'Только то, что есть в плане и отрывках; ничего не придумывай.';
const rules=p(201).split('{{ЯЗЫК}}').join(lang);
const sys=PLAN.split('{{N}}').join(N).split('{{N-1}}').join(N-1).split('{{ЯЗЫК}}').join(lang).split('{{MODE}}').join(planMode);
const state={lang,N,blocks,ranges:[...Array(N).keys()].map(range),writeMode,write:WRITE,head:p(203),rules,title:paras[0].replace(/^#+\s*/,'').slice(0,250),phase:'plan',k:0,parts:[],usage:[],short,len:L};
const user=blocks.map((b,i)=>'['+i+'] '+b).join('\n\n');
return [{json:{state,req:{model:'gpt-6-luna',max_output_tokens:30000,reasoning:{effort:'medium'},input:[{role:'system',content:sys},{role:'user',content:user}],store:false}}}];''')
add('Модель','httpRequest',4.2,{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.req) }}','options':{'timeout':600000}},OAI,retryOnFail=True,maxTries=3,waitBetweenTries=5000,onError='continueRegularOutput')
code('Шаг',r'''const prevNode=$runIndex===0?'Подготовка':'Шаг';
const st=(prevNode==='Подготовка'?$('Подготовка').first().json:$('Шаг').all(0,$runIndex-1)[0].json).state;
const r=$input.first().json;
const msg=(r.output||[]).find(o=>o.type==='message'); const out=msg?String(msg.content[0].text||'').trim():'';
const fail=m=>[{json:{done:true,ok:false,error:m,state:st,req:{}}}];
if(!out) return fail('модель не ответила на шаге '+st.phase+': '+JSON.stringify(r.error||r.status||'').slice(0,160));
st.usage.push({id:r.id,model:r.model,usage:r.usage});
const J=()=>{try{return JSON.parse(out.match(/\{[\s\S]*\}/)[0])}catch(e){return null}};
const ask=(system,user,max,effort)=>({model:'gpt-6-luna',max_output_tokens:max,reasoning:{effort},input:[{role:'system',content:system},{role:'user',content:user}],store:false});
const writeReq=k=>{ const P=st.plan.parts[k]; const [lo,hi]=st.ranges[k];
  const ids=[...new Set(P.scenes.flatMap(s=>s.blocks||[]))].filter(i=>i>=0&&i<st.blocks.length).sort((a,b)=>a-b);
  const sys=st.write.split('{{ЯЗЫК}}').join(st.lang).split('{{LO}}').join(lo).split('{{HI}}').join(hi).split('{{MID}}').join(Math.round(lo+(hi-lo)*0.6)).split('{{PER}}').join(Math.round((lo+(hi-lo)*0.45)/3)).split('{{PAR3}}').join(Math.round((lo+(hi-lo)*0.45)/3/110)).split('{{MODE}}').join(st.writeMode);
  const u=['СЛОВАРЬ ИМЁН:',Object.entries(st.plan.names||{}).map(([a,b])=>a+' → '+b).join('\n'),'ЛИЦА:',(st.plan.cast||[]).join('\n'),'ОБРАЩЕНИЯ:',(st.plan.address||[]).join('\n'),
    'ЧАСТЬ '+(k+1)+' ИЗ '+st.N,'СЦЕНЫ:',P.scenes.map((s,n)=>(n+1)+') Где: '+s.where+'. Кто: '+s.who+'. Что: '+s.what).join('\n'),
    'НОВЫЕ ЛИЦА:',(P.intro||[]).join('\n'),'SETUP:',(P.setup||[]).join('\n'),'CLUES:',(P.clues||[]).join('\n'),
    'CLIFF: '+(k<st.N-1?P.cliff:'нет, это развязка'),'КОНЕЦ ПРЕДЫДУЩЕЙ ЧАСТИ:',k?st.parts[k-1].slice(-1200):'(это первая часть)','ОТРЫВКИ СТАТЬИ:',ids.map(i=>st.blocks[i]).join('\n\n')].join('\n');
  return ask(sys,u,12000,'medium'); };
if(st.phase==='plan'){ const pl=J(); if(!pl||!Array.isArray(pl.parts)||pl.parts.length<4||pl.parts.some(p=>!Array.isArray(p.scenes)||!p.scenes.length)) return fail('план не разобран');
  st.plan=pl; st.N=Math.min(pl.parts.length,10); st.ranges=st.ranges.slice(0,st.N); while(st.ranges.length<st.N) st.ranges.push([3500,4500]); st.ranges[st.N-1]=[4000,5500];
  st.phase='part'; return [{json:{done:false,state:st,req:writeReq(0)}}]; }
const CYR=/[А-Яа-яЁёІіЇїЄєҐґ]/; const latinLang=!/^(ru|rus|russian|рус|uk|ua|ukrain|укр|bg|bulg|болг|sr|serb|серб|kk|kaz|be|bel|mk|ge|geo|груз|hy|arm|арм|he|ar|el|greek)/i.test(st.lang);
if(st.phase==='fix'){ let arr=null; try{arr=JSON.parse(out.match(/\[[\s\S]*\]/)[0])}catch(e){}
  if(Array.isArray(arr)&&arr.length===st.bad.length){ let t=st.parts[st.k-1]; st.bad.forEach((b,i)=>{ t=t.split(b).join(String(arr[i])); }); st.parts[st.k-1]=t; }
  st.phase='part'; }
else if(st.phase==='part'){ let t=out.replace(/^#+.*\n+/,''); const [lo,hi]=st.ranges[st.k]; const off=n=>n<lo?lo-n:n>hi?n-hi:0;
  if(st.first===undefined && off(t.length)>0){ st.first=t; const rq=writeReq(st.k);
    rq.input.push({role:'assistant',content:t},{role:'user',content:'Получилось '+t.length+' знаков, а нужно от '+lo+' до '+hi+'. '+(t.length<lo?'Разверни сцены репликами и действиями из отрывков, ничего не выдумывая.':'Сократи: убери повторы и второстепенные реплики, сцены и обрыв сохрани.')+' Верни полный текст части.'});
    return [{json:{done:false,state:st,req:rq}}]; }
  if(st.first!==undefined){ if(off(st.first.length)<off(t.length)) t=st.first; st.retries=(st.retries||0)+1; delete st.first; }
  if(t.length<1500) return fail('часть '+(st.k+1)+' получилась слишком короткой ('+t.length+')'); st.parts.push(t); st.k++;
  if(latinLang){ const bad=[...new Set(st.parts[st.k-1].split(/(?<=[.!?…”"])\s+|\n+/).filter(x=>CYR.test(x)))];
    if(bad.length){ st.bad=bad; st.phase='fix'; return [{json:{done:false,state:st,req:ask('Перепиши каждое предложение полностью на языке '+st.lang+' (ни одной кириллической буквы), сохранив смысл. Верни только JSON-массив строк той же длины и в том же порядке.',JSON.stringify(bad),4000,'low')}}]; } } }
if(st.phase==='part'){
  if(st.k<st.N) return [{json:{done:false,state:st,req:writeReq(st.k)}}];
  st.phase='head'; const sys=st.head.split('{{ПРАВИЛА}}').join(st.rules).split('{{ОСНОВА}}').join(st.title).split('{{ИСХОДНИК}}').join(st.parts[0]).split('{{ЯЗЫК}}').join(st.lang);
  return [{json:{done:false,state:st,req:ask(sys,'Верни только JSON {"headline":"..."} — лучший заголовок на языке '+st.lang+', без спойлеров дальше первой части.',6000,'low')}}]; }
if(st.phase==='head'){ const j=J(); st.headline=String((j&&(j.headline||j.title||j.best))||out.split('\n')[0]).replace(/^["«]|["»]$/g,'').slice(0,230);
  st.phase='fields'; const sys='Ты пишешь на языке '+st.lang+'. Верни ТОЛЬКО JSON с короткими строками на этом языке: cta_part1 (призыв под постом читать продолжение в первом комментарии), cta_part2 (призыв в конце комментария перейти на сайт), part2_label, part3_label, part4_label (как «ЧАСТЬ 2»), final_badge (пометка «ПРОДОЛЖЕНИЕ» если дальше ещё части, иначе «ФИНАЛЬНАЯ ЧАСТЬ»), final_title, final_lead (2 предложения, без спойлеров), final_quote (интригующая цитата из части 4 без раскрытия), final_button (кнопка перехода), final_note (с 👇), next_button (кнопка «читать следующую часть»).';
  return [{json:{done:false,state:st,req:ask(sys,'Частей всего: '+st.N+'\nЧАСТЬ 1 (конец): '+st.parts[0].slice(-900)+'\nЧАСТЬ 4: '+st.parts[3].slice(0,2500),4000,'low')}}]; }
const f=J(); if(!f) return fail('блок перехода не разобран'); st.fields=f; return [{json:{done:true,ok:true,state:st,req:{}}}];''')
iff('Готово?','={{ $json.done }}')
code('Out',r'''const ex=n=>{try{return $(n).isExecuted}catch(e){return false}};
if(ex('Пометить старый')) return [{json:$('Пометить старый').first().json}];
if(!ex('Подготовка')){ const s=$('Источник').first().json; return [{json:{ok:false,story:null,meta:{error:s.error||'статья не получена'}}}]; }
const j=$input.first().json; const st=j.state; const src=$('Источник').first().json;
if(!j.ok) return [{json:{ok:false,story:null,meta:{error:j.error,usage:st.usage}}}];
const f=st.fields;
const story={headline:st.headline, part1:st.parts[0], part2:st.parts[1], part3:st.parts[2], part4:st.parts[3], extra_parts:st.parts.slice(4), ...f, parse_mode:'full-article-3.8', validation:{parts:st.N, lengths:st.parts.map(p=>p.length)}, web_url:src.web_url};
return [{json:{ok:true,story,meta:{retries:st.retries||0,parts:st.N,lengths:st.parts.map(p=>p.length),source_chars:st.len,expanded:st.short,web_url:src.web_url,source:src.source,usage:st.usage}}}];''')
link('Start','Источник');link('Источник','Статья есть?');link('Статья есть?','Промпты 980');iff('Нет ссылки?','={{ $json.no_link === true }}')
add('Старый метод','executeWorkflow',1.2,{'source':'database','workflowId':{'__rl':True,'value':'07VfGSqNSygmXWB1','mode':'id'},'workflowInputs':{'mappingMode':'defineBelow','value':{}},'mode':'once','options':{'waitForSubWorkflow':True}})
add('Вход старого','code',2,{'jsCode':"return [{json:{row:$('Start').first().json.row}}];"})
add('Пометить старый','code',2,{'jsCode':"const r=$input.first().json; const why=$('Источник').first().json.error; if(r.story){ r.story.fallback_note='3.8: '+why+'; сгенерировано старым методом (2.8) по тексту поста'; } return [{json:{...r, meta:{...(r.meta||{}), fallback:why}}}];"})
link('Статья есть?','Нет ссылки?',1);link('Нет ссылки?','Вход старого');link('Вход старого','Старый метод');link('Старый метод','Пометить старый');link('Нет ссылки?','Out',1)
link('Промпты 980','Подготовка');link('Подготовка','Модель');link('Модель','Шаг');link('Шаг','Готово?');link('Готово?','Out');link('Готово?','Модель',1)
wf={'name':'LEGO 3.8 · text [full article]','nodes':nodes,'connections':con,'settings':{'executionOrder':'v1','executionTimeout':1500}}
if ids.get('text'): req('PUT','/api/v1/workflows/'+ids['text'],wf); wid=ids['text']
else:
    wid=req('POST','/api/v1/workflows',wf)['id']; ids['text']=wid; json.dump(ids,open(D+'ids.json','w'))
try: req('POST',f'/api/v1/workflows/{wid}/activate',{})
except Exception as e: print('activate',str(e)[:200])
print('text',wid)
