import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
PS=open(D+'prompt_v21_plan_system.txt',encoding='utf-8').read(); WS=open(D+'prompt_v21_write_system.txt',encoding='utf-8').read()
HP=br_write.br_call('GET','rows/table/980/203/?user_field_names=true')['body']['prompt']
RULES=br_write.br_call('GET','rows/table/980/201/?user_field_names=true')['body']['prompt']
IDS=(5356,5333,5242,5379,5518,5297,5346)
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in IDS}
def cost(u): return ((u.get('input_tokens',0)*0.1)+(u.get('output_tokens',0)*0.5))/1e6
def run(L,did):
    t=time.time(); tot=0
    r=L.call({'model':'gpt-6-luna','max_output_tokens':30000,'reasoning':{'effort':'high'},'input':[{'role':'system','content':PS},{'role':'user','content':'ДОНОР:\n'+src[did]}],'store':False})
    tx=text(r) or ''; c1=cost(r.get('usage',{})); tot+=c1
    m=re.search(r'<plan>(.*?)</plan>',tx,re.S); plan=(m.group(1) if m else tx).strip()
    open(D+f'plan26_{did}.txt','w',encoding='utf-8').write(plan)
    r=L.call({'model':'gpt-6-luna','max_output_tokens':30000,'reasoning':{'effort':'medium'},'input':[{'role':'system','content':WS},{'role':'user','content':'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src[did]+'\n\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.'}],'store':False})
    st=(text(r) or '').strip(); c2=cost(r.get('usage',{})); tot+=c2
    parts=re.split(r'=== ЧАСТЬ \d ===',st)
    hp=HP.replace('{{ПРАВИЛА}}',RULES).replace('{{ОСНОВА}}',plan+'\n\n'+st).replace('{{ИСХОДНИК}}',src[did]).replace('{{ЯЗЫК}}','русский')+'\n\nЗаголовок должен точно соответствовать тексту истории: не упоминай того, чего в частях 1–2 нет. Заголовок только кириллицей, без латиницы.'
    r=L.call({'model':'gpt-6-luna','max_output_tokens':8000,'reasoning':{'effort':'low'},'input':[{'role':'user','content':hp}],'store':False})
    h=text(r) or ''; c3=cost(r.get('usage',{})); tot+=c3
    try: head=json.loads(re.search(r'\{.*\}',h,re.S).group(0))['best']
    except Exception: head='ОШИБКА: '+h[:200]
    open(D+f'story26_{did}.txt','w',encoding='utf-8').write(head+'\n\n'+st)
    print(did,round(time.time()-t),'s plan $%.4f write $%.4f head $%.4f total $%.4f'%(c1,c2,c3,tot),[len(p) for p in parts],'|',head,flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,d)) for d in IDS]
    [x.start() for x in th]; [x.join() for x in th]
