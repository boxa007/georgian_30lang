import os,sys,json,re,time,urllib.request,threading
sys.path.insert(0,'/home/user/ops')
import br_write
D='/home/user/ops/exp34/funnel/'
KEY=re.search(r'sk-ant-[A-Za-z0-9_-]+',open('/root/.claude/projects/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88.jsonl',encoding='utf-8').read()).group(0)
WS=open(D+'prompt_v21_write_system.txt',encoding='utf-8').read()
def run(did):
    src=br_write.br_call('GET',f'rows/table/975/{did}/?user_field_names=true')['body']['text-orig']
    plan=open(D+f'plan26_{did}.txt',encoding='utf-8').read()
    user='ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src+'\n\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.'
    body={'model':'claude-sonnet-5-5','max_tokens':16000,'system':WS,'messages':[{'role':'user','content':user}],'thinking':{'type':'between_tools'}}
    r=urllib.request.Request('https://api.anthropic.com/v1/messages',data=json.dumps(body).encode(),headers={'x-api-key':KEY,'anthropic-version':'2023-06-01','content-type':'application/json'})
    t=time.time()
    d=json.loads(urllib.request.urlopen(r,timeout=900).read())
    st=''.join(c.get('text','') for c in d['content'] if c.get('type')=='text').strip()
    u=d['usage']; c=(u['input_tokens']*2+u['output_tokens']*10)/1e6
    head=open(D+f'story26_{did}.txt',encoding='utf-8').read().split('\n')[0]
    open(D+f'sonstory26_{did}.txt','w',encoding='utf-8').write(head+'\n\n'+st)
    parts=re.split(r'=== ЧАСТЬ \d ===',st)
    print(did,round(time.time()-t),'s $%.3f'%c,[len(p) for p in parts],flush=True)
th=[threading.Thread(target=run,args=(i,)) for i in (5356,5333,5379,5518)]
[x.start() for x in th]; [x.join() for x in th]
