import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
SP=open(D+'prompt_v31_split_system.txt',encoding='utf-8').read(); CP=open(D+'prompt_v31_compress_system.txt',encoding='utf-8').read()
src=open('/tmp/art_clean.txt',encoding='utf-8').read()
title=re.match(r'# (.*)',src).group(1)
body=re.sub(r'^## Chapter \d+: .*$','',src.split('\n',1)[1],flags=re.M)
paras=[p.strip() for p in re.split(r'\n\s*\n',body) if p.strip()]
EFF=sys.argv[1] if len(sys.argv)>1 else 'medium'
LM=LLM(); L=LM.__enter__()
tot=[0.0]
def call(s,u,eff,mx):
    r=L.call({'model':'gpt-6-luna','max_output_tokens':mx,'reasoning':{'effort':eff},'input':[{'role':'system','content':s},{'role':'user','content':u}],'store':False})
    c=((r.get('usage',{}).get('input_tokens',0)*0.1)+(r.get('usage',{}).get('output_tokens',0)*0.5))/1e6; tot[0]+=c
    return (text(r) or '').strip()
t0=time.time()
out=call(SP,'ЗАГОЛОВОК: '+title+'\n\n'+'\n\n'.join(f'[{i}] {p}' for i,p in enumerate(paras)),'high',24000)
j=json.loads(re.search(r'\{.*\}',out,re.S).group(0)); json.dump(j,open(D+'split31.json','w'),ensure_ascii=False,indent=1)
cuts=j['cuts']; print('cuts',cuts,'cliffs',j['cliffs'],round(time.time()-t0),'s $%.3f'%tot[0],flush=True)
b=[0]+cuts+[len(paras)]; parts=[paras[b[i]:b[i+1]] for i in range(4)]
glos='\n'.join(f'{k} → {v}' for k,v in j['names'].items()); cast='\n'.join(j['cast'])
res={}; tries={}
def work(i):
    pl=j['parts'][i]
    prev='\n\n'.join(parts[i-1][-3:]) if i else '(это первая часть)'
    nxt='\n\n'.join(parts[i+1][:3]) if i<3 else '(это последняя часть)'
    cliff=('CLIFF (о чём последний абзац): '+j['cliffs'][i]) if i<3 else 'Это развязка.'
    u=f"СЛОВАРЬ ИМЁН:\n{glos}\n\nДЕЙСТВУЮЩИЕ ЛИЦА:\n{cast}\n\nЭТО ЧАСТЬ {i+1} ИЗ 4. ЗАГОЛОВОК ИСХОДНИКА: {title}\n\nMUST:\n- "+'\n- '.join(pl['must'])+"\n\nCUT:\n- "+'\n- '.join(pl['cut'])+f"\n\n{cliff}\n\nКОНЕЦ ПРЕДЫДУЩЕЙ ЧАСТИ (исходник, для ориентира):\n{prev}\n\nНАЧАЛО СЛЕДУЮЩЕЙ ЧАСТИ (исходник, не включать):\n{nxt}\n\nИСХОДНЫЙ КУСОК ДЛЯ СЖАТОГО РЕРАЙТА:\n"+'\n\n'.join(parts[i])
    t=call(CP,u,EFF,16000); n=1
    res[i]=t; tries[i]=n
th=[threading.Thread(target=work,args=(i,)) for i in range(4)]
[x.start() for x in th]; [x.join() for x in th]
LM.__exit__()
for i in range(4): open(D+f'compress31_p{i+1}.txt','w',encoding='utf-8').write(res[i])
open(D+'compress31.txt','w',encoding='utf-8').write('\n\n'.join(f'=== ЧАСТЬ {i+1} ===\n\n'+res[i] for i in range(4)))
print('DONE $%.3f'%tot[0],round(time.time()-t0),'s','lens',[len(re.sub(r'^ЗАГОЛОВОК:.*\n+','',res[i])) for i in range(4)],'tries',tries,'latin',[len(re.findall(r'[A-Za-z]',res[i])) for i in range(4)])
