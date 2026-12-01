import sys,json,threading
sys.path.insert(0,'/home/user/ops'); arg=sys.argv[1:]; sys.argv=sys.argv[:1]
import lunax
from llm import LLM,text
P=json.load(open('/home/user/ops/lunax3_prompts.json'))
def gen(L,lang,kind,key,res):
    import copy
    g=dict(vars(lunax)); 
    # run with this language's prompt
    lunax.pr=P[lang]; r={}
    lunax.gen(L,kind,r,key); res[key]=r[key]
if __name__=='__main__':
    try: res=json.load(open('/home/user/ops/lunax3_raw.json'))
    except: res={}
    jobs=[(lang,k,i) for lang in P for k,i in [('5.6',1),('5.6',2),('PE',1),('PE',2),('L',1)] if f'{lang}|{k}#{i}' not in res or not text(res[f'{lang}|{k}#{i}'] or {})]
    with LLM() as L:
        for lang in P:   # one language at a time (lunax.pr is global)
            th=[threading.Thread(target=gen,args=(L,lang,k,f'{lang}|{k}#{i}',res)) for lg,k,i in jobs if lg==lang]
            lunax.pr=P[lang]
            [t.start() for t in th]; [t.join() for t in th]
            json.dump(res,open('/home/user/ops/lunax3_raw.json','w'),ensure_ascii=False)
    for k in sorted(res):
        r=res[k]; t=text(r)
        if not t: print(k,'ERR',str(r)[:200]); continue
        j=json.loads(t); print(k,r['_t'],'с',sum(len(j[p].split()) for p in ['part1','part2','part3','part4']),'слов',r.get('status'))
