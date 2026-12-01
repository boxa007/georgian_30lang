# LEGO этап 2: сухой тест CTA-модулей через оркестратор (строка 2545). Ничего не публикует.
# python3 test_lego2.py [type[:lang] ...]   напр.  lego-test-v56-da lego-test-luna6-disc  |  lego-test-v56-da:german
import sys,json,re,threading,urllib.request,urllib.error,time
sys.path.insert(0,'/home/user/ops')
from n8n import B
S={x['row']['id']:x['row'] for x in json.load(open('/home/user/ops/src_rows.json'))}
base=dict(S['2545'] if '2545' in S else S[2545]); base['status']='DONE'
ARGS=sys.argv[1:] or ['lego-test-v56-da','lego-test-luna6-disc']
res={}
def call(a):
    t,_,lang=a.partition(':'); lang=lang or 'russian'
    row=dict(base); row['lang']=[{'id':0,'value':lang}]
    body=json.dumps({'type':t,'row':row}).encode(); t0=time.time(); k=a
    try:
        r=urllib.request.Request(B+'/webhook/lego-orch-test',data=body,method='POST',headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(r,timeout=900) as f: res[k]=json.loads(f.read().decode())
    except urllib.error.HTTPError as e: res[k]={'error':f'{e.code} '+e.read().decode()[:400]}
    except Exception as e: res[k]={'error':str(e)[:300]}
    res[k]['_wall_s']=round(time.time()-t0,1)
th=[threading.Thread(target=call,args=(a,)) for a in ARGS]; [x.start() for x in th]; [x.join() for x in th]
out='/home/user/ops/modular/stage2_raw_%d.json'%int(time.time())
json.dump({'res':res},open(out,'w'),ensure_ascii=False); print('raw ->',out)
def cyr(s):
    L=re.findall(r'[^\W\d_]',s); return round(sum(1 for c in L if 'Ѐ'<=c<='ӿ')/max(1,len(L)),3)
CF=['ok','mode','lang','cta_part1','cta_part2','comment_tail','part3_label','meta']
for k,r in res.items():
    print('=====',k,'wall',r.get('_wall_s'),'err',r.get('error'))
    c=r.get('cta') or {}
    print(' top ok',r.get('ok'),'| text.ok',(r.get('text') or {}).get('ok'),'| cta keys',sorted(c.keys()))
    print(' contract missing:',[f for f in CF if f not in c],'| empty:',[f for f in ['cta_part1','cta_part2','comment_tail','part3_label'] if not str(c.get(f,'')).strip()])
    print(' meta',json.dumps(c.get('meta'),ensure_ascii=False))
    for f in ['cta_part1','cta_part2','comment_tail','part3_label']: print(' ',f,'=',json.dumps(c.get(f),ensure_ascii=False)[:700])
    sf=r.get('story_final') or {}
    print(' story_final cta == cta:',sf.get('cta_part1')==c.get('cta_part1') and sf.get('cta_part2')==c.get('cta_part2'),'| cyr share cta',cyr(str(c.get('cta_part1',''))+str(c.get('cta_part2',''))))
    print(' has Да/лайк:', bool(re.search(r'«Да»|лайк',str(c.get('cta_part1'))+str(c.get('cta_part2')))),'| has ❤ 👇👇👇:', '❤' in str(c.get('comment_tail')), '👇👇👇' in str(c.get('comment_tail')))
