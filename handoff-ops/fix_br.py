import json,re,time,sys
from n8n import req
PAT=re.compile(r"const toHtml = \(t\) => String\(t\)\s*\.split\(/\\n\{2,\}/\)\s*\.map\(p => '<p>' \+ p\.trim\(\)\.replace\(/\\n/g, '<br>'\) \+ '</p>'\)\s*\.join\('\\n'\);")
NEW="const toHtml = (t) => String(t)\n  .split(/\\n+/)               // каждый перенос строки = отдельный абзац <p> (без <br>)\n  .map(p => p.trim())\n  .filter(Boolean)\n  .map(p => '<p>' + p + '</p>')\n  .join('\\n');"
ids=[];cur=None
while True:
    r=req('GET','/api/v1/workflows?limit=100'+('&cursor='+cur if cur else ''))
    ids+= [(w['id'],w['active'],w['name']) for w in r['data']]
    cur=r.get('nextCursor')
    if not cur: break
apply='--apply' in sys.argv
for wid,act,name in ids:
    if not act: continue
    w=req('GET','/api/v1/workflows/'+wid); hit=[]
    for n in w['nodes']:
        s=n['parameters'].get('jsCode') or ''
        if 'toHtml' in s:
            k=len(PAT.findall(s)); hit.append((n['name'],k))
            if k: n['parameters']['jsCode']=PAT.sub(lambda m:NEW,s)
    if not hit: continue
    print(wid,name[:70],hit)
    if apply and any(k for _,k in hit):
        json.dump(w,open(f'backups/{wid}_{int(time.time())}_pre_brfix.json','w'),ensure_ascii=False)
        cur2=req('GET','/api/v1/workflows/'+wid)
        assert cur2['updatedAt']==w['updatedAt']
        st={k:v for k,v in w['settings'].items() if k in('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
        r=req('PUT','/api/v1/workflows/'+wid,{'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':st})
        print('  updated',r['updatedAt'],'active',r['active'])
