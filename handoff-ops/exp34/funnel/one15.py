import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
U=open(D+'prompt_v8_user.txt',encoding='utf-8').read()
SS={d:open(D+f'prompt_v10_system_ex{e}.txt',encoding='utf-8').read() for d,e in ((5346,5294),(5382,5294),(5294,5382))}
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in SS}
def run(L,eff,did):
    t=time.time()
    r=L.call({'model':'gpt-6-luna','max_output_tokens':30000,'reasoning':{'effort':eff},'input':[{'role':'system','content':SS[did]},{'role':'user','content':U.replace('{DONOR}',src[did])}],'store':False})
    tx=text(r) or ''; u=r.get('usage',{})
    st=re.sub(r'<card>.*?</card>','',tx,flags=re.S).strip()
    open(D+f'story15bluna{eff}_{did}.txt','w',encoding='utf-8').write(st)
    parts=re.split(r'=== ЧАСТЬ \d ===',st); i,o=u.get('input_tokens',0),u.get('output_tokens',0)
    print('luna',eff,did,round(time.time()-t),'s in',i,'out',o,'$%.4f'%((i*0.1+o*0.5)/1e6),[len(p) for p in parts],r.get('error') or '',flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,e,d)) for e in ('medium',) for d in (5382,5294)]
    [x.start() for x in th]; [x.join() for x in th]
