import sys,json,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax
from llm import LLM,text
P=json.load(open('/home/user/ops/lunax3_prompts.json'))
RAW=json.load(open('/home/user/ops/lunax3_raw.json'))
EDITOR="Ты литературный редактор-корректор логики. Тебе дают готовую историю из четырёх частей (JSON) и правила, по которым она написана. Найди и исправь логические дыры, НЕ меняя стиль, голос, сюжет, имена, язык и объём.\n\nПроверь как следователь:\n- хронология: даты, сроки, возраст героев, сколько прошло времени, что когда стало известно;\n- где физически находится каждый герой в каждой сцене, особенно ребёнок или младенец, и кто с ним;\n- что умеет ребёнок в своём возрасте;\n- откуда герой знает то, что говорит;\n- документы, деньги, суды, банки, медицина работают правдоподобно (без «незаверенная копия даёт право забрать квартиру», «умерший человек что-то сделал после смерти»);\n- ни одна угроза, предмет или сюжетная линия не исчезает без следа и не противоречит сама себе;\n- заголовок соответствует сюжету и не раскрывает развязку.\n\nКак править: минимально, точечно — заменить деталь, дату, добавить одну-две фразы объяснения через действие или реплику. Не переписывай удачные места, не сокращай текст, не добавляй мораль. Все поля пиши строго на том же языке, что и черновик. Верни тот же JSON целиком.\n\n=== ПРАВИЛА ИСТОРИИ ===\n"
res={}
def go(L,lang,i):
    d=text(RAW[f'{lang}|5.6#{i}'])
    r=L.call(lunax.body('gpt-5.6-luna',EDITOR+P[lang]['system'],'ИСХОДНИК:\n'+P[lang]['user']+'\n\nЧЕРНОВИК (JSON):\n'+d,lunax.SCHEMA))
    res[f'{lang}|5.6L#{i}']=r
if __name__=='__main__':
    with LLM() as L:
        th=[threading.Thread(target=go,args=(L,lang,i)) for lang in P for i in (1,2)]
        [t.start() for t in th]; [t.join() for t in th]
    RAW.update(res); json.dump(RAW,open('/home/user/ops/lunax3_raw.json','w'),ensure_ascii=False)
    for k in sorted(res):
        t=text(res[k]); u=res[k].get('usage',{})
        print(k,res[k].get('_t'),res[k].get('status'), sum(len(json.loads(t)[p].split()) for p in ['part1','part2','part3','part4']) if t else 'ERR', u.get('input_tokens'),u.get('output_tokens'))
