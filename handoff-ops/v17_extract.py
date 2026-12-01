import sys,json;sys.path.insert(0,'/home/user/ops')
from n8n import req
P={'gpt-5.6-luna':(0.2,1.2),'gpt-6-luna':(0.1,0.5),'gpt-6.1-terra':(1,5)}
wf=open('/home/user/ops/luna6_keep.txt').read().strip(); tag=sys.argv[1]
ex=sorted(req('GET',f'/api/v1/executions?workflowId={wf}&limit=20&includeData=true')['data'],key=lambda e:e['id']); tot=[]; cnt={}
for e in ex:
    rd=e['data']['resultData']['runData']; by={}
    def walk(o):
        if isinstance(o,dict):
            u=o.get('usage')
            if isinstance(u,dict) and 'input_tokens' in u:
                m=o.get('model','?'); by.setdefault(m,[0,0]); by[m][0]+=u['input_tokens']; by[m][1]+=u['output_tokens']
            for v in o.values(): walk(v)
        elif isinstance(o,list):
            for v in o: walk(v)
    for node,runs in rd.items():
        for r in runs: walk(r.get('data'))
    c=sum(i/1e6*P.get(m,(0,0))[0]+o/1e6*P.get(m,(0,0))[1] for m,(i,o) in by.items())
    sl=rd.get('Seam Lint'); sj=sl[0]['data']['main'][0][0]['json'] if sl else None
    try: rid=rd['Row In'][0]['data']['main'][0][0]['json']['id']
    except: rid='?'
    if sj:
        st=json.loads(sj['message']['content']); cnt[rid]=cnt.get(rid,0)+1
        open(f'/home/user/ops/iter2545/{tag}_{rid}_{cnt[rid]}.txt','w').write('\n\n'.join(f'=== {p} ===\n{st.get(p,"")}' for p in ['headline','part1','part2','part3','part4']))
        info=(rid,cnt[rid],sj.get('fact_scores'),sj.get('pick'))
    else: info=(rid,e['status'],'нет результата')
    print(e['id'],e['status'],info,'B2' if 'Writer B2' in rd else '--','$%.4f'%c,e['startedAt'][11:19],(e.get('stoppedAt') or '')[11:19]); tot.append(c)
print('n',len(tot),'avg $%.4f'%(sum(tot)/max(1,len(tot))))
