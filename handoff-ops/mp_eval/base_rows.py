import sys,json,time,threading,urllib.request
sys.path.insert(0,'/home/user/ops')
from br_write import br_call
S='/tmp/claude-0/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88/scratchpad/'
ids=[int(x) for x in sys.argv[2].split(',')]; out={}
rows={i:br_call('GET',f'rows/table/974/{i}/?user_field_names=true')['body'] for i in ids}
def call(i):
    r=rows[i]; row={'text-orig':r['text-orig'],'lang':[{'id':0,'value':'russian'}],'status':''}
    t=time.time()
    try:
        rq=urllib.request.Request('https://kuts.air2.top/webhook/lego-std-test-mp',data=json.dumps({'row':row}).encode(),headers={'Content-Type':'application/json'},method='POST')
        with urllib.request.urlopen(rq,timeout=900) as f: o=json.loads(f.read().decode())
    except Exception as e: o={'ok':False,'meta':{'error':str(e)[:200]}}
    o['_wall']=round(time.time()-t); out[i]=o
th=[threading.Thread(target=call,args=(i,)) for i in ids]; [t.start() for t in th]; [t.join() for t in th]
json.dump({str(k):v for k,v in out.items()},open(S+f'iter_{sys.argv[1]}.json','w'),ensure_ascii=False)
for i,o in sorted(out.items()): print(i,o.get('ok'),o['_wall'],(o.get('meta') or {}).get('cost_usd'),(o.get('meta') or {}).get('error'))
