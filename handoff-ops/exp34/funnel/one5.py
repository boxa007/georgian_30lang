import os,sys,json,re,time,urllib.request,threading
sys.path.insert(0,'/home/user/ops')
import br_write
D='/home/user/ops/exp34/funnel/'
KEY=re.search(r'sk-ant-usr-[A-Za-z0-9_-]+',open('/root/.claude/projects/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88.jsonl',encoding='utf-8').read()).group(0)
S=open(D+'prompt_v5_system.txt',encoding='utf-8').read(); U=open(D+'prompt_v5_user.txt',encoding='utf-8').read()
HP=br_write.br_call('GET','rows/table/980/203/?user_field_names=true')['body']['prompt']
RULES=br_write.br_call('GET','rows/table/980/201/?user_field_names=true')['body']['prompt']
def call(system,user,mx):
    body={'model':'claude-sonnet-5-5','max_tokens':mx,'messages':[{'role':'user','content':user}],'thinking':{'type':'between_tools'}}
    if system: body['system']=system
    r=urllib.request.Request('https://api.anthropic.com/v1/messages',data=json.dumps(body).encode(),headers={'x-api-key':KEY,'anthropic-version':'2023-06-01','content-type':'application/json'})
    d=json.loads(urllib.request.urlopen(r,timeout=600).read())
    return ''.join(c.get('text','') for c in d['content']),d['usage']
def cost(u): return (u['input_tokens']*2+u['output_tokens']*10)/1e6
def run(did):
    src=br_write.br_call('GET',f'rows/table/975/{did}/?user_field_names=true')['body']['text-orig']
    t=time.time(); txt,u=call(S,U.replace('{DONOR}',src),14000)
    card=re.search(r'<card>(.*?)</card>',txt,re.S); story=re.sub(r'<card>.*?</card>','',txt,flags=re.S).strip()
    open(D+f'card5_{did}.txt','w',encoding='utf-8').write(card.group(1).strip() if card else 'НЕТ КАРТОЧКИ')
    parts=re.split(r'=== ЧАСТЬ \d ===',story)
    open(D+f'story5_{did}.txt','w',encoding='utf-8').write(story)
    print(did,round(time.time()-t),'s writer $%.3f'%cost(u),[len(p) for p in parts])
th=[threading.Thread(target=run,args=(i,)) for i in (5346,5382,5294)]
[x.start() for x in th]; [x.join() for x in th]
