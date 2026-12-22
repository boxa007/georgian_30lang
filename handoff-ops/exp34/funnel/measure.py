import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
RD=lambda f:open(D+f,encoding='utf-8').read()
P_BASE=RD('prompt_v25_plan_system.txt'); P_AUD=RD('prompt_v26_audit_system.txt'); P_SELF=RD('prompt_v28_plan_system.txt')
WS=RD('prompt_v24_write_system.txt'); ES=RD('prompt_v24_edit_system.txt'); PR=RD('prompt_v27_proof_system.txt')
HP=br_write.br_call('GET','rows/table/980/203/?user_field_names=true')['body']['prompt']
RULES=br_write.br_call('GET','rows/table/980/201/?user_field_names=true')['body']['prompt']
IDS=(5346,5518,5379)
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in IDS}
BAD=re.compile(r'[A-Za-z]|[іїєґІЇЄҐ]')
def cost(u): return ((u.get('input_tokens',0)*0.1)+(u.get('output_tokens',0)*0.5))/1e6
def norm(t):
    t=re.sub(r'[ \t]*=== ЧАСТЬ (\d) ===[ \t]*',r'\n\n=== ЧАСТЬ \1 ===\n\n',t); return re.sub(r'\n{3,}','\n\n',t).strip()
NAMES=[('Миколу','Николая'),('Миколы','Николая'),('Миколе','Николаю'),('Миколой','Николаем'),('Микола','Николай'),('Олену','Елену'),('Олены','Елены'),('Олене','Елене'),('Оленой','Еленой'),('Олена','Елена')]
def post(t):
    t=re.sub(r'^\s*===(?!\s*ЧАСТЬ)[^=\n]*===\s*$','',t,flags=re.M)
    for a,b in NAMES: t=re.sub(r'\b'+a+r'\b',b,t)
    return norm(t)
def run(L,did,var,log):
    T=[]
    def call(step,sysmsg,user,eff,mx=30000):
        t0=time.time(); m=[{'role':'system','content':sysmsg}] if sysmsg else []
        r=L.call({'model':'gpt-6-luna','max_output_tokens':mx,'reasoning':{'effort':eff},'input':m+[{'role':'user','content':user}],'store':False})
        c=cost(r.get('usage',{})); T.append((step,round(time.time()-t0),c,r.get('usage',{}).get('output_tokens'))); return (text(r) or '').strip()
    t00=time.time()
    ps=P_BASE if var=='A' else P_SELF; eff='high' if var in 'AB' else 'medium'
    plan=''
    for e,mx in ((eff,40000),(eff,40000),('medium',30000)):
        tx=call('plan',ps,'ДОНОР:\n'+src[did],e,mx); m=re.search(r'<plan>(.*?)</plan>',tx,re.S); plan=(m.group(1) if m else tx).strip()
        if len(plan)>3000: break
    if var=='A':
        ax=call('audit',P_AUD,'ДОНОР:\n'+src[did]+'\n\nПЛАН:\n'+plan,'high'); mm=re.search(r'<plan>(.*?)</plan>',ax,re.S)
        if mm and len(mm.group(1))>3000: plan=mm.group(1).strip()
    open(D+f'plan40{var}_{did}.txt','w',encoding='utf-8').write(plan)
    dr=call('write',WS,'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src[did]+'\n\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.','medium')
    st=call('edit',ES,'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src[did]+'\n\nЧЕРНОВИК:\n'+dr,'medium'); st=post(st)
    hp=HP.replace('{{ПРАВИЛА}}',RULES).replace('{{ОСНОВА}}',plan+'\n\n'+st).replace('{{ИСХОДНИК}}',src[did]).replace('{{ЯЗЫК}}','русский')+'\n\nЗаголовок должен точно соответствовать тексту истории. Только по-русски, имена русские.'
    h=call('headline',None,hp,'low',8000)
    try: head=json.loads(re.search(r'\{.*\}',h,re.S).group(0))['best']
    except Exception: head='ОШИБКА'
    pj=call('proof',PR,'ЗАГОЛОВОК: '+head+'\n\nТЕКСТ:\n'+st,'medium',20000)
    try:
        j=json.loads(re.search(r'\{.*\}',pj,re.S).group(0))
        for p in j.get('patches',[]):
            o,n=p.get('old',''),p.get('new','')
            if o and n and st.count(o)==1 and o!=n and not BAD.search(n): st=st.replace(o,n)
        head=j.get('headline') or head
    except Exception: pass
    st=post(st)
    open(D+f'final40{var}_{did}.txt','w',encoding='utf-8').write(head+'\n\n'+st)
    tot=sum(x[2] for x in T); wall=round(time.time()-t00)
    log.append((var,did,wall,round(tot,4),[len(p) for p in re.split(r'=== ЧАСТЬ \d ===',st)[1:]],len(BAD.findall(st)),T))
log=[]
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,d,v,log)) for v in 'ABC' for d in IDS]
    [x.start() for x in th]; [x.join() for x in th]
for r in sorted(log): print(r[0],r[1],'wall',r[2],'s $',r[3],r[4],'bad',r[5]); print('    ',' | '.join(f'{s}:{t}s ${c:.4f} ({o}tok)' for s,t,c,o in r[6]))
