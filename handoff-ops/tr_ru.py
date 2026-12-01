import sys,json,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
from llm import LLM,text
d=json.load(open('/home/user/ops/luna6_dry_raw.json'))
F=['headline','part1','part2','part3','part4','final_title','final_lead','final_quote']
SCH={'type':'object','properties':{k:{'type':'string'} for k in F},'required':F,'additionalProperties':False}
out={}
def go(L,i):
    x=d['res'][i]; src={k:x[k] for k in F}
    r=L.call({'model':'gpt-5.6-luna','max_output_tokens':16000,'store':False,'input':[{'role':'system','content':'Переведи все поля JSON на русский язык точно и близко к тексту, сохраняя абзацы (переносы строк), диалоги, стиль и смысл. Ничего не улучшай, не сокращай и не добавляй — это перевод для проверки качества оригинала. Имена передай по-русски.'},{'role':'user','content':json.dumps(src,ensure_ascii=False)}],'text':{'format':{'type':'json_schema','name':'tr','strict':True,'schema':SCH}}})
    out[i]=json.loads(text(r))
with LLM() as L:
    th=[threading.Thread(target=go,args=(L,i)) for i in (1,2)]; [t.start() for t in th]; [t.join() for t in th]
N={0:'Русская (оригинал)',1:'Грузинская — перевод на русский',2:'Венгерская — перевод на русский'}
md=['# 3 истории новой связки — на русском\n\n_Грузинская и венгерская — перевод (gpt-5.6-luna) для оценки качества; публикуются они на своём языке._\n']
for i in (0,1,2):
    x=out.get(i) or {k:d['res'][i][k] for k in F}
    w=sum(len(d['res'][i][p].split()) for p in ['part1','part2','part3','part4'])
    md.append(f"\n\n---\n\n## {N[i]} ({w} слов в оригинале)\n\n**Заголовок:** {x['headline']}\n")
    for p,t in [('part1','ЧАСТЬ 1 — пост'),('part2','ЧАСТЬ 2 — первый комментарий'),('part3','ЧАСТЬ 3 — сайт'),('part4','ЧАСТЬ 4 — финал')]:
        md.append(f"\n### {t}\n\n"+x[p].replace('\n','\n\n')+"\n")
    md.append(f"\n### Блок перехода на финал\n\n{x['final_title']}\n\n{x['final_lead']}\n\n{x['final_quote']}\n")
open('/home/user/ops/luna6_3stories_ru.md','w').write(''.join(md))
json.dump(out,open('/home/user/ops/luna6_3stories_ru.json','w'),ensure_ascii=False)
for i in (1,2): print(i, out[i]['headline'])
