import sys,json,re,time,threading
sys.path.insert(0,'/home/user/ops')
import br_write
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
AS=open(D+'prompt_v26_audit_system.txt',encoding='utf-8').read(); PS=open(D+'prompt_v25_plan_system.txt',encoding='utf-8').read(); WS=open(D+'prompt_v24_write_system.txt',encoding='utf-8').read(); ES=open(D+'prompt_v24_edit_system.txt',encoding='utf-8').read()
HP=br_write.br_call('GET','rows/table/980/203/?user_field_names=true')['body']['prompt']
RULES=br_write.br_call('GET','rows/table/980/201/?user_field_names=true')['body']['prompt']
IDS=(5242,5379)
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in IDS}
PR=open(D+'prompt_v27_proof_system.txt',encoding='utf-8').read()
BAD=re.compile(r'[A-Za-z]|[іїєґІЇЄҐ]')
def cost(u): return ((u.get('input_tokens',0)*0.1)+(u.get('output_tokens',0)*0.5))/1e6
def call(L,sysmsg,user,eff,mx=30000):
    m=[{'role':'system','content':sysmsg}] if sysmsg else []
    r=L.call({'model':'gpt-6-luna','max_output_tokens':mx,'reasoning':{'effort':eff},'input':m+[{'role':'user','content':user}],'store':False})
    return (text(r) or '').strip(),cost(r.get('usage',{}))
def norm(t):
    t=re.sub(r'[ \t]*=== ЧАСТЬ (\d) ===[ \t]*',r'\n\n=== ЧАСТЬ \1 ===\n\n',t)
    return re.sub(r'\n{3,}','\n\n',t).strip()

NAMES=[('Миколу','Николая'),('Миколы','Николая'),('Миколе','Николаю'),('Миколой','Николаем'),('Микола','Николай'),('Олену','Елену'),('Олены','Елены'),('Олене','Елене'),('Оленой','Еленой'),('Оленою','Еленой'),('Олена','Елена'),('Остапа','Степана'),('Остап','Степан'),('Богдана','Богдана')]
def post(t):
    t=re.sub(r'^\s*===(?!\s*ЧАСТЬ)[^=\n]*===\s*$','',t,flags=re.M)
    for a,b in NAMES: t=re.sub(r'\b'+a+r'\b',b,t)
    return norm(t)
def fix_lang(L,t):
    """rewrite sentences with latin/ukrainian letters; returns text,cost,n_fixed"""
    tot=0;n=0
    for _ in range(2):
        sents=[s for s in re.split(r'(?<=[.!?…»])\s+|\n+',t) if BAD.search(s) and not s.startswith('===')]
        if not sents: break
        n+=len(sents)
        out,c=call(L,None,'Перепиши каждое предложение полностью по-русски: латинские буквы и названия брендов запиши кириллицей (Мерседес), украинские слова и буквы і, ї, є, ґ замени русскими, смысл и порядок слов сохрани. Верни JSON-массив строк той же длины и в том же порядке, без пояснений.\n'+json.dumps(sents,ensure_ascii=False),'low',6000); tot+=c
        try: fixed=json.loads(re.search(r'\[.*\]',out,re.S).group(0))
        except Exception: break
        if len(fixed)!=len(sents): break
        for a,b in zip(sents,fixed): t=t.replace(a,b)
    return t,tot,n

def proof(L,head,story):
    r=L.call({'model':'gpt-6-luna','max_output_tokens':20000,'reasoning':{'effort':'medium'},'input':[{'role':'system','content':PR},{'role':'user','content':'ЗАГОЛОВОК: '+head+'\n\nТЕКСТ:\n'+story}],'store':False})
    c=cost(r.get('usage',{})); t=text(r) or ''
    try: j=json.loads(re.search(r'\{.*\}',t,re.S).group(0))
    except Exception: return head,story,0,c
    n=0
    for p in j.get('patches',[]):
        o=p.get('old','');nw=p.get('new','')
        if o and nw and story.count(o)==1 and o!=nw and not BAD.search(nw): story=story.replace(o,nw); n+=1
    h=j.get('headline') or head
    if BAD.search(h): h=head
    return h,story,n,c
FP=re.compile(r'\b(я|мне|меня|мной|мною|мы|нас|нам|нами|мой|моя|моё|мои|моего|моей|моих|моим)\b',re.I)
def narr(p): return '\n'.join(l for l in p.split('\n') if l.strip() and not l.strip().startswith('—'))
def fp_rate(p):
    n=narr(p); return len(FP.findall(n))*1000/max(1,len(n))
