import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
PS=open(D+'prompt_v24_plan_system.txt',encoding='utf-8').read(); WS=open(D+'prompt_v22_write_system.txt',encoding='utf-8').read(); ES=open(D+'prompt_v23_edit_system.txt',encoding='utf-8').read()
HP=br_write.br_call('GET','rows/table/980/203/?user_field_names=true')['body']['prompt']
RULES=br_write.br_call('GET','rows/table/980/201/?user_field_names=true')['body']['prompt']
IDS=(5356,5333,5379,5518,5242,5297)
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in IDS}
def cost(u): return ((u.get('input_tokens',0)*0.1)+(u.get('output_tokens',0)*0.5))/1e6
def call(L,sysmsg,user,eff,mx=30000):
    m=[{'role':'system','content':sysmsg}] if sysmsg else []
    r=L.call({'model':'gpt-6-luna','max_output_tokens':mx,'reasoning':{'effort':eff},'input':m+[{'role':'user','content':user}],'store':False})
    return (text(r) or '').strip(),cost(r.get('usage',{}))
def run(L,did):
    t=time.time(); tot=0
    tx,c=call(L,PS,'ДОНОР:\n'+src[did],'high'); tot+=c
    m=re.search(r'<plan>(.*?)</plan>',tx,re.S); plan=(m.group(1) if m else tx).strip()
    open(D+f'plan27_{did}.txt','w',encoding='utf-8').write(plan)
    dr,c=call(L,WS,'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src[did]+'\n\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.','medium'); tot+=c
    st,c=call(L,ES,'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src[did]+'\n\nЧЕРНОВИК:\n'+dr,'medium'); tot+=c
    hp=HP.replace('{{ПРАВИЛА}}',RULES).replace('{{ОСНОВА}}',plan+'\n\n'+st).replace('{{ИСХОДНИК}}',src[did]).replace('{{ЯЗЫК}}','русский')+'\n\nЗаголовок должен точно соответствовать тексту истории: не упоминай того, чего в частях 1–2 нет. Заголовок только кириллицей, без латиницы.'
    h,c=call(L,None,hp,'low',8000); tot+=c
    try: head=json.loads(re.search(r'\{.*\}',h,re.S).group(0))['best']
    except Exception: head='ОШИБКА: '+h[:200]
    open(D+f'final27_{did}.txt','w',encoding='utf-8').write(head+'\n\n'+st)
    print(did,round(time.time()-t),'s $%.4f'%tot,[len(p) for p in re.split(r'=== ЧАСТЬ \d ===',st)],'|',head,flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,d)) for d in IDS]
    [x.start() for x in th]; [x.join() for x in th]
