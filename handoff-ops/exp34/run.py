import sys,json,time; sys.path.insert(0,'/home/user/ops')
from wfcall import call_wf
name,lang,srcf,tag=sys.argv[1:5]
wid=open('/tmp/lego34_id').read().strip()
src=open(srcf).read()
t=time.time()
try: r=call_wf(wid,{'row':{'lang':lang,'text-orig':src}},timeout=1500)
except Exception as e: r={'ok':False,'error':str(e)[:300]}
if isinstance(r,list): r=r[0].get('json',r[0]) if r else {}
json.dump(r,open(f'/home/user/ops/exp34/out_{tag}_{name}.json','w'),ensure_ascii=False)
s=r.get('story') or {}
print(name,tag,'ok=',r.get('ok'),'сек',int(time.time()-t),'части:',[len(s.get(f'part{i}','')) for i in (1,2,3,4)] if s else r.get('meta',{}).get('error'))
