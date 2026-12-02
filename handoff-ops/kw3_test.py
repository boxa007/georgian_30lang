# Тест fix_kw3 на ВРЕМЕННЫХ копиях MjMH0iRoOzuJbLej (по копии на метод, CTA_METHOD_FORCE=m), копии удаляются.
# python3 kw3_test.py '1,2' out.json
import sys,json,threading,copy
sys.path.insert(0,'/home/user/ops'); A=sys.argv[:]; sys.argv=sys.argv[:1]
import luna6_dry, gen5, fix_kw3
from n8n import req
from pgq import _rm
sys.argv=A
METHODS=[int(x) for x in sys.argv[1].split(',')]; OUT=sys.argv[2]
S={x['row']['id']:x['row'] for x in json.load(open('/home/user/ops/src_rows.json'))}
PLAN={1:[[2536,'russian'],[2540,'russian'],[2543,'russian'],[2546,'hungerian'],[2544,'english']],
      2:[[2544,'russian'],[2545,'russian'],[2547,'russian'],[2536,'georgian'],[2540,'germany']],
      3:[[2540,'russian'],[2546,'russian'],[2544,'russian'],[2543,'polish'],[2545,'ukrainian']],
      4:[[2547,'russian'],[2536,'russian'],[2545,'russian'],[2546,'spanish'],[2547,'arabic']]}
res={}; wfs=[]; th=[]
try:
    for m in METHODS:
        p,wf,KEEP=luna6_dry.build('MjMH0iRoOzuJbLej')
        nd={n['name']:n for n in wf['nodes']}; fix_kw3.patch(nd,'A')
        js=nd['Select CTA Variant1']['parameters']['jsCode']; assert 'const CTA_METHOD_FORCE = 0;' in js
        nd['Select CTA Variant1']['parameters']['jsCode']=js.replace('const CTA_METHOD_FORCE = 0;','const CTA_METHOD_FORCE = %d;'%m)
        wf['name']='TMP kw3 test M%d '%m+p
        wf['nodes'].append({'name':'Test Out','type':'n8n-nodes-base.code','typeVersion':2,'position':[3000,0],'parameters':{'jsCode':"const c=$('Select CTA Variant1').first().json;const o={...$input.first().json};for(const k of Object.keys(c))if(k.startsWith('cta_')||k==='cta2_seed_text')o['sel_'+k]=c[k];return [{json:o}];"}})
        wf['connections'].setdefault('Assemble Outputs2',{'main':[[]]})['main'][0].append({'node':'Test Out','type':'main','index':0})
        w=req('POST','/api/v1/workflows',wf); wfs.append(w['id']); req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for i,(rid,lang) in enumerate(PLAN[m]):
            r=dict(S[rid]); r['lang']=[{'id':0,'value':lang}]; r['status']='DONE'
            k=f'{m}-{i}'; res[k]={'m':m,'rid':rid,'lang':lang}
            def go(p=p,r=r,k=k):
                tmp={}; gen5.call(p,r,0,tmp); res[k]['out']=tmp.get(0)
            th.append(threading.Thread(target=go))
    [t.start() for t in th]; [t.join() for t in th]
finally:
    for wid in wfs: _rm(wid)
json.dump(res,open(OUT,'w'),ensure_ascii=False)
for k,v in res.items():
    o=v.get('out') or {}; print(k,v['lang'],'ERR' if 'error' in o or 'text' not in o else 'ok', str(o.get('error',''))[:200])
