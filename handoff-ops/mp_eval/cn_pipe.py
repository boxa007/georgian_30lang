"""Тот же многопромптовый конвейер (промпты из таблицы 978), но модели через OpenRouter. Только текст, без публикации.
python3 cn_pipe.py <метка> <модель openrouter> <id,id,...>"""
import sys,json,re,time,threading,random
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/mp_eval')
from orllm_pf import OR,text
from br_write import br_call
import mp_eval as M
label,model,ids=sys.argv[1],sys.argv[2],[int(x) for x in sys.argv[3].split(',')]
PRICE={'deepseek/deepseek-v4-flash':(0.09,0.18),'qwen/qwen3.7-flash':(0.03,0.13),'z-ai/glm-5.3-flash':(0.074,0.24)}.get(model,(0.1,0.5))
r=br_call('GET','rows/table/978/?user_field_names=true&size=200'); rows=r['body']['results'] if 'body' in r else r['results']
P={};RULES=''
for x in rows:
    st=str(x['step']).strip()
    if str(x.get('active','1')).strip().lower() in ('0','false','нет','no','off','выкл'): continue
    if st.upper()=='RULES': RULES=x['prompt']
    else: P[st]=x['prompt']
LAB='русский'; RULES=RULES.replace('{{ЯЗЫК}}',LAB)
def J(s):
    t=str(s or '').strip(); t=re.sub(r'^```(?:json)?\s*','',t); t=re.sub(r'```\s*$','',t); a=t.find('{')
    d=0;q=False;e=False
    for i in range(a,len(t)):
        c=t[i]
        if q:
            if e: e=False
            elif c=='\\': e=True
            elif c=='"': q=False
            continue
        if c=='"': q=True
        elif c=='{': d+=1
        elif c=='}':
            d-=1
            if d==0: return json.loads(re.sub(r'[\x00-\x08\x0b-\x1f]',' ',t[a:i+1]),strict=False)
    raise ValueError('no json')
def clean(t): return re.sub(r'\n{3,}','\n\n',re.sub(r'\*\*','',re.sub(r'(?m)^\s*(ЧАСТЬ|Часть)\s*\d+\s*[:.\-—]?\s*$','',str(t or'')))).strip()
def cyr(t):
    L=re.findall(r'[^\W\d_]',t); return sum(1 for c in L if re.match(r'[а-яё]',c.lower()))/max(1,len(L))
def fill(tpl,c,n=0):
    pl=''
    if c.get('osn') and n: p=c['osn']['parts'][n-1]; pl='События: %s\nОбрыв части (на чём заканчивается): %s'%(p.get('events'),p.get('cliff'))
    m={'ПРАВИЛА':RULES,'ЯЗЫК':LAB,'ИСХОДНИК':c['src'],'ОСНОВА':json.dumps(c.get('osn'),ensure_ascii=False) if c.get('osn') else '','ЗАГОЛОВОК':c.get('title',''),'ПЛАН_ЧАСТИ':pl,'ЗАМЕЧАНИЯ':c.get('qc','замечаний нет'),'СИД_КАТЕГОРИЯ':'neutral','СИД_ТЕКСТ':'Продолжение — в первом комментарии. 👇'}
    for i in (1,2,3,4): m['ЧАСТЬ%d'%i]=c.get('p%d'%i,'')
    for i in (1,2,3): m['КОНЕЦ_ЧАСТИ%d'%i]=c.get('p%d'%i,'')[-900:]
    for k,v in m.items(): tpl=tpl.replace('{{'+k+'}}',str(v))
    return tpl
def run(L,rid,out):
    c={'src':str(M.SRC[rid].get('text-orig'))[:14000],'u':[0,0]}; t0=time.time()
    def ai(step,n=0):
        pr=fill(P[step],c,n); print(rid,'step',step,round(time.time()-t0),flush=True)
        for att in range(3):
            res=L.call({'model':model,'max_tokens':24000,'messages':[{'role':'user','content':pr}]})
            tx=text(res)
            if tx: u=res.get('usage',{}); c['u'][0]+=u.get('prompt_tokens',0); c['u'][1]+=u.get('completion_tokens',0); return tx
        raise RuntimeError('нет ответа '+step+' '+str(res)[:200])
    try:
        c['osn']=J(ai('00')); assert len(c['osn']['parts'])==4
        o=J(ai('01')); c['title']=str(o.get('best') or o['variants'][0]).strip()
        c['p1']=clean(ai('02',1))
        o=J(ai('03')); t=clean(o['text']); c['p1']=t if len(t)>=.85*len(c['p1']) and cyr(t)>.9 else c['p1']
        c['p2']=clean(ai('05',2))
        o=J(ai('06')); t=clean(o['text']); c['p2']=t if len(t)>=.85*len(c['p2']) and cyr(t)>.9 else c['p2']
        c['p3']=clean(ai('10',3))
        o=J(ai('11')); t=clean(o['text']); c['p3']=t if len(t)>=.85*len(c['p3']) and cyr(t)>.9 else c['p3']; c['teaser']=o.get('teaser','')
        c['p4']=clean(ai('12',4))
        try:
            o=J(ai('14')); c['qc']='\n'.join(str(i.get('note')) for i in o.get('issues',[])) or 'замечаний нет'
            o=J(ai('15'))
            for ch in o.get('changes',[])[:3]:
                n=int(ch['part']); t=clean(ch['text']); old=c['p%d'%n]
                if .5<=len(t)/len(old)<=1.3 and re.sub(r'\s+',' ',t)[:160]==re.sub(r'\s+',' ',old)[:160] and cyr(t)>.9 and (n==4 or t.rstrip().endswith('…')): c['p%d'%n]=t
        except Exception as e: pass
        for i in (1,2,3,4): assert len(c['p%d'%i])>1500,'короткая часть %d'%i
        out[rid]={'ok':True,'story':{'headline':c['title'],'part1':c['p1'],'part2':c['p2'],'part3':c['p3'],'part4':c['p4'],'final_lead':c.get('teaser',''),'final_title':'','cta_part1':''},'meta':{'cost_usd':round((c['u'][0]*PRICE[0]+c['u'][1]*PRICE[1])/1e6,4),'in':c['u'][0],'out':c['u'][1]},'_wall':round(time.time()-t0,1)}
    except Exception as e: out[rid]={'ok':False,'meta':{'error':str(e)[:300]},'_wall':round(time.time()-t0,1)}
out={}
with OR() as L:
    th=[threading.Thread(target=run,args=(L,i,out)) for i in ids]; [t.start() for t in th]; [t.join() for t in th]
json.dump({str(k):v for k,v in out.items()},open(M.S+f'iter_{label}.json','w'),ensure_ascii=False)
for k,v in sorted(out.items()): print(k,v['ok'],v['_wall'],v['meta'])
