import sys,json,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax, ds
from llm import LLM,text
PRICE={'gpt-6-luna':(0.1,0.5),'gpt-6.1-terra':(1,5)}
def c(m,r): u=r.get('usage',{}); a,b=PRICE[m]; return u.get('input_tokens',0)*a/1e6+u.get('output_tokens',0)*b/1e6
res={}
def go(L,sm,key):
    try:
        r1=L.call({'model':sm,'max_output_tokens':8000,'store':False,'input':[{'role':'system','content':ds.SHORT_SYS},{'role':'user','content':ds.PR['user']}]}); sh=text(r1)
        r2=L.call({'model':sm,'max_output_tokens':14000,'store':False,'input':[{'role':'system','content':ds.DETAIL_SYS},{'role':'user','content':ds.PR['user']+'\n\nКРАТКИЙ СЦЕНАРИЙ:\n'+sh}]}); de=text(r2)
        r3=L.call(lunax.body('gpt-6-luna',ds.PR['system']+ds.PROSE_ADD,ds.PR['user']+'\n\nПОДРОБНЫЙ СЦЕНАРИЙ:\n'+de,lunax.SCHEMA,{'max_output_tokens':32000})); st=json.loads(text(r3))
        res[key]={'story':st,'short':sh,'detail':de,'cost':c(sm,r1)+c(sm,r2)+c('gpt-6-luna',r3),'t':sum(r.get('_t',0) for r in (r1,r2,r3))}
    except Exception as e: res[key]={'error':repr(e)[:300]}
with LLM() as L:
    th=[threading.Thread(target=go,args=(L,m,f'{t}3_{i}')) for m,t in [('gpt-6.1-terra','terra'),('gpt-6-luna','luna')] for i in (1,2)]
    [x.start() for x in th]; [x.join() for x in th]
json.dump(res,open('/home/user/ops/iter2545/three_raw.json','w'),ensure_ascii=False)
for k,v in sorted(res.items()):
    if 'error' in v: print(k,'ERR',v['error']); continue
    s=v['story']
    open(f'/home/user/ops/iter2545/{k}.txt','w').write('\n\n'.join(f'=== {p} ===\n{s[p]}' for p in ['headline','part1','part2','part3','part4']))
    open(f'/home/user/ops/iter2545/{k}_scenario.txt','w').write('КРАТКИЙ:\n'+v['short']+'\n\nПОДРОБНЫЙ:\n'+v['detail'])
    print(k,f"${v['cost']:.4f}",round(v['t']),'с','слов',[len(s[p].split()) for p in ['part1','part2','part3','part4']],'сценарии',len(v['short'].split()),'/',len(v['detail'].split()),'| H:',s['headline'][:100])
