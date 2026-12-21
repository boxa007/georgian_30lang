import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
S=open(D+'prompt_v15_system.txt',encoding='utf-8').read(); U=open(D+'prompt_v15_user.txt',encoding='utf-8').read()
IDS=(5242,5297,5356,5372,5379,5518)
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in IDS}
def run(L,did):
    t=time.time()
    r=L.call({'model':'gpt-6-luna','max_output_tokens':30000,'reasoning':{'effort':'medium'},'input':[{'role':'system','content':S},{'role':'user','content':U.replace('{DONOR}',src[did])}],'store':False})
    tx=text(r) or ''; u=r.get('usage',{})
    st=re.sub(r'<card>.*?</card>','',tx,flags=re.S).strip()
    open(D+f'story20luna_{did}.txt','w',encoding='utf-8').write(st)
    cm=re.search(r'<card>(.*?)</card>',tx,re.S); open(D+f'card20luna_{did}.txt','w',encoding='utf-8').write(cm.group(1).strip() if cm else '')
    parts=re.split(r'=== ЧАСТЬ \d ===',st); i,o=u.get('input_tokens',0),u.get('output_tokens',0)
    print('luna',did,round(time.time()-t),'s in',i,'out',o,'$%.4f'%((i*0.1+o*0.5)/1e6),[len(p) for p in parts],r.get('error') or '',flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,d)) for d in IDS]
    [x.start() for x in th]; [x.join() for x in th]