PERS='Перепиши этот фрагмент истории от первого лица (рассказчица говорит «я»), если он написан от третьего. Рассказчица: %s. Меняй только лицо и согласование (я, мне, меня, мой, глаголы и прошедшее время женского рода); сюжет, события, реплики других людей, порядок, абзацы и длину сохрани без сокращений. Если рассказчица в тексте названа по имени, в повествовании замени имя на «я» (в репликах других людей имя остаётся). Верни только текст фрагмента, без пояснений.\n\nФРАГМЕНТ:\n'
def fix_person(L,story,name):
    parts=re.split(r'(=== ЧАСТЬ \d ===)',story)
    idx=[i for i in range(2,len(parts),2)]
    out={}
    def one(i):
        r=L.call({'model':'gpt-6-luna','max_output_tokens':12000,'reasoning':{'effort':'low'},'input':[{'role':'user','content':PERS%name+parts[i].strip()}],'store':False})
        t=(text(r) or '').strip()
        out[i]=t if len(t)>0.7*len(parts[i]) else parts[i]
    th=[threading.Thread(target=one,args=(i,)) for i in idx]; [x.start() for x in th]; [x.join() for x in th]
    for i in idx: parts[i]='\n\n'+out[i]+'\n\n'
    return re.sub(r'\n{3,}','\n\n',''.join(parts)).strip()

def narrator(plan):
    m=re.search(r'РАССКАЗЧИК[^\n]*\n+[^\n]*?\*\*([А-ЯЁ][а-яё]+)',plan)
    return m.group(1) if m else 'главная героиня'
def run(L,did):
    t=time.time(); tot=0
    plan=''
    for eff,mx in (('high',40000),('high',40000),('medium',30000)):
        tx,c=call(L,PS,'ДОНОР:\n'+src[did],eff,mx); tot+=c
        m=re.search(r'<plan>(.*?)</plan>',tx,re.S); plan=(m.group(1) if m else tx).strip()
        if len(plan)>3000: break
    if len(plan)<=3000: print(did,'PLAN FAILED',flush=True); return
    open(D+f'plan31_{did}.txt','w',encoding='utf-8').write(plan)
    ax,c=call(L,AS,'ДОНОР:\n'+src[did]+'\n\nПЛАН:\n'+plan,'high'); tot+=c
    am=re.search(r'<audit>(.*?)</audit>',ax,re.S); mm=re.search(r'<plan>(.*?)</plan>',ax,re.S)
    open(D+f'audit31_{did}.txt','w',encoding='utf-8').write((am.group(1).strip() if am else 'НЕТ АУДИТА'))
    if mm and len(mm.group(1))>3000: plan=mm.group(1).strip()
    open(D+f'plan31b_{did}.txt','w',encoding='utf-8').write(plan)
    dr,c=call(L,WS,'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src[did]+'\n\nНапиши четыре части по плану. Каждая часть 3 700–4 300 знаков (минимум 3 600), часть 4 не короче остальных.','medium'); tot+=c
    st,c=call(L,ES,'ПЛАН:\n'+plan+'\n\nДОНОР:\n'+src[did]+'\n\nЧЕРНОВИК:\n'+dr,'medium'); tot+=c
    st=post(st); bad0=len(BAD.findall(st))
    st,c,nf=fix_lang(L,st); tot+=c; st=post(st)
    hp=HP.replace('{{ПРАВИЛА}}',RULES).replace('{{ОСНОВА}}',plan+'\n\n'+st).replace('{{ИСХОДНИК}}',src[did]).replace('{{ЯЗЫК}}','русский')+'\n\nЗаголовок должен точно соответствовать тексту истории: не упоминай того, чего в частях 1–2 нет. Заголовок только по-русски, кириллицей, имена русские, без латиницы и украинских букв.'
    h,c=call(L,None,hp,'low',8000); tot+=c
    try: head=json.loads(re.search(r'\{.*\}',h,re.S).group(0))['best']
    except Exception: head='ОШИБКА: '+h[:200]
    head=post(head); hb=bool(BAD.search(head))
    if hb:
        fx,c,_=fix_lang(L,head); tot+=c; head=fx
    head,st,npatch,c=proof(L,head,st); tot+=c; st=post(st)
    pr=[fp_rate(x) for x in re.split(r'=== ЧАСТЬ \d ===',st)[1:]]
    if sum(pr)/len(pr)<2.0: st=post(fix_person(L,st,narrator(plan))); head=head
    open(D+f'final31_{did}.txt','w',encoding='utf-8').write(head+'\n\n'+st)
    parts=re.split(r'=== ЧАСТЬ \d ===',st)
    print(did,round(time.time()-t),'s $%.4f'%tot,[len(p) for p in parts],'markers',len(re.findall(r'^=== ЧАСТЬ \d ===$',st,re.M)),'bad_before',bad0,'bad_after',len(BAD.findall(st)),'patches',npatch,'head_bad',hb,'->',bool(BAD.search(head)),'|',head,flush=True)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,d)) for d in IDS]
    [x.start() for x in th]; [x.join() for x in th]
