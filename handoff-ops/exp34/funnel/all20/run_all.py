import sys,json,time,urllib.request,threading,queue,re
sys.path.insert(0,'/home/user/ops')
import br_write
from n8n import B
w=json.load(open('/tmp/lunac_wf.json'))
IDS=[5236,5240,5242,5255,5268,5270,5276,5285,5294,5297,5326,5333,5346,5356,5360,5372,5379,5382,5384,5518]
q=queue.Queue(); [q.put(i) for i in IDS]; res={}
def work():
    while True:
        try: did=q.get_nowait()
        except queue.Empty: return
        t=br_write.br_call('GET',f'rows/table/975/{did}/?user_field_names=true')['body']['text-orig']
        s=time.time(); err=None
        for attempt in range(2):
            try:
                r=urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+w['path'],data=json.dumps({'donor':t}).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=880)
                d=json.loads(r.read().decode()); err=None; break
            except Exception as e: err=f'{type(e).__name__} {str(e)[:120]}'; d=None
        if d:
            open(f'/home/user/ops/exp34/funnel/all_{did}.json','w',encoding='utf-8').write(json.dumps(d,ensure_ascii=False,indent=1))
            open(f'/home/user/ops/exp34/funnel/all_{did}.txt','w',encoding='utf-8').write(d['headline']+'\n\n'+'\n\n'.join(f'=== ЧАСТЬ {i} ===\n\n'+d[f'part{i}'] for i in range(1,5)))
        res[did]=(round(time.time()-s),d,err,len(t))
        print(did,len(t),round(time.time()-s),'s',('$%s %s %s fix=%s'%(d['cost_usd'],d['lengths'],d['issues'],d.get('auto_fixed'))) if d else 'ERR '+str(err),flush=True)
th=[threading.Thread(target=work) for _ in range(5)]
[x.start() for x in th]; [x.join() for x in th]
ok=[v for v in res.values() if v[1]]
print('DONE',len(ok),'ok of',len(IDS),'total $%.3f'%sum(v[1]['cost_usd'] for v in ok),'avg s',round(sum(v[0] for v in ok)/max(1,len(ok))))
