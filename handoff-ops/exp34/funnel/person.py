import sys,re,json,threading
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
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
if __name__=='__main__':
    t=open('final31_5242.txt',encoding='utf-8').read()
    head,story=t.split('\n\n',1)
    with LLM() as L: s2=fix_person(L,story,'Лариса')
    ps=re.split(r'=== ЧАСТЬ \d ===',s2)[1:]
    print([round(fp_rate(p),1) for p in ps],[len(p) for p in ps])
    open('final32_5242.txt','w',encoding='utf-8').write(head+'\n\n'+s2)
