import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
SP=open(D+'prompt_v30_split_system.txt',encoding='utf-8').read(); RW=open(D+'prompt_v30_rewrite_system.txt',encoding='utf-8').read()
src=open('/tmp/art_clean.txt',encoding='utf-8').read()
title=re.match(r'# (.*)',src).group(1)
body=src.split('\n',1)[1]
body=re.sub(r'^## Chapter \d+: .*$','',body,flags=re.M)
paras=[p.strip() for p in re.split(r'\n\s*\n',body) if p.strip()]
print('paras',len(paras),'chars',sum(map(len,paras)),flush=True)
LM=LLM(); L=LM.__enter__()
def cost(u): return ((u.get('input_tokens',0)*0.1)+(u.get('output_tokens',0)*0.5))/1e6
tot=[0.0]
def call(sys_,user,eff,mx):
    r=L.call({'model':'gpt-6-luna','max_output_tokens':mx,'reasoning':{'effort':eff},'input':[{'role':'system','content':sys_},{'role':'user','content':user}],'store':False})
    tot[0]+=cost(r.get('usage',{})); return (text(r) or '').strip()
EFF=sys.argv[1] if len(sys.argv)>1 else 'medium'
t0=time.time()
num='\n\n'.join(f'[{i}] {p}' for i,p in enumerate(paras))
j=json.load(open(D+'split30.json')); cuts=j['cuts']; names=j['names']
b=[0]+cuts+[len(paras)]
parts=[paras[b[i]:b[i+1]] for i in range(4)]
print('part chars',[sum(map(len,p)) for p in parts],flush=True)
glos='\n'.join(f'{k} → {v}' for k,v in names.items())
res={}
def work(i):
    prev='\n\n'.join(parts[i-1][-4:]) if i else '(это первая часть)'
    nxt='\n\n'.join(parts[i+1][:3]) if i<3 else '(это последняя часть)'
    u=f'СЛОВАРЬ ИМЁН:\n{glos}\n\nЭТО ЧАСТЬ {i+1} ИЗ 4.\nЗАГОЛОВОК ОРИГИНАЛА: {title}\n\nКОНЕЦ ПРЕДЫДУЩЕЙ ЧАСТИ (оригинал, только для ориентира):\n{prev}\n\nНАЧАЛО СЛЕДУЮЩЕЙ ЧАСТИ (оригинал, не включать):\n{nxt}\n\nТЕКСТ ЧАСТИ ДЛЯ РЕРАЙТА:\n'+'\n\n'.join(parts[i])
    s=time.time(); res[i]=call(RW,u,EFF,40000); print('part',i+1,len(res[i]),'chars',round(time.time()-s),'s',flush=True)
th=[threading.Thread(target=work,args=(i,)) for i in range(4)]
[x.start() for x in th]; [x.join() for x in th]
open(D+f'rewrite30_{EFF}.txt','w',encoding='utf-8').write('\n\n'.join(f'=== ЧАСТЬ {i+1} ===\n\n'+res[i] for i in range(4)))
for i in range(4):
    open(D+f'rewrite30_{EFF}_p{i+1}.txt','w',encoding='utf-8').write(res[i])
LM.__exit__(); print('DONE $%.3f'%tot[0],round(time.time()-t0),'s','ratio',[round(len(res[i])/sum(map(len,parts[i])),2) for i in range(4)],'latin',[len(re.findall(r'[A-Za-z]',res[i])) for i in range(4)])
