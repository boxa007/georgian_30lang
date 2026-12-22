import sys,json,time,subprocess,tempfile,os
sys.path.insert(0,'/home/user/ops')
import br_write
from n8n import req
D='/home/user/ops/exp34/funnel/'
RD=lambda f:open(D+f,encoding='utf-8').read()
PS=RD('prompt_v28_plan_system.txt'); WS=RD('prompt_v24_write_system.txt'); ES=RD('prompt_v24_edit_system.txt'); PR=RD('prompt_v27_proof_system.txt')
HP=br_write.br_call('GET','rows/table/980/203/?user_field_names=true')['body']['prompt']
RULES=br_write.br_call('GET','rows/table/980/201/?user_field_names=true')['body']['prompt']
J=lambda s:json.dumps(s,ensure_ascii=False)
HELP=r'''
function txt(r){ if(r && r.output_text) return r.output_text; let s=''; for(const o of ((r&&r.output)||[])){ if(o.type==='message'){ for(const c of (o.content||[])){ if(c.text) s+=c.text; } } } return s.trim(); }
function cost(r){ const u=(r&&r.usage)||{}; return ((u.input_tokens||0)*0.1+(u.output_tokens||0)*0.5)/1e6; }
'''
POST=r'''
const NAMES=[['Миколу','Николая'],['Миколы','Николая'],['Миколе','Николаю'],['Миколой','Николаем'],['Микола','Николай'],['Олену','Елену'],['Олены','Елены'],['Олене','Елене'],['Оленой','Еленой'],['Олена','Елена']];
function norm(t){ t=t.replace(/[ \t]*=== ЧАСТЬ (\d) ===[ \t]*/g,'\n\n=== ЧАСТЬ $1 ===\n\n'); return t.replace(/\n{3,}/g,'\n\n').trim(); }
function post(t){ t=t.replace(/^\s*===(?!\s*ЧАСТЬ)[^=\n]*===\s*$/gm,''); for(const [a,b] of NAMES){ t=t.replace(new RegExp('(?<![А-Яа-яЁё])'+a+'(?![А-Яа-яЁё])','g'),b); } return norm(t); }
const BAD=/[A-Za-z]|[іїєґІЇЄҐ]/;
const FP=new RegExp('(?<![А-Яа-яЁё])(я|мне|меня|мной|мною|мы|нас|нам|нами|мой|моя|моё|мои|моего|моей|моих|моим)(?![А-Яа-яЁё])','gi');
const narr=p=>p.split('\n').filter(l=>l.trim()&&!l.trim().startsWith('—')).join('\n');
function fpRate(p){ const n=narr(p); return ((n.match(FP)||[]).length*1000)/Math.max(1,n.length); }
function partsOf(story){ return story.split(/=== ЧАСТЬ \d ===/).map(s=>s.trim()).filter(s=>s.length>0); }
'''
def mk(effort,mx,sysvar,userexpr):
    m=("[{role:'system',content:%s},{role:'user',content:%s}]"%(sysvar,userexpr)) if sysvar else ("[{role:'user',content:%s}]"%userexpr)
    return "{model:'gpt-6-luna',max_output_tokens:%d,reasoning:{effort:'%s'},input:%s,store:false}"%(mx,effort,m)
def T(js,**kw):
    for k,v in kw.items(): js=js.replace('%%'+k+'%%',v)
    return js
