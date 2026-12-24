"""Разовый прогон тех же code-узлов workflow по запускам с SINCE; пишет cost_* в строки. --write для записи."""
import json,sys,subprocess,os
sys.path.insert(0,'/home/user/ops')
from n8n import req
import br_write
c=json.load(open('costs/wf.json')); w=req('GET',f"/api/v1/workflows/{c['id']}")
code={n['name']:n['parameters'].get('jsCode') for n in w['nodes']}
SINCE='2026-12-24T00:00:00'
ex=[]
for wid in json.load(open('/tmp/fb/sel.json')):
    cur=None
    while True:
        r=req('GET',f'/api/v1/executions?workflowId={wid}&limit=100'+(f'&cursor={cur}' if cur else ''))
        ex+=r['data']; cur=r.get('nextCursor')
        if not cur or not r['data'] or (r['data'][-1].get('startedAt') or '9')<SINCE: break
ex=[e for e in ex if e.get('stoppedAt') and e.get('startedAt') and e['startedAt']>=SINCE and e['status'] not in('running','waiting','new')]
print('runs since',SINCE,len(ex),{s:sum(e['status']==s for e in ex) for s in {e['status'] for e in ex}},flush=True)
def get(i): return req('GET',f'/api/v1/executions/{i}?includeData=true')
def slim(e):  # только то, что читает «Посчитать»
    rd=e['data']['resultData']['runData']
    return {'data':{'resultData':{'runData':{n:[{'data':{k:[[{'json':it.get('json')} for it in (o or []) if isinstance(it.get('json'),dict) and (k!='main' or idx==0 or 'model' in json.dumps(it['json'])[:4000] or 'usage' in it['json'] or 'body' in it['json'])] for o in v] for k,v in (r.get('data') or {}).items()},'metadata':r.get('metadata')} for idx,r in enumerate(runs)] for n,runs in rd.items()}}}}
mp=[];data=[]
for e in ex:
    d=get(e['id']); 
    if not d.get('data'): continue
    pid=str(e['id']); mp.append({'parent':pid,'id':pid}); data.append(slim(d))
    for runs in d['data']['resultData']['runData'].values():
        for r in runs:
            s=(r.get('metadata') or {}).get('subExecution')
            if s:
                sd=get(s['executionId'])
                if sd.get('data'): mp.append({'parent':pid,'id':str(s['executionId'])}); data.append(slim(sd))
json.dump({'map':mp,'data':data,'code':code['Посчитать']},open('/tmp/fb/calc.json','w'))
open('/tmp/fb/calc.js','w').write('''const fs=require('fs');const x=JSON.parse(fs.readFileSync('/tmp/fb/calc.json'));
const st={};const $input={all:()=>x.data.map(j=>({json:j}))};const $=()=>({all:()=>x.map.map(j=>({json:j}))});
const out=new Function('$input','$','$getWorkflowStaticData',x.code)($input,$,()=>st);
console.log(JSON.stringify({rows:out.map(o=>o.json),done:Object.keys(st.done).length}));''')
p=subprocess.run(['node','--max-old-space-size=4096','/tmp/fb/calc.js'],capture_output=True,text=True)
os.remove('/tmp/fb/calc.json')  # внутри есть токены сайтов
if p.returncode: print(p.stderr[-1500:]); sys.exit(1)
res=json.loads(p.stdout); rows=res['rows']
json.dump(rows,open('costs/today.json','w'),ensure_ascii=False,indent=1)
print('runs counted',res['done'],'article rows',len(rows),'unattributed',rows[0]['unattributed'] if rows else None)
import collections
for t in sorted({r['table'] for r in rows}):
    g=[r for r in rows if r['table']==t]
    print(t,'rows',len(g),'text $%.4f image $%.4f'%(sum(r['text'] for r in g),sum(r['image'] for r in g)),'multi-run',sum(r['runs']>1 for r in g),'unknown',collections.Counter(u for r in g for u in r['unknown']))
dec={}
for t in {r['table'] for r in rows}:
    f=br_write.br_call('GET',f'fields/table/{t}/')['body']
    dec[t]={x['name']:x['number_decimal_places'] for x in f if x['name'] in('cost_text','cost_image','cost_total')}
todo=[]
for r in rows:
    d=dec[r['table']]
    if not d or r['unknown']: continue
    v={'cost_text':r['text'],'cost_image':r['image'],'cost_total':r['text']+r['image']}
    todo.append({'id':int(r['row']),'table':r['table'],**{k:'%.*f'%(d[k],v[k]) for k in d}})
print('to write',{t:sum(x['table']==t for x in todo) for t in dec},'columns',{t:list(d) for t,d in dec.items() if d})
if '--write' in sys.argv:
    for t in {x['table'] for x in todo}:
        it=[{k:v for k,v in x.items() if k!='table'} for x in todo if x['table']==t]
        for i in range(0,len(it),100):
            r=br_write.br_call('PATCH',f'rows/table/{t}/batch/?user_field_names=true',{'items':it[i:i+100]})
            print('write',t,r.get('statusCode'),len(it[i:i+100]),str(r['body'])[:200] if r.get('statusCode')!=200 else '')
    for x in todo[:3]:
        b=br_write.br_call('GET',f"rows/table/{x['table']}/{x['id']}/?user_field_names=true")['body']
        print('check',x['table'],x['id'],b.get('cost_text'),b.get('cost_image'),b.get('cost_total'))
