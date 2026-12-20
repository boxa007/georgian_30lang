import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/exp34/funnel')
import br_write
from llm import LLM,text
from gem import GEM
D='/home/user/ops/exp34/funnel/'
S=open(D+'prompt_v7_system.txt',encoding='utf-8').read(); U=open(D+'prompt_v7_user.txt',encoding='utf-8').read()
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in (5346,5382,5294)}
def save(tag,did,tx,t,info):
    st=re.sub(r'<card>.*?</card>','',tx,flags=re.S).strip()
    open(D+f'story9{tag}_{did}.txt','w',encoding='utf-8').write(st)
    parts=re.split(r'=== ЧАСТЬ \d ===',st)
    print(tag,did,round(time.time()-t),'s',info,[len(p) for p in parts],flush=True)
def sol(L,did):
    t=time.time(); r=L.call({'model':'gpt-6.2-sol','max_output_tokens':30000,'reasoning':{'effort':'medium'},'input':[{'role':'system','content':S},{'role':'user','content':U.replace('{DONOR}',src[did])}],'store':False})
    u=r.get('usage',{}); save('solmed',did,text(r) or '',t,f"in {u.get('input_tokens')} out {u.get('output_tokens')} {r.get('error') or ''}")
def gem(G,model,did):
    t=time.time()
    r=G.call(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',{'systemInstruction':{'parts':[{'text':S}]},'contents':[{'role':'user','parts':[{'text':U.replace('{DONOR}',src[did])}]}],'generationConfig':{'maxOutputTokens':30000}})
    try:
        tx=''.join(p.get('text','') for p in r['candidates'][0]['content']['parts']); u=r.get('usageMetadata',{})
        info=f"in {u.get('promptTokenCount')} out {u.get('candidatesTokenCount')} think {u.get('thoughtsTokenCount')}"
    except Exception as e: tx='';info='ERR '+json.dumps(r,ensure_ascii=False)[:300]
    save(model.replace('gemini-',''),did,tx,t,info)
with LLM() as L, GEM() as G:
    th=[threading.Thread(target=sol,args=(L,d)) for d in src]
    for m in ('gemini-3.8-flash','gemini-3.5-flash','gemini-3.1-flash-lite'):
        th+=[threading.Thread(target=gem,args=(G,m,d)) for d in src]
    [x.start() for x in th]; [x.join() for x in th]
