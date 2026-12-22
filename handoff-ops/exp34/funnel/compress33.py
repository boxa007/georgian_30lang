import sys,json,re,time
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
PP=open(D+'prompt_v33_plan_system.txt',encoding='utf-8').read(); WP=open(D+'prompt_v33_write_system.txt',encoding='utf-8').read()
src=open(D+'art_006235_source.txt',encoding='utf-8').read()
title=re.match(r'# (.*)',src).group(1)
body=re.sub(r'^## Chapter \d+: .*$','',src.split('\n',1)[1],flags=re.M)
blocks=[];cur=''
for p in [p.strip() for p in re.split(r'\n\s*\n',body) if p.strip()]:
    cur+=('\n' if cur else '')+p
    if len(cur)>=450: blocks.append(cur);cur=''
if cur: blocks.append(cur)
LM=LLM(); L=LM.__enter__(); usage=[]
def call(name,s,u,mx):
    r=L.call({'model':'gpt-6-luna','max_output_tokens':mx,'reasoning':{'effort':'medium'},'input':[{'role':'system','content':s},{'role':'user','content':u}],'store':False})
    us=r.get('usage',{}); c=(us.get('input_tokens',0)*0.1+us.get('output_tokens',0)*0.5)/1e6
    usage.append((name,us.get('input_tokens'),us.get('output_tokens'),round(c,5))); print(usage[-1],flush=True)
    return (text(r) or '').strip()
try:
    t0=time.time()
    out=call('plan',PP,'ЗАГОЛОВОК: '+title+'\n\n'+'\n\n'.join(f'[{i}] {b}' for i,b in enumerate(blocks)),24000)
    open(D+'plan33_raw.txt','w').write(out)
    j=json.loads(re.search(r'\{.*\}',out,re.S).group(0)); json.dump(j,open(D+'plan33.json','w'),ensure_ascii=False,indent=1)
    names='\n'.join(f'{k} → {v}' for k,v in j['names'].items())
    res=[]
    for i,p in enumerate(j['parts']):
        ids=sorted({b for s in p['scenes'] for b in s['blocks'] if 0<=b<len(blocks)})
        sc='\n'.join(f"{n+1}) Где: {s['where']}. Кто: {s['who']}. Что: {s['what']}" for n,s in enumerate(p['scenes']))
        prev=res[-1][-1200:] if res else '(это первая часть)'
        u=(f"СЛОВАРЬ ИМЁН:\n{names}\n\nЛИЦА:\n"+'\n'.join(j['cast'])+"\n\nОБРАЩЕНИЯ:\n"+'\n'.join(j['address'])+f"\n\nЧАСТЬ {i+1} ИЗ 4. Заголовок оригинала: {title}\n\nСЦЕНЫ:\n{sc}\n\nСВЯЗКИ:\n"+'\n'.join(p.get('bridges',[]))+"\n\nSETUP:\n"+'\n'.join(p.get('setup',[]))+"\n\nCLUES:\n"+'\n'.join(p.get('clues',[]))+f"\n\nCLIFF: {p.get('cliff') or 'нет, это развязка'}\n\nКОНЕЦ ПРЕДЫДУЩЕЙ ЧАСТИ (уже написан):\n{prev}\n\nОТРЫВКИ ОРИГИНАЛА:\n"+'\n\n'.join(blocks[b] for b in ids))
        res.append(call(f'part{i+1}',WP,u,12000))
        open(D+f'compress33_p{i+1}.txt','w',encoding='utf-8').write(res[-1])
finally:
    LM.__exit__()
open(D+'compress33.txt','w',encoding='utf-8').write('\n\n'.join(f'=== ЧАСТЬ {i+1} ===\n\n'+t for i,t in enumerate(res)))
print('blocks',len(blocks),'cuts',j['cuts'],'DONE $%.4f'%sum(u[3] for u in usage),round(time.time()-t0),'s')
print('lens',[len(re.sub(r'^ЗАГОЛОВОК:.*\n+','',t)) for t in res],'latin',[len(re.findall(r'[A-Za-z]',t)) for t in res])