c_plan=HELP+T(r'''
const inp=$input.first().json; const donor=(inp.body&&inp.body.donor)||inp.donor;
if(!donor||donor.length<500) throw new Error('donor missing or too short');
const SYS=%%PS%%;
return [{json:{donor,t0:Date.now(),req:%%REQ%%}}];
''',PS=J(PS),REQ=mk('medium',40000,'SYS',"'ДОНОР:\\n'+donor"))
c_checkplan=HELP+r'''
const r=$input.first().json; const tx=txt(r); const m=tx.match(/<plan>([\s\S]*?)<\/plan>/); const plan=(m?m[1]:tx).trim();
return [{json:{ok:plan.length>=3000, plan, c:cost(r), err:JSON.stringify(r.error||null).slice(0,200)}}];
'''
c_planretry=r'''
const b=$('Build Plan').first().json; return [{json:{req:b.req}}];
'''
c_write=HELP+T(r'''
const donor=$('Build Plan').first().json.donor; const inp=$input.first().json;
let plan, c;
if(inp.plan!==undefined){ plan=inp.plan; c=inp.c; }
else { const tx=txt(inp); const m=tx.match(/<plan>([\s\S]*?)<\/plan>/); plan=(m?m[1]:tx).trim(); let c0=0; try{ c0=$('Check Plan').first().json.c; }catch(e){} c=cost(inp)+c0; }
if(plan.length<3000) throw new Error('PLAN_EMPTY_AFTER_RETRY len='+plan.length);
const SYS=%%WS%%;
return [{json:{plan, c_plan:c, req:%%REQ%%}}];
''',WS=J(WS),REQ=mk('medium',30000,'SYS',"'ПЛАН:\\n'+plan+'\\n\\nДОНОР:\\n'+donor+'\\n\\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.'"))
c_check=HELP+r'''
const r=$input.first().json; const draft=txt(r);
const ok=draft.length>=12000 && /=== ЧАСТЬ 4 ===/.test(draft);
return [{json:{ok, draft, draft_len:draft.length}}];
'''
c_rewrite=HELP+T(r'''
const donor=$('Build Plan').first().json.donor; const bw=$('Build Write').first().json;
const SYS=%%WS%%;
return [{json:{req:%%REQ%%}}];
''',WS=J(WS),REQ=mk('medium',30000,'SYS',"'ПЛАН:\\n'+bw.plan+'\\n\\nДОНОР:\\n'+donor+'\\n\\nНапиши ВСЕ ЧЕТЫРЕ части подряд, до конца, с маркерами === ЧАСТЬ 1 === … === ЧАСТЬ 4 ===. Предыдущая попытка оборвалась на первой части. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.'"))
c_edit=HELP+T(r'''
const donor=$('Build Plan').first().json.donor; const bw=$('Build Write').first().json; const inp=$input.first().json;
let draft=(inp.draft!==undefined)?inp.draft:txt(inp);
let cw=cost($('Luna Write').first().json); if(inp.draft===undefined){ cw+=cost(inp); }
if(draft.length<9000) throw new Error('DRAFT_SHORT_AFTER_RETRY len='+draft.length);
const SYS=%%ES%%;
return [{json:{plan:bw.plan, draft, c_plan:bw.c_plan, c_write:cw, req:%%REQ%%}}];
''',ES=J(ES),REQ=mk('medium',30000,'SYS',"'ПЛАН:\\n'+bw.plan+'\\n\\nДОНОР:\\n'+donor+'\\n\\nЧЕРНОВИК:\\n'+draft"))
c_head=HELP+POST+T(r'''
const donor=$('Build Plan').first().json.donor; const be=$('Build Edit').first().json; const r=$input.first().json;
let story=post(txt(r)); let edit_fallback=false;
if(story.length<12000){ story=post(be.draft); edit_fallback=true; }
if(story.length<9000) throw new Error('STORY_SHORT len='+story.length);
const HP=%%HP%%; const RULES=%%RULES%%;
const hp=HP.split('{{ПРАВИЛА}}').join(RULES).split('{{ОСНОВА}}').join(be.plan+'\n\n'+story).split('{{ИСХОДНИК}}').join(donor).split('{{ЯЗЫК}}').join('русский')+'\n\nЗаголовок должен точно соответствовать тексту истории: не упоминай того, чего в частях 1–2 нет. Только по-русски, имена русские, без латиницы.';
return [{json:{edit_fallback, story, plan:be.plan, c_plan:be.c_plan, c_write:be.c_write, c_edit:cost(r), req:%%REQ%%}}];
''',HP=J(HP),RULES=J(RULES),REQ=mk('low',8000,None,'hp'))
c_proof=HELP+T(r'''
const bh=$('Build Headline').first().json; const r=$input.first().json; const h=txt(r);
let head=''; try { head=JSON.parse(h.match(/\{[\s\S]*\}/)[0]).best||''; } catch(e) { head=''; }
const PR=%%PR%%;
return [{json:{edit_fallback:bh.edit_fallback, story:bh.story, plan:bh.plan, head, c_plan:bh.c_plan, c_write:bh.c_write, c_edit:bh.c_edit, c_head:cost(r), req:%%REQ%%}}];
''',PR=J(PR),REQ=mk('medium',20000,'PR',"'ЗАГОЛОВОК: '+head+'\\n\\nТЕКСТ:\\n'+bh.story"))
c_prep=HELP+POST+r'''
const bp=$('Build Proof').first().json; const r=$input.first().json; const tx=txt(r);
let story=bp.story, head=bp.head, applied=0, skipped=0;
try { const j=JSON.parse(tx.match(/\{[\s\S]*\}/)[0]);
  for(const p of (j.patches||[])){ const o=p.old||'', n=p.new||''; if(o&&n&&o!==n&&!BAD.test(n)&&story.split(o).length===2){ story=story.replace(o,()=>n); applied++; } else skipped++; }
  if(j.headline && !BAD.test(j.headline)) head=j.headline;
} catch(e) {}
story=post(story); head=post(head);
const sents=[]; for(const s of story.split(/(?<=[.!?…»])\s+|\n+/)){ if(BAD.test(s)&&!s.trim().startsWith('===')) sents.push(s); }
if(BAD.test(head)) sents.push(head);
const rates=partsOf(story).map(fpRate); const third=rates.length>0 && rates.reduce((a,b)=>a+b,0)/rates.length<2;
const m=bp.plan.match(/РАССКАЗЧИК[^\n]*\n+[^\n]*?\*\*([А-ЯЁ][а-яё]+)/); const narrator=m?m[1]:'главная героиня';
const c_prev=bp.c_plan+bp.c_write+bp.c_edit+bp.c_head+cost(r);
return [{json:{story, head, plan:bp.plan, applied, skipped, c_prev, edit_fallback:bp.edit_fallback||false, sents, third, narrator, need:(sents.length>0||third)}}];
'''
c_buildfix=HELP+r'''
const s=$input.first().json; const items=[];
const LANG='Перепиши каждое предложение полностью по-русски: латинские буквы и названия брендов запиши кириллицей (Мерседес), украинские слова и буквы і, ї, є, ґ замени русскими, смысл и порядок слов сохрани. Верни JSON-массив строк той же длины и в том же порядке, без пояснений.\n';
if(s.sents.length){ items.push({json:{kind:'lang', req:{model:'gpt-6-luna',max_output_tokens:6000,reasoning:{effort:'low'},input:[{role:'user',content:LANG+JSON.stringify(s.sents)}],store:false}}}); }
if(s.third){
  const parts=s.story.split(/(=== ЧАСТЬ \d ===)/);
  for(let i=2;i<parts.length;i+=2){
    const PERS='Перепиши этот фрагмент истории от первого лица (рассказчица говорит «я»), если он написан от третьего. Рассказчица: '+s.narrator+'. Меняй только лицо и согласование (я, мне, меня, мой, глаголы и прошедшее время женского рода); сюжет, события, реплики других людей, порядок, абзацы и длину сохрани без сокращений. Если рассказчица в тексте названа по имени, в повествовании замени имя на «я» (в репликах других людей имя остаётся). Верни только текст фрагмента, без пояснений.\n\nФРАГМЕНТ:\n';
    items.push({json:{kind:'person', idx:i, req:{model:'gpt-6-luna',max_output_tokens:12000,reasoning:{effort:'low'},input:[{role:'user',content:PERS+parts[i].trim()}],store:false}}});
  }
}
return items;
'''
c_applyfix=HELP+POST+r'''
const s=$('Prep').first().json; const ins=$('Build Fix').all(); const outs=$input.all();
let story=s.story, head=s.head, cfix=0;
let parts=story.split(/(=== ЧАСТЬ \d ===)/);
for(let k=0;k<ins.length;k++){ const kind=ins[k].json.kind; const o=outs[k]?outs[k].json:{}; cfix+=cost(o); const t=txt(o);
  if(kind==='person'){ const idx=ins[k].json.idx; if(t.length>0.7*parts[idx].length) parts[idx]='\n\n'+t.trim()+'\n\n'; } }
story=parts.join('');
for(let k=0;k<ins.length;k++){ if(ins[k].json.kind!=='lang') continue; const t=txt(outs[k]?outs[k].json:{});
  try { const arr=JSON.parse(t.match(/\[[\s\S]*\]/)[0]); if(arr.length===s.sents.length){ for(let i=0;i<arr.length;i++){ const a=s.sents[i], b=arr[i]; if(a===s.head) head=b; else story=story.split(a).join(b); } } } catch(e) {} }
story=post(story); head=post(head);
return [{json:Object.assign({}, s, {story, head, c_prev:s.c_prev+cfix, fixed:true})}];
'''
c_final=HELP+POST+r'''
const s=$input.first().json; const story=s.story, head=s.head; const parts=partsOf(story);
const fp=parts.map(p=>+fpRate(p).toFixed(1));
const lang_bad=(story.match(/[A-Za-z]|[іїєґІЇЄҐ]/g)||[]).length+(BAD.test(head)?1:0);
const issues=[]; if(s.edit_fallback) issues.push('edit_fallback'); if(parts.length!==4) issues.push('parts='+parts.length); if(lang_bad) issues.push('lang_bad='+lang_bad); if(fp.length&&fp.reduce((a,b)=>a+b,0)/fp.length<2) issues.push('third_person'); if(!head) issues.push('no_headline'); if(parts.some(p=>p.length<2800)) issues.push('short_part');
return [{json:{headline:head, part1:parts[0]||'', part2:parts[1]||'', part3:parts[2]||'', part4:parts[3]||'', lengths:parts.map(p=>p.length), issues, auto_fixed:!!s.fixed, patches_applied:s.applied, patches_skipped:s.skipped, first_person_per_1000:fp, cost_usd:+(s.c_prev).toFixed(4), seconds:Math.round((Date.now()-$('Build Plan').first().json.t0)/1000), plan:s.plan}}];
'''
def http(name,x,y=0):
    return {"name":name,"type":"n8n-nodes-base.httpRequest","typeVersion":4.2,"position":[x,y],"retryOnFail":True,"maxTries":3,"waitBetweenTries":5000,"onError":"continueRegularOutput",
      "credentials":{"openAiApi":{"id":"LxJl5BNYD3w1oDoL","name":"Sergey_api"}},
      "parameters":{"method":"POST","url":"https://api.openai.com/v1/responses","authentication":"predefinedCredentialType","nodeCredentialType":"openAiApi","sendBody":True,"specifyBody":"json","jsonBody":"={{ JSON.stringify($json.req) }}","options":{"timeout":600000}}}
