# LEGO этап 1: сухой тест модулей TEXT через оркестратор (1 строка 2545, lang=russian). Ничего не публикует.
import sys,json,re,threading,urllib.request,urllib.error,time
sys.path.insert(0,'/home/user/ops')
from n8n import B
S={x['row']['id']:x['row'] for x in json.load(open('/home/user/ops/src_rows.json'))}
row=dict(S['2545'] if '2545' in S else S[2545]); row['lang']=[{'id':0,'value':'russian'}]; row['status']='DONE'
TYPES=sys.argv[1:] or ['lego-test-v56','lego-test-luna6']
res={}
def call(t):
    body=json.dumps({'type':t,'row':row}).encode(); t0=time.time()
    try:
        r=urllib.request.Request(B+'/webhook/lego-orch-test',data=body,method='POST',headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(r,timeout=900) as f: res[t]=json.loads(f.read().decode())
    except urllib.error.HTTPError as e: res[t]={'error':f'{e.code} '+e.read().decode()[:400]}
    except Exception as e: res[t]={'error':str(e)[:300]}
    res[t]['_wall_s']=round(time.time()-t0,1)
th=[threading.Thread(target=call,args=(t,)) for t in TYPES]; [x.start() for x in th]; [x.join() for x in th]
json.dump({'row':row,'res':res},open('/home/user/ops/modular/stage1_raw.json','w'),ensure_ascii=False)
F=['headline','hero_name','part1','part2','part3','part4','cta_part1','cta_part2','part2_label','part3_label','part4_label','final_badge','final_title','final_lead','final_quote','final_button','final_note']
def cyr(s):
    L=re.findall(r'[^\W\d_]',s); return round(sum(1 for c in L if 'Ѐ'<=c<='ӿ')/max(1,len(L)),3)
for t,r in res.items():
    print('=====',t,'wall',r.get('_wall_s'),'err',r.get('error'))
    x=r.get('text') or {}
    st=x.get('story') or {}
    print(' top keys',sorted(x.keys()),'ok',x.get('ok'),'meta',x.get('meta'))
    print(' story keys == contract:',sorted(st.keys())==sorted(F),'| missing',[f for f in F if f not in st],'| extra',[k for k in st if k not in F])
    print(' empty fields',[f for f in F if not str(st.get(f,'')).strip()])
    allt=' '.join(str(st.get(f,'')) for f in F); print(' cyr share',cyr(allt),'| words',{f:len(str(st.get(f,'')).split()) for f in ['part1','part2','part3','part4']})
    print(' headline:',str(st.get('headline'))[:150])
