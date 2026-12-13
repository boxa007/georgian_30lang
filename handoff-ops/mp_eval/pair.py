"""Парное слепое сравнение: старая схема (text.luna6 одним промптом) против новой многопромптовой. Судья — gpt-6-luna, порядок перемешан, 2 прогона на историю."""
import sys,json,random,threading
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/mp_eval')
from llm import LLM,text
import mp_eval as M
OLD=json.load(open(M.S+(sys.argv[2] if len(sys.argv)>2 else 'iter_old.json'))); NEW=json.load(open(M.S+sys.argv[1]))
SYS=("Ты строгий редактор вирусных историй для Facebook (воронка: пост → комментарий → сайт, часть 3 → часть 4). Тебе даны ОРИГИНАЛ и две готовые статьи A и B из 4 частей. Выбери, какая лучше РАБОТАЕТ НА ВОРОНКУ, по чек-листу: "
"заголовок сохраняет триггер оригинала и вирусен без шаблонных реакций; конец части 1 заставляет открыть комментарий; часть 2 даёт новый более сильный вопрос; часть 3 не раскрывает тайну и обрывается на кульминации; часть 4 отвечает и закрывает; логика без «удобных улик»; нет повторов и воды; естественные диалоги. "
"По каждой группе выбери A, B или tie и дай одну короткую причину с цитатой. Затем общий winner (A или B, ничьей нет) и confidence 1–5.")
SCH={'type':'object','additionalProperties':False,'properties':{'groups':{'type':'array','items':{'type':'object','additionalProperties':False,'properties':{'name':{'type':'string'},'win':{'type':'string'},'why':{'type':'string'}},'required':['name','win','why']}},'winner':{'type':'string'},'confidence':{'type':'integer'},'summary':{'type':'string'}},'required':['groups','winner','confidence','summary']}
GROUPS="заголовок; часть 1 и обрыв; часть 2; часть 3 и обрыв; часть 4 и финал; логика и сюжет; естественность и отсутствие повторов"
res={}
def one(L,rid,seed):
    st={'old':OLD[rid]['story'],'new':NEW[rid]['story']}; keys=['old','new']; random.Random(seed).shuffle(keys); lab={k:'AB'[i] for i,k in enumerate(keys)}
    src=str(M.SRC[int(rid)].get('text-orig') or '')[:6000]
    u=f"ОРИГИНАЛ:\n{src}\n\nГруппы для оценки: {GROUPS}\n"+''.join(f"\n######## СТАТЬЯ {lab[k]} ########\nЗАГОЛОВОК: {st[k]['headline']}\n\nЧАСТЬ 1:\n{st[k]['part1']}\n\nЧАСТЬ 2:\n{st[k]['part2']}\n\nЧАСТЬ 3:\n{st[k]['part3']}\n\nЧАСТЬ 4:\n{st[k]['part4']}" for k in keys)
    r=L.call({'model':'gpt-6-luna','reasoning':{'effort':'medium'},'max_output_tokens':12000,'input':[{'role':'system','content':SYS},{'role':'user','content':u}],'text':{'format':{'type':'json_schema','name':'j','strict':True,'schema':SCH}},'store':False})
    res[(rid,seed)]=(lab,json.loads(text(r)))
ids=[k for k in NEW if NEW[k].get('ok') and OLD.get(k,{}).get('ok')]
with LLM() as L:
    th=[threading.Thread(target=one,args=(L,k,s)) for k in ids for s in (1,2)]; [t.start() for t in th]; [t.join() for t in th]
inv=lambda lab,x:{v:k for k,v in lab.items()}.get(x.strip()[:1].upper(),'tie')
tot={'new':0,'old':0}; gw={}
for rid in sorted(ids):
    w=[]
    for s in (1,2):
        lab,j=res[(rid,s)]; win=inv(lab,j['winner']); w.append(win); tot[win]=tot.get(win,0)+1
        for g in j['groups']: gw.setdefault(g['name'][:22],{'new':0,'old':0,'tie':0})[inv(lab,g['win']) if g['win'].strip()[:1].upper() in 'AB' else 'tie']+=1
    print(rid,'победитель:',w,'| '+res[(rid,1)][1]['summary'][:170])
print('\nПО ИСТОРИЯМ (2 прогона на историю): новая',tot['new'],'старая',tot['old'],'из',2*len(ids))
print('ПО ГРУППАМ:'); [print(' ',k,v) for k,v in gw.items()]
json.dump({f'{k[0]}_{k[1]}':v for k,v in res.items()},open(M.S+'pair_'+sys.argv[1],'w'),ensure_ascii=False)
