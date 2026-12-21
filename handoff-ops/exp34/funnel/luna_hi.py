import sys,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
WS=open(D+'prompt_v21_write_system.txt',encoding='utf-8').read()
def cost(u): return ((u.get('input_tokens',0)*0.1)+(u.get('output_tokens',0)*0.5))/1e6
def run(L,did):
    src=br_write.br_call('GET',f'rows/table/975/{did}/?user_field_names=true')['body']['text-orig']
    plan=open(D+f'plan26_{did}.txt',encoding='utf-8').read()
    t=time.time()
    r=L.call({'model':'gpt-6-luna','max_output_tokens':40000,'reasoning':{'effort':'high'},'input':[{'role':'system','content':WS},{'role':'user','content':'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src+'\n\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.'}],'store':False})
    st=(text(r) or '').strip(); u=r.get('usage',{})
    head=open(D+f'story26_{did}.txt',encoding='utf-8').read().split('\n')[0]
    open(D+f'lunahi26_{did}.txt','w',encoding='utf-8').write(head+'\n\n'+st)
    print(did,round(time.time()-t),'s $%.4f'%cost(u),u.get('output_tokens'),[len(p) for p in re.split(r'=== ЧАСТЬ \d ===',st)],flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,d)) for d in (5356,5379)]
    [x.start() for x in th]; [x.join() for x in th]
