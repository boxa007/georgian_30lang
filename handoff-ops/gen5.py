import sys,json,copy,uuid,time,threading,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
KEEP=['Row Source','Edit Fields4','Edit Fields1','Select CTA Variant1','Limit1','Render Story Prompt','Story Writer 3 Parts2','Shape Story Output','LLM Retry Gate','Rate Probe','Compute Backoff','If LLM Retry','Wait LLM Limit','Validate Story2','Code in JavaScript2','Check Story','Needs Fix?','Build Fix','Story Fixer','Apply Fix','Restore Story','Check Failed?','Quality Fail','Assemble Base','Discussion Input','Discussion AI','Discussion Check','Retry Discussion?','Discussion AI 2','Assemble Outputs2']
def build():
    w=req('GET','/api/v1/workflows/b9crSDPva1ILFdk2'); nd={n['name']:copy.deepcopy(n) for n in w['nodes']}
    p='tmpg-'+uuid.uuid4().hex[:14]
    nodes=[nd[k] for k in KEEP]
    nodes+=[{'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
      {'name':'Row In','type':'n8n-nodes-base.code','typeVersion':2,'position':[200,0],'parameters':{'jsCode':"return [{json:$input.first().json.body.row}];"}},
      {'name':'Edit Fields46','type':'n8n-nodes-base.code','typeVersion':2,'position':[400,0],'parameters':{'jsCode':"return [{json:{...$input.first().json,nanobanana:''},pairedItem:{item:0}}];"}}]
    conns={}
    for k,v in w['connections'].items():
        if k in KEEP:
            conns[k]={'main':[[c for c in (o or []) if c['node'] in KEEP] for o in v['main']]}
    conns['Webhook']={'main':[[{'node':'Row In','type':'main','index':0}]]}
    conns['Row In']={'main':[[{'node':'Edit Fields46','type':'main','index':0}]]}
    conns['Edit Fields46']={'main':[[{'node':'Row Source','type':'main','index':0}]]}
    conns['Row Source']={'main':[[{'node':'Edit Fields4','type':'main','index':0}]]}
    conns['Edit Fields4']={'main':[[{'node':'Edit Fields1','type':'main','index':0}]]}
    st={'executionOrder':'v1','executionTimeout':900}
    return p,{'name':'TMP sql gen5 '+p,'nodes':nodes,'connections':conns,'settings':st}
def call(p,row,idx,res):
    body=json.dumps({'row':row}).encode()
    for i in range(8):
        try:
            r=urllib.request.Request(B+'/webhook/'+p,data=body,method='POST',headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(r,timeout=590) as f: res[idx]=json.loads(f.read().decode()); return
        except urllib.error.HTTPError as e:
            if e.code==404 and i<7: time.sleep(2); continue
            res[idx]={'error':f'{e.code} '+e.read().decode()[:300]}; return
        except Exception as e: res[idx]={'error':str(e)[:300]}; return
if __name__=='__main__':
    src=json.load(open('/home/user/ops/src_rows.json'))
    want=['spanish','portuguese','czech','germany','france']
    rows=[]
    for lang in want:
        s=[x for x in src if (x['row'].get('lang')[0]['value'] if isinstance(x['row'].get('lang'),list) else x['row'].get('lang'))==lang][0]
        rows.append(s['row'])
    p,wf=build(); w=req('POST','/api/v1/workflows',wf); res={}
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        th=[threading.Thread(target=call,args=(p,r,i,res)) for i,r in enumerate(rows)]
        [t.start() for t in th]; [t.join() for t in th]
    finally: _rm(w['id'])
    json.dump({'rows':rows,'res':[res.get(i) for i in range(len(rows))]},open('/home/user/ops/gen5_raw.json','w'),ensure_ascii=False)
    for i,r in enumerate(rows):
        x=res.get(i) or {}
        print(i,want[i],'| keys:',list(x.keys())[:6] if isinstance(x,dict) else x,'| status',x.get('discussion_status'),'| err',x.get('error') or x.get('message'))