def code(name,x,js,y=0): return {"name":name,"type":"n8n-nodes-base.code","typeVersion":2,"position":[x,y],"parameters":{"jsCode":js}}
def ifn(name,x,y=0): return {'name':name,'type':'n8n-nodes-base.if','typeVersion':2,'position':[x,y],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'strict'},'conditions':[{'id':'c1','leftValue':'={{ $json.%s }}'%('ok' if name!='Need fix?' else 'need'),'rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'options':{}}}
old=json.load(open('/tmp/lunac_wf.json')); wid=old['id']; path=old['path']
nodes=[{"name":"Webhook","type":"n8n-nodes-base.webhook","typeVersion":1,"position":[0,0],"webhookId":path,"parameters":{"httpMethod":"POST","path":path,"responseMode":"lastNode","responseData":"firstEntryJson","options":{}}},
 code('Build Plan',220,c_plan),http('Luna Plan',440),code('Check Plan',660,c_checkplan),ifn('Plan OK?',880),
 code('Build Plan Retry',1100,c_planretry,200),http('Luna Plan Retry',1320,200),
 code('Build Write',1540,c_write),http('Luna Write',1760),code('Check Draft',1980,c_check),ifn('Draft OK?',2200),
 code('Build Rewrite',2420,c_rewrite,200),http('Luna Rewrite',2640,200),
 code('Build Edit',2860,c_edit),http('Luna Edit',3080),code('Build Headline',3300,c_head),http('Luna Headline',3520),
 code('Build Proof',3740,c_proof),http('Luna Proof',3960),code('Prep',4180,c_prep),ifn('Need fix?',4400),
 code('Build Fix',4620,c_buildfix,200),http('Luna Fix',4840,200),code('Apply Fix',5060,c_applyfix,200),code('Final',5280,c_final)]
def link(a,b,out=0,conn=None): conn.setdefault(a,{"main":[[],[]]})['main'][out].append({"node":b,"type":"main","index":0})
conn={}
for a,b in [('Webhook','Build Plan'),('Build Plan','Luna Plan'),('Luna Plan','Check Plan'),('Check Plan','Plan OK?')]: link(a,b,0,conn)
link('Plan OK?','Build Write',0,conn); link('Plan OK?','Build Plan Retry',1,conn)
for a,b in [('Build Plan Retry','Luna Plan Retry'),('Luna Plan Retry','Build Write'),('Build Write','Luna Write'),('Luna Write','Check Draft'),('Check Draft','Draft OK?')]: link(a,b,0,conn)
link('Draft OK?','Build Edit',0,conn); link('Draft OK?','Build Rewrite',1,conn)
for a,b in [('Build Rewrite','Luna Rewrite'),('Luna Rewrite','Build Edit'),('Build Edit','Luna Edit'),('Luna Edit','Build Headline'),('Build Headline','Luna Headline'),('Luna Headline','Build Proof'),('Build Proof','Luna Proof'),('Luna Proof','Prep'),('Prep','Need fix?')]: link(a,b,0,conn)
link('Need fix?','Build Fix',0,conn); link('Need fix?','Final',1,conn)
for a,b in [('Build Fix','Luna Fix'),('Luna Fix','Apply Fix'),('Apply Fix','Final')]: link(a,b,0,conn)
for k,v in conn.items():
    if not v['main'][1]: v['main']=v['main'][:1]
wf={"name":"LEGO · Luna pipeline C (test: plan medium+selfaudit, write, edit, headline, proof, autofix)","nodes":nodes,"connections":conn,"settings":{"executionOrder":"v1","executionTimeout":1200}}
json.dump(wf,open('/tmp/wf_c3.json','w'),ensure_ascii=False)
if '--dry' in sys.argv: print('dry ok',len(nodes)); sys.exit(0)
for n in nodes:
    if n['type'].endswith('.code'):
        f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8'); f.write('(async function(){'+n['parameters']['jsCode']+'\n})'); f.close()
        r=subprocess.run(['node','--check',f.name],capture_output=True,text=True); os.unlink(f.name)
        print(n['name'],'OK' if r.returncode==0 else 'ERR '+r.stderr[:300])
        if r.returncode!=0: sys.exit(1)
bk=req('GET',f'/api/v1/workflows/{wid}'); bk=bk.get('body',bk)
json.dump(bk,open(f'/home/user/ops/backups/lunac_{wid}_{int(time.time())}.json','w'),ensure_ascii=False)
res=req('PUT',f'/api/v1/workflows/{wid}',wf); res=res.get('body',res)
print('updated',wid,res.get('active'),len(res.get('nodes',[])))
