import sys,json,time,uuid,random,threading,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
import gen4m, lunax
from lunax import body,SCHEMA,LEN,PLAN,EDIT_SYS,LOGIC,plan_schema
from llm import LLM,text
from n8n import req,B
from pgq import _rm
PICK=[(2536,'russian'),(2540,'georgian'),(2547,'hungerian')]
def render(row):
    p,wf=gen4m.build('gpt-6-luna')
    wf['nodes']=[n for n in wf['nodes'] if n['name']!='Story Writer 3 Parts2']
    for v in wf['connections'].values(): v['main']=[[c for c in o if c['node']!='Story Writer 3 Parts2'] for o in v['main']]
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate"); time.sleep(1.5)
        for i in range(6):
            try:
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+p,data=json.dumps({'row':row}).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=120) as f: r=json.loads(f.read()); return {'system':r['system_prompt'],'user':r['user_prompt']}
            except urllib.error.HTTPError as e:
                if e.code==404: time.sleep(2); continue
                raise
    finally: _rm(w['id'])
def gen(L,pr,kind,res,key):
    if kind=='5.6': r=L.call(body('gpt-5.6-luna',pr['system'],pr['user'],SCHEMA))
    else:
        r1=L.call(body('gpt-6-luna',pr['system']+LEN+PLAN,pr['user'],plan_schema())); j1=json.loads(text(r1)); j1.pop('plan',None)
        r=L.call(body('gpt-6-luna',EDIT_SYS+LOGIC+pr['system'],'ИСХОДНИК:\n'+pr['user']+'\n\nЧЕРНОВИК (JSON):\n'+json.dumps(j1,ensure_ascii=False),SCHEMA))
        r['_t']=r1.get('_t',0)+r.get('_t',0); r['_u1']=r1.get('usage')
    res[key]=r
if __name__=='__main__':
    src={x['row']['id']:x['row'] for x in json.load(open('/home/user/ops/src_rows.json'))}
    prs={}
    for rid,lang in PICK:
        row=dict(src[str(rid)] if str(rid) in src else src[rid]); row['lang']=lang
        prs[lang]=render(row); print(lang,'prompt',len(prs[lang]['system']),'out lang ok' if lang in prs[lang]['system'] else 'LANG?')
    json.dump(prs,open('/home/user/ops/lunax2_prompts.json','w'),ensure_ascii=False)
    res={}
    with LLM() as L:
        th=[threading.Thread(target=gen,args=(L,prs[lang],k,res,f'{lang}|{k}#{i}')) for lang in prs for k in ('5.6','PE') for i in (1,2)]
        [t.start() for t in th]; [t.join() for t in th]
    json.dump(res,open('/home/user/ops/lunax2_raw.json','w'),ensure_ascii=False)
    for k in sorted(res):
        t=text(res[k]); 
        if not t: print(k,'ERR',str(res[k])[:300]); continue
        j=json.loads(t); print(k,res[k]['_t'],'с слов',sum(len(j[p].split()) for p in ['part1','part2','part3','part4']),'зн',sum(len(j[p]) for p in ['part1','part2','part3','part4']))
