import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
S=open(D+'prompt_v8_system.txt',encoding='utf-8').read(); U=open(D+'prompt_v8_user.txt',encoding='utf-8').read()
res=[]
def run(L,model,did,eff):
    src=br_write.br_call('GET',f'rows/table/975/{did}/?user_field_names=true')['body']['text-orig']
    t=time.time()
    r=L.call({'model':model,'max_output_tokens':30000,'reasoning':{'effort':eff},'input':[{'role':'system','content':S},{'role':'user','content':U.replace('{DONOR}',src)}],'store':False})
    tx=text(r) or ''
    u=r.get('usage',{})
    card=re.search(r'<card>(.*?)</card>',tx,re.S); st=re.sub(r'<card>.*?</card>','',tx,flags=re.S).strip()
    tag='sol'+eff
    open(D+f'story12{tag}_{did}.txt','w',encoding='utf-8').write(st)
    parts=re.split(r'=== ЧАСТЬ \d ===',st)
    print(model,eff,did,round(time.time()-t),'s','in',u.get('input_tokens'),'out',u.get('output_tokens'),[len(p) for p in parts],r.get('error') or '',flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,'gpt-6.2-sol',d,e)) for e in ('medium','high') for d in (5346,5382,5294)]
    [x.start() for x in th]; [x.join() for x in th]
