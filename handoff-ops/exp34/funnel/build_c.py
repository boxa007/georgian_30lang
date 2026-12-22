import sys,json,secrets,re
sys.path.insert(0,'/home/user/ops')
import br_write
from n8n import req,B
D='/home/user/ops/exp34/funnel/'
RD=lambda f:open(D+f,encoding='utf-8').read()
PS=RD('prompt_v28_plan_system.txt'); WS=RD('prompt_v24_write_system.txt'); ES=RD('prompt_v24_edit_system.txt'); PR=RD('prompt_v27_proof_system.txt')
HP=br_write.br_call('GET','rows/table/980/203/?user_field_names=true')['body']['prompt']
RULES=br_write.br_call('GET','rows/table/980/201/?user_field_names=true')['body']['prompt']
J=lambda s:json.dumps(s,ensure_ascii=False)
HELP='''
function txt(r){ if(r && r.output_text) return r.output_text; let s=''; for(const o of ((r&&r.output)||[])){ if(o.type==='message'){ for(const c of (o.content||[])){ if(c.text) s+=c.text; } } } return s.trim(); }
function cost(r){ const u=(r&&r.usage)||{}; return ((u.input_tokens||0)*0.1+(u.output_tokens||0)*0.5)/1e6; }
const CYR='А-Яа-яЁё';
'''
def mk(effort,mx,sysvar,userexpr):
    msgs="[{role:'system',content:%s},{role:'user',content:%s}]"%(sysvar,userexpr) if sysvar else "[{role:'user',content:%s}]"%userexpr
    return "{model:'gpt-6-luna',max_output_tokens:%d,reasoning:{effort:'%s'},input:%s,store:false}"%(mx,effort,msgs)
# 1 Build Plan
c_plan=HELP+f'''
const inp=$input.first().json; const donor=(inp.body&&inp.body.donor)||inp.donor;
if(!donor||donor.length<500) throw new Error('donor missing or too short');
const SYS={J(PS)};
return [{{json:{{donor, t0:Date.now(), req:{mk('medium',40000,'SYS',"'ДОНОР:\\n'+donor")}}}}}];
'''
# 2 Build Write
c_write=HELP+f'''
const donor=$('Build Plan').first().json.donor; const r=$input.first().json; const tx=txt(r);
const m=tx.match(/<plan>([\\s\\S]*?)<\\/plan>/); const plan=(m?m[1]:tx).trim();
if(plan.length<3000) throw new Error('PLAN_EMPTY_OR_SHORT len='+plan.length+' err='+JSON.stringify(r.error||null).slice(0,300));
const SYS={J(WS)};
return [{{json:{{plan, c_plan:cost(r), req:{mk('medium',30000,'SYS',"'ПЛАН:\\n'+plan+'\\n\\nДОНОР:\\n'+donor+'\\n\\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.'")}}}}}];
'''
# 3 Build Edit
c_edit=HELP+f'''
const donor=$('Build Plan').first().json.donor; const bw=$('Build Write').first().json; const r=$input.first().json; const draft=txt(r);
if(draft.length<8000) throw new Error('DRAFT_SHORT len='+draft.length);
const SYS={J(ES)};
return [{{json:{{plan:bw.plan, c_plan:bw.c_plan, c_write:cost(r), req:{mk('medium',30000,'SYS',"'ПЛАН:\\n'+bw.plan+'\\n\\nДОНОР:\\n'+donor+'\\n\\nЧЕРНОВИК:\\n'+draft")}}}}}];
'''
POST='''
const NAMES=[['Миколу','Николая'],['Миколы','Николая'],['Миколе','Николаю'],['Миколой','Николаем'],['Микола','Николай'],['Олену','Елену'],['Олены','Елены'],['Олене','Елене'],['Оленой','Еленой'],['Олена','Елена']];
function norm(t){ t=t.replace(/[ \\t]*=== ЧАСТЬ (\\d) ===[ \\t]*/g,'\\n\\n=== ЧАСТЬ $1 ===\\n\\n'); return t.replace(/\\n{3,}/g,'\\n\\n').trim(); }
function post(t){ t=t.replace(/^\\s*===(?!\\s*ЧАСТЬ)[^=\\n]*===\\s*$/gm,''); for(const [a,b] of NAMES){ t=t.replace(new RegExp('(?<![А-Яа-яЁё])'+a+'(?![А-Яа-яЁё])','g'),b); } return norm(t); }
'''
c_head=HELP+POST+f'''
const donor=$('Build Plan').first().json.donor; const be=$('Build Edit').first().json; const r=$input.first().json;
let story=post(txt(r)); if(story.length<12000) throw new Error('STORY_SHORT len='+story.length);
const HP={J(HP)}; const RULES={J(RULES)};
const hp=HP.split('{{ПРАВИЛА}}').join(RULES).split('{{ОСНОВА}}').join(be.plan+'\\n\\n'+story).split('{{ИСХОДНИК}}').join(donor).split('{{ЯЗЫК}}').join('русский')+'\\n\\nЗаголовок должен точно соответствовать тексту истории: не упоминай того, чего в частях 1–2 нет. Только по-русски, имена русские, без латиницы.';
return [{{json:{{story, plan:be.plan, c_plan:be.c_plan, c_write:be.c_write, c_edit:cost(r), req:{mk('low',8000,None,'hp')}}}}}];
'''
c_proof=HELP+POST+f'''
const bh=$('Build Headline').first().json; const r=$input.first().json; const h=txt(r);
let head='';
try {{ head=JSON.parse(h.match(/\\{{[\\s\\S]*\\}}/)[0]).best||''; }} catch(e) {{ head=''; }}
const PR={J(PR)};
return [{{json:{{story:bh.story, plan:bh.plan, head, c_plan:bh.c_plan, c_write:bh.c_write, c_edit:bh.c_edit, c_head:cost(r), req:{mk('medium',20000,'PR',"'ЗАГОЛОВОК: '+head+'\\n\\nТЕКСТ:\\n'+bh.story")}}}}}];
'''
c_final=HELP+POST+'''
const bp=$('Build Proof').first().json; const r=$input.first().json; const tx=txt(r);
let story=bp.story, head=bp.head, applied=0, skipped=0;
const BAD=/[A-Za-z]|[іїєґІЇЄҐ]/;
try { const j=JSON.parse(tx.match(/\\{[\\s\\S]*\\}/)[0]);
  for(const p of (j.patches||[])){ const o=p.old||'', n=p.new||''; if(o&&n&&o!==n&&!BAD.test(n)&&story.split(o).length===2){ story=story.replace(o,()=>n); applied++; } else skipped++; }
  if(j.headline && !BAD.test(j.headline)) head=j.headline;
} catch(e) {}
story=post(story); head=post(head);
const parts=story.split(/=== ЧАСТЬ \\d ===/).map(s=>s.trim()).filter(s=>s.length>0);
const FP=new RegExp('(?<![А-Яа-яЁё])(я|мне|меня|мной|мною|мы|нас|нам|нами|мой|моя|моё|мои|моего|моей|моих|моим)(?![А-Яа-яЁё])','gi');
const narr=p=>p.split('\\n').filter(l=>l.trim()&&!l.trim().startsWith('—')).join('\\n');
const fp=parts.map(p=>{const n=narr(p); return +(((n.match(FP)||[]).length*1000)/Math.max(1,n.length)).toFixed(1);});
const lang_bad=(story.match(/[A-Za-z]|[іїєґІЇЄҐ]/g)||[]).length+(BAD.test(head)?1:0);
const issues=[]; if(parts.length!==4) issues.push('parts='+parts.length); if(lang_bad) issues.push('lang_bad='+lang_bad); if(fp.reduce((a,b)=>a+b,0)/Math.max(1,fp.length)<2) issues.push('third_person'); if(!head) issues.push('no_headline'); if(parts.some(p=>p.length<2800)) issues.push('short_part');
const cost_usd=+(bp.c_plan+bp.c_write+bp.c_edit+bp.c_head+cost(r)).toFixed(4);
return [{json:{headline:head, part1:parts[0]||'', part2:parts[1]||'', part3:parts[2]||'', part4:parts[3]||'', lengths:parts.map(p=>p.length), issues, patches_applied:applied, patches_skipped:skipped, first_person_per_1000:fp, cost_usd, seconds:Math.round((Date.now()-$('Build Plan').first().json.t0)/1000), plan:bp.plan}}];
'''
def http(name,x):
    return {"name":name,"type":"n8n-nodes-base.httpRequest","typeVersion":4.2,"position":[x,0],"retryOnFail":True,"maxTries":3,"waitBetweenTries":5000,"onError":"continueRegularOutput",
      "credentials":{"openAiApi":{"id":"LxJl5BNYD3w1oDoL","name":"Sergey_api"}},
      "parameters":{"method":"POST","url":"https://api.openai.com/v1/responses","authentication":"predefinedCredentialType","nodeCredentialType":"openAiApi","sendBody":True,"specifyBody":"json","jsonBody":"={{ JSON.stringify($json.req) }}","options":{"timeout":600000}}}
