import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
S=open(D+'prompt_v6_system.txt',encoding='utf-8').read(); U=open(D+'prompt_v6_user.txt',encoding='utf-8').read()
res=[]
def run(L,model,did):
    src=br_write.br_call('GET',f'rows/table/975/{did}/?user_field_names=true')['body']['text-orig']
    t=time.time()
    r=L.call({'model':model,'max_output_tokens':30000,'reasoning':{'effort':'low'},'input':[{'role':'system','content':S},{'role':'user','content':U.replace('{DONOR}',src)}],'store':False})
    tx=text(r) or ''
    u=r.get('usage',{})
    card=re.search(r'<card>(.*?)</card>',tx,re.S); st=re.sub(r'<card>.*?</card>','',tx,flags=re.S).strip()
    tag=model.split('-')[-1]
    open(D+f'story7{tag}_{did}.txt','w',encoding='utf-8').write(st)
    parts=re.split(r'=== ЧАСТЬ \d ===',st)
    print(model,did,round(time.time()-t),'s','in',u.get('input_tokens'),'out',u.get('output_tokens'),[len(p) for p in parts],r.get('error') or '',flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,m,d)) for m in ('gpt-6.2-sol','gpt-6-luna') for d in (5346,5382,5294)]
    [x.start() for x in th]; [x.join() for x in th]
