import sys,json,subprocess,time
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
args=json.loads(sys.argv[1])
bodies=json.loads(subprocess.check_output(['node','/home/user/ops/cta/v13/mkbody.js',json.dumps(args)]))
res=[]
with LLM() as L:
    for a,b in zip(args,bodies):
        r=L.call(b); u=r.get('usage',{})
        cost=u.get('input_tokens',0)*0.1e-6+u.get('output_tokens',0)*0.5e-6
        t=text(r) if 'output' in r else str(r)[:300]
        res.append({'a':a,'t':r.get('_t'),'usage':u,'cost':cost,'out':t})
        print(a,'t=',r.get('_t'),'in',u.get('input_tokens'),'out',u.get('output_tokens'),'reason',(u.get('output_tokens_details') or {}).get('reasoning_tokens'),'$%.5f'%cost)
        print(t[:1500]); print()
json.dump(res,open('/home/user/ops/cta/v13/proto_'+str(int(time.time()))+'.json','w'),ensure_ascii=False,indent=1)