def code(name,x,js): return {"name":name,"type":"n8n-nodes-base.code","typeVersion":2,"position":[x,0],"parameters":{"jsCode":js}}
path='luna-c-'+secrets.token_hex(6)
nodes=[{"name":"Webhook","type":"n8n-nodes-base.webhook","typeVersion":1,"position":[0,0],"webhookId":path,"parameters":{"httpMethod":"POST","path":path,"responseMode":"lastNode","responseData":"firstEntryJson","options":{}}},
 code('Build Plan',220,c_plan),http('Luna Plan',440),code('Build Write',660,c_write),http('Luna Write',880),
 code('Build Edit',1100,c_edit),http('Luna Edit',1320),code('Build Headline',1540,c_head),http('Luna Headline',1760),
 code('Build Proof',1980,c_proof),http('Luna Proof',2200),code('Final',2420,c_final)]
order=[n['name'] for n in nodes]
conn={order[i]:{"main":[[{"node":order[i+1],"type":"main","index":0}]]} for i in range(len(order)-1)}
wf={"name":"LEGO · Luna pipeline C (test: plan medium+selfaudit, write, edit, headline, proof)","nodes":nodes,"connections":conn,"settings":{"executionOrder":"v1","executionTimeout":900}}
# syntax check JS via node
import subprocess,tempfile,os
for n in nodes:
    if n['type'].endswith('.code'):
        f=tempfile.NamedTemporaryFile('w',suffix='.js',delete=False,encoding='utf-8'); f.write('(async function(){'+n['parameters']['jsCode']+'\n})'); f.close()
        r=subprocess.run(['node','--check',f.name],capture_output=True,text=True); os.unlink(f.name)
        print(n['name'],'syntax',('OK' if r.returncode==0 else 'ERR '+r.stderr[:400]))
        if r.returncode!=0: sys.exit(1)
res=req('POST','/api/v1/workflows',wf); res=res.get('body',res) if isinstance(res,dict) else res
wid=res['id']; print('created',wid)
a=req('POST',f'/api/v1/workflows/{wid}/activate',{}); print('activate',str(a)[:120])
json.dump({'id':wid,'path':path},open('/tmp/lunac_wf.json','w'))
