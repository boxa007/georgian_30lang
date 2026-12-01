import sys,json,copy,uuid,time,threading,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops'); ARGV=sys.argv[:]; sys.argv=sys.argv[:1]
from n8n import req,B
from pgq import _rm
import gen5
NEW=['Final Facts','Two Items','Two Drafts','Any draft?','Facts Pre','Choose Draft','Final Apply','Fact Editor','Fact Apply','Edit changed?','Keep Judge','Keep Apply','Story Writer B','Pick Input','Two drafts?','Pick Judge','Pick Apply','Plan Split','Language OK?','Need 2nd?','Writer B2','Draft B','Valid B?','Facts B','Choose Final','Seam Lint','Story Writer Fallback 5.6','Shape Fallback','Plan Split Fallback','Logic Input','Logic Editor','Editor Apply']
def build(src):
    w=req('GET','/api/v1/workflows/'+src); nd={n['name']:copy.deepcopy(n) for n in w['nodes']}
    KEEP=[k for k in gen5.KEEP if k in nd]+[k for k in NEW if k in nd]
    p='tmpg-'+uuid.uuid4().hex[:14]
    nodes=[nd[k] for k in KEEP]
    nodes+=[{'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
      {'name':'Row In','type':'n8n-nodes-base.code','typeVersion':2,'position':[200,0],'parameters':{'jsCode':"return [{json:$input.first().json.body.row}];"}},
      {'name':'Edit Fields46','type':'n8n-nodes-base.code','typeVersion':2,'position':[400,0],'parameters':{'jsCode':"return [{json:{...$input.first().json,nanobanana:''},pairedItem:{item:0}}];"}}]
    conns={}
    for k,v in w['connections'].items():
        if k in KEEP: conns[k]={'main':[[c for c in (o or []) if c['node'] in KEEP] for o in v['main']]}
    conns['Webhook']={'main':[[{'node':'Row In','type':'main','index':0}]]}
    conns['Row In']={'main':[[{'node':'Edit Fields46','type':'main','index':0}]]}
    conns['Edit Fields46']={'main':[[{'node':'Row Source','type':'main','index':0}]]}
    conns['Row Source']={'main':[[{'node':'Edit Fields4','type':'main','index':0}]]}
    conns['Edit Fields4']={'main':[[{'node':'Edit Fields1','type':'main','index':0}]]}
    return p,{'name':'TMP luna6 dry '+p,'nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','executionTimeout':1200}},KEEP
if __name__=='__main__':
    sys.argv=ARGV
    src=sys.argv[1] if len(sys.argv)>1 and sys.argv[1]!='-' else open('/home/user/ops/luna6_id.txt').read().strip()
    S={x['row']['id']:x['row'] for x in json.load(open('/home/user/ops/src_rows.json'))}
    rows=[]
    PAIRS=json.loads(sys.argv[2]) if len(sys.argv)>2 else [[2536,'russian'],[2540,'georgian'],[2547,'hungerian']]
    OUTF=sys.argv[3] if len(sys.argv)>3 else '/home/user/ops/luna6_dry_raw.json'
    for rid,lang in PAIRS:
        r=dict(S[rid]); r['lang']=[{'id':0,'value':lang}]; r['status']='DONE'; rows.append(r)
    p,wf,KEEP=build(src); print('KEEP last',KEEP[-10:])
    w=req('POST','/api/v1/workflows',wf); res={}
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        th=[threading.Thread(target=gen5.call,args=(p,r,i,res)) for i,r in enumerate(rows)]
        [t.start() for t in th]; [t.join() for t in th]
    finally:
        import os
        if os.environ.get('KEEPWF'): open('/home/user/ops/luna6_keep.txt','w').write(w['id'])
        else: _rm(w['id'])
    json.dump({'rows':rows,'res':[res.get(i) for i in range(len(rows))]},open(OUTF,'w'),ensure_ascii=False)
    for i,r in enumerate(rows): print(r['lang'][0]['value'], json.dumps(res.get(i),ensure_ascii=False)[:400])
