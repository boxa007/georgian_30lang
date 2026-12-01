import sys,json,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import gen4m
from n8n import req,B
from pgq import _rm
def render(row):
    p,wf=gen4m.build('gpt-6-luna')
    wf['nodes']=[n for n in wf['nodes'] if n['name']!='Story Writer 3 Parts2']
    for k,v in wf['connections'].items(): v['main']=[[c for c in o if c['node']!='Story Writer 3 Parts2'] for o in v['main']]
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
