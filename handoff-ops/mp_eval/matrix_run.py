import sys,json,time,urllib.request,urllib.parse; sys.path.insert(0,'/home/user/ops')
from br_write import br_call
import pgq
SRC=json.load(open('/tmp/matrix_src.json'))
PIPES=['lego-kw4-crop','lego-kw4-v56std','lego-kw4-luna6std','lego-luna6mp-da','lego-luna6mp-disc','lego-luna6-dofamin-da','lego-luna6-dofamin-disc','lego-2.8-konec-new-da','lego-2.8-konec-new-disc']
WAVES=[('crop','1:1'),('crop','4:5'),('remake','1:1'),('remake','4:5'),('textimg','1:1'),('textimg','4:5')]
only=sys.argv[1:]
KEEP=set()
def get(u):
    with urllib.request.urlopen(u,timeout=60) as f: return f.read().decode()
OUT='/tmp/matrix_results.json'
try: res=json.load(open(OUT))
except Exception: res={}
for wi,(img,ratio) in enumerate(WAVES):
    if only and str(wi) not in only: continue
    key=f'{img}_{ratio}'
    if key in res: continue
    ids=[]
    ready=[x['id'] for x in br_call('GET','rows/table/974/?user_field_names=true&size=200&filter__status__equal=')['body']['results'] if x['id'] in KEEP]
    ids=ready[:len(PIPES)]
    for p in PIPES[len(ids):]:
        r=br_call('POST','rows/table/974/?user_field_names=true',{'text-orig':SRC['text'],'lang':SRC['lang'],'image_url':SRC['image_url'],'website':SRC['website'],'status':'','error':''})
        ids.append(r['body']['id'])
    t0=time.time(); print(key,'rows',ids,flush=True)
    jobs={}
    for p in PIPES:
        q=f"type={p}&tableId=974&limit=1&parallel=1&publish=live&quality=low&image={img}"+("&ratio=4:5" if ratio=='4:5' else "")
        o=json.loads(get('https://kuts.air2.top/webhook/lego-dispatch?'+q)); jobs[p]=o.get('job_id'); 
        if not o.get('ok'): print('  НЕ СТАРТОВАЛО',p,o,flush=True)
        # ждём, пока задание захватит строку (Processing), прежде чем стартовать следующее
        t1=time.time()
        while time.time()-t1<120:
            time.sleep(8)
            pr=sum(1 for i in ids if br_call('GET',f'rows/table/974/{i}/?user_field_names=true')['body'].get('status') not in ('',None))
            if pr>=len(jobs): break
    deadline=time.time()+35*60
    while time.time()<deadline:
        time.sleep(30)
        st=[br_call('GET',f'rows/table/974/{i}/?user_field_names=true')['body'].get('status') for i in ids]
        print(' ',int(time.time()-t0),'с',st,flush=True)
        js=pgq.pg('select status from lego_jobs where id in (%s)'%','.join(str(j) for j in jobs.values() if j))
        if all(s in('DONE','FAILED','BROKEN_IMAGE','') for s in st) and all(j['status']!='running' for j in js) and not any(s=='' and False for s in st): break
    rows=[]
    for i in ids:
        x=br_call('GET',f'rows/table/974/{i}/?user_field_names=true')['body']
        cl=pgq.pg(f"select p.name from lego_claims c join lego_pipelines p on p.id=c.pipeline_id where c.row_id={i} and c.table_id=974 order by c.id limit 1")
        rows.append({'row':i,'pipeline':(cl[0]['name'] if cl and cl[0] else None),'status':x.get('status'),'error':str(x.get('error'))[:160],'url13':x.get('blog_url-1-3'),'url4':x.get('blog_url-4'),'image':x.get('image'),'title':str(x.get('blog_title'))[:70]})
    res[key]={'rows':rows,'jobs':jobs,'secs':int(time.time()-t0)}; json.dump(res,open(OUT,'w'),ensure_ascii=False)
    print('ВОЛНА',key,'готово',[ (r['pipeline'],r['status']) for r in rows],flush=True)
    # остановить хвосты на всякий случай
    for p in PIPES: get(f"https://kuts.air2.top/webhook/lego-dispatch?stop=1&type={p}&tableId=974")
print('ВСЕ ВОЛНЫ ЗАВЕРШЕНЫ',flush=True)
