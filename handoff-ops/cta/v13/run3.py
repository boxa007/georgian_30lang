from test_api import *
import sys
tag=sys.argv[1]
out={}
for lang,src,mode in [('ka','ka','comments'),('hu','hu','page'),('ru','ru','comments')]:
    key=f'test/fail-{tag}-{lang}-{mode}'
    seed(key,lang,ST[src][0]['story'],ST[src][0]['title'],POST if mode=='comments' else None,PAGE)
    r,t=get(v2req(key,'ru',POST if mode=='comments' else '',PAGE))
    out[key]={'t':t,'r':r}
    print(key,'t=',t,r.get('mode'),r.get('lang'),r.get('src'),'|',r.get('title'),'| comments',len(r.get('comments') or []),'| btn',(r.get('ui') or {}).get('btn'))
# unknown language + broken LLM -> fallback to site hint
key=f'test/fail-{tag}-null'; seed(key,None,ST['ka'][0]['story'],'x',None,PAGE)
r,t=get(v2req(key,'pl','',PAGE)); out[key]={'t':t,'r':r}
print(key,'t=',t,r.get('mode'),r.get('lang'),r.get('src'),'|',r.get('title'),'| btn',(r.get('ui') or {}).get('btn'))
print('stored texts:',pg(f"select count(*) n from cta_texts where post_key like 'test/fail-{tag}%'"))
json.dump(out,open(D+f'run3_{tag}.json','w'),ensure_ascii=False,indent=1)
