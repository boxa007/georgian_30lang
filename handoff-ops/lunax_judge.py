import sys,json,random,threading
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
res=json.load(open('/home/user/ops/lunax_raw.json'))
stories={k:json.loads(text(v)) for k,v in res.items()}
SYS="Ты строгий редактор крупнейшего паблика вирусных историй в Facebook. Оцени истории — это разные версии одного сюжета. Читатель — массовая аудитория Facebook, 35–65 лет. Оценивай по 1–10: hook (первые строки и заголовок цепляют), tension (напряжение не падает, хочется читать дальше), show (сцены и диалоги вместо объяснений), twists (неожиданные, но логичные повороты), ending (сильный, уникальный для этой истории финал и последняя строка), language (живой естественный русский, без канцелярита и ляпов), logic (нет противоречий и абсурда). overall — общее впечатление, а не среднее. Дай 1 фразу главного плюса и 1 фразу главного минуса. Будь различающим: не ставь всем одинаково."
props={c:{'type':'integer'} for c in ['hook','tension','show','twists','ending','language','logic','overall']}
props.update({'plus':{'type':'string'},'minus':{'type':'string'},'label':{'type':'string'}})
SCH={'type':'object','properties':{'scores':{'type':'array','items':{'type':'object','properties':props,'required':list(props),'additionalProperties':False}},'best':{'type':'string'}},'required':['scores','best'],'additionalProperties':False}
def run(L,seed,out):
    keys=sorted(stories); random.Random(seed).shuffle(keys); lab={k:chr(65+i) for i,k in enumerate(keys)}
    u=''.join(f"\n\n######## ИСТОРИЯ {lab[k]} ########\nЗАГОЛОВОК: {stories[k]['headline']}\n\nЧАСТЬ 1:\n{stories[k]['part1']}\n\nЧАСТЬ 2:\n{stories[k]['part2']}\n\nЧАСТЬ 3:\n{stories[k]['part3']}\n\nЧАСТЬ 4:\n{stories[k]['part4']}" for k in keys)
    r=L.call({'model':'gpt-6.1-terra','max_output_tokens':20000,'input':[{'role':'system','content':SYS},{'role':'user','content':u}],'text':{'format':{'type':'json_schema','name':'j','strict':True,'schema':SCH}},'store':False})
    out[seed]={'lab':lab,'r':r}
if __name__=='__main__':
    out={}
    with LLM() as L:
        th=[threading.Thread(target=run,args=(L,s,out)) for s in (11,22)]; [t.start() for t in th]; [t.join() for t in th]
    json.dump(out,open('/home/user/ops/lunax_judge.json','w'),ensure_ascii=False)
    agg={}
    for s,o in out.items():
        t=text(o['r'])
        if not t: print('ERR',str(o['r'])[:400]); continue
        inv={v:k for k,v in o['lab'].items()}; j=json.loads(t); u=o['r']['usage']; print('judge',s,o['r']['_t'],'с tokens',u['input_tokens'],u['output_tokens'],'best',inv.get(j['best'].strip()[:1],j['best']))
        for sc in j['scores']:
            k=inv[sc['label'].strip()[-1]]; agg.setdefault(k,[]).append(sc)
    C=['hook','tension','show','twists','ending','language','logic','overall']
    print('вариант   '+' '.join(f'{c[:6]:>7}' for c in C))
    for k in sorted(agg,key=lambda k:-sum(x['overall'] for x in agg[k])):
        print(f'{k:8} '+' '.join(f"{sum(x[c] for x in agg[k])/len(agg[k]):7.1f}" for c in C))
    for k in sorted(agg):
        for x in agg[k]: print(k,'+',x['plus'][:150],'| -',x['minus'][:150])
