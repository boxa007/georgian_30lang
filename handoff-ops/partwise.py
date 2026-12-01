# Partwise pipeline: bible+plan (1 call) -> part1..4 each with bible, state, tail of previous part, voice sample (4 calls) -> canon check by 6-luna with point patches (1 call).
import sys,json,re,threading,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import luna6_prompts as LP, lunax
from llm import LLM, text as ltext
import dsdirect as DD
PRS=DD.PRS
VOICE=LP.CRAFT3.split('ГОЛОС —')[1].split('ПЛОХО → ХОРОШО:')[0]
BIBLE_SYS="""Ты шоураннер. По ИСХОДНИКУ составь БИБЛИЮ и ПЛАН истории для Facebook из 4 частей (part1 — пост, part2 — первый комментарий, part3 — сайт, part4 — финал), рассказ от первого лица. Действие в России: русские имена (с отчествами, где уместно), российские города, учреждения, рубли. Неправдоподобное в исходнике (служебные вертолёты, звания как суперсила, мгновенные решения властей, многоплодные беременности, совпадения) замени бытовым, сохранив стержень (родство, конфликт, тайну).
Верни JSON:
{"canon": {"characters": [{"name":"...","role":"...","age":N,"speech":"одна черта речи","knows":"что знает о тайне"}], "places": ["..."], "numbers": {"название суммы/срока": "значение"}, "timeline": ["события по годам и дням, включая все годы тайны и чем объяснялись отлучки"]},
 "secret": "что на самом деле", "price": "цена тайны — сумма/здоровье/чужая судьба", "shame": "почему молчал — стыдно и конкретно", "false_version": "что подозревает рассказчик",
 "clues": [{"clue":"деталь","planted_in":"part1|part2","explained_in":"part3"}],
 "parts": [{"part":"part1","goal":"...","conflict":"...","scenes":[{"where":"...","when":"...","who_present":["..."],"beats":["..."]}],"new_fact":"...","cliffhanger":"последняя строка части — новый факт или поступок","state_end":"кто где, что знает рассказчик"}, ... для part2, part3, part4 (part4: одна сцена, одно новое событие и физический поступок рассказчика, без переговоров и морали, последняя строка — образ или чужая реплика)]}
Правила: правда только в part3; part2 делает ложную версию хуже новой уликой; каждая улика объясняется; никто не говорит из другой комнаты; сроки и суммы сходятся между собой."""
PART_SYS="""Ты пишешь ОДНУ часть вирусной истории для Facebook — живую прозу от первого лица на русском, которую дочитывают до конца.
Пиши строго по ПЛАНУ ЧАСТИ и КАНОНУ: те же имена, возрасты, суммы, сроки, места; в сцене говорят только те, кто в ней находится. Не вводи новых людей, предметов и фактов. Не раскрывай то, что по плану раскрывается позже. Не повторяй то, что уже было в ПРЕДЫДУЩИХ ЧАСТЯХ (краткое содержание дано).
ГОЛОС —"""+VOICE+"""
5 правил: 1) сцена в реальном времени, прямая речь, без пересказа косвенной речью; 2) чувства — через предмет и действие, никаких «я поняла, что…», «внутри всё сжалось», афоризмов и морали; 3) каждая реплика короткая и с подтекстом; 4) часть кончается дословно строкой-крючком из плана (в part4 — последней строкой из плана); 5) без markdown и списков, абзацы через пустую строку.
Объём: part1–3 — 450–600 слов, part4 — 650–850 слов (для part2 не длиннее 3300 знаков).
Верни JSON: {"text": "...", "summary": "3–5 строк: что произошло, кто где в конце, что рассказчик теперь знает, какие числа названы"}"""
CHECK_SYS="""Ты корректор непрерывности. Даны КАНОН (имена, возрасты, суммы, сроки, места, хронология) и история из 4 частей с номерами абзацев [N.M]. Найди ТОЛЬКО фактические ошибки: расхождение с каноном (имя, возраст, сумма, срок); человек говорит или действует не там, где находится; реплика отдана не тому; рассказчик знает то, чего ещё не мог знать; одна вещь в двух состояниях; противоречие между частями; иностранное имя или реалия вне России. Стиль, голос и сюжет не трогай. Для каждой ошибки дай минимальную замену абзаца (тем же голосом, на русском).
Верни JSON: {"issues":["..."],"ops":[{"id":"3.12","text":"новый текст абзаца"}]}. Если ошибок нет — "ops":[]."""
def ds_call(system,user,model=DD.DSP,maxt=16000):
    r=DD.call(model,system,user,maxt); return DD.pj(r), DD.cost(r)
res={}
def run(rid,writer,key):
    try:
        pr=PRS[rid]; cost=0
        with LLM() as L:
            def oai(model,system,user,schema=None,maxt=16000):
                b={'model':model,'max_output_tokens':maxt,'store':False,'input':[{'role':'system','content':system},{'role':'user','content':user}],'text':{'format':{'type':'json_object'}}}
                r=L.call(b); u=r.get('usage',{}); pi,po={'gpt-6-luna':(0.1,0.5)}[model]
                return DD.pj({'choices':[{'message':{'content':ltext(r)}}]}), u.get('input_tokens',0)*pi/1e6+u.get('output_tokens',0)*po/1e6
            W=(lambda s,u: ds_call(s,u)) if writer=='pro' else (lambda s,u: oai('gpt-6-luna',s,u))
            bible,c=W(BIBLE_SYS,pr['user']); cost+=c
            parts={}; summ=[]; tail=''
            for i,p in enumerate(['part1','part2','part3','part4']):
                plan=next((x for x in bible.get('parts',[]) if x.get('part')==p), bible.get('parts',[{}]*4)[i] if len(bible.get('parts',[]))>i else {})
                u=('КАНОН:\n'+json.dumps(bible.get('canon'),ensure_ascii=False)+'\n\nТАЙНА: '+str(bible.get('secret'))+'\nЦЕНА: '+str(bible.get('price'))+'\nСТЫД: '+str(bible.get('shame'))+'\nЛОЖНАЯ ВЕРСИЯ: '+str(bible.get('false_version'))+'\nУЛИКИ: '+json.dumps(bible.get('clues'),ensure_ascii=False)
                   +'\n\nПРЕДЫДУЩИЕ ЧАСТИ (кратко):\n'+('\n'.join(summ) or 'нет — это начало истории')+'\n\nКОНЕЦ ПРЕДЫДУЩЕЙ ЧАСТИ (для голоса и стыка):\n'+(tail or 'нет')+'\n\nПЛАН ЭТОЙ ЧАСТИ ('+p+'):\n'+json.dumps(plan,ensure_ascii=False))
                out,c=W(PART_SYS,u); cost+=c
                parts[p]=str(out.get('text','')); summ.append(p+': '+str(out.get('summary',''))); tail=' '.join(parts[p].split()[-200:])
            # canon check by 6-luna, point patches
            num='\n\n'.join(f'=== {p} ===\n'+'\n'.join(f'[{n}.{j+1}] {x}' for j,x in enumerate([y for y in re.split(r'\n+',parts[p]) if y.strip()])) for n,p in enumerate(['part1','part2','part3','part4'],1))
            chk,c=oai('gpt-6-luna',CHECK_SYS,'КАНОН:\n'+json.dumps(bible.get('canon'),ensure_ascii=False)+'\n\nИСТОРИЯ:\n'+num); cost+=c
            applied=0
            P={p:[y for y in re.split(r'\n+',parts[p]) if y.strip()] for p in parts}
            for op in chk.get('ops',[]):
                m=re.match(r'^\[?(\d)\.(\d+)\]?$',str(op.get('id','')).strip())
                if not m or not op.get('text'): continue
                p=['part1','part2','part3','part4'][int(m.group(1))-1]; k=int(m.group(2))-1
                if 0<=k<len(P[p]): P[p][k]=op['text']; applied+=1
            final={p:'\n\n'.join(P[p]) for p in P}
            res[key]={'story':{'headline':'','**':'',**final},'bible':bible,'issues':chk.get('issues',[]),'applied':applied,'cost':cost}
    except Exception as e: res[key]={'error':repr(e)[:300]}
if __name__=='__main__':
    jobs=[(rid,w,f'{rid}|pw_{w}') for rid in PRS for w in ('pro','luna')]
    th=[threading.Thread(target=run,args=j) for j in jobs]; [t.start() for t in th]; [t.join() for t in th]
    json.dump(res,open('/home/user/ops/iter2545/pw_raw.json','w'),ensure_ascii=False)
    tot=0
    for k,v in sorted(res.items()):
        if 'error' in v: print(k,'ERR',v['error']); continue
        s=v['story']; tot+=v['cost']; fn=k.replace('|','_')
        open(f'/home/user/ops/iter2545/{fn}.txt','w').write('\n\n'.join(f'=== {p} ===\n{s[p]}' for p in ['part1','part2','part3','part4']))
        print(f"{k:16} ${v['cost']:.4f} слов {[len(s[p].split()) for p in ['part1','part2','part3','part4']]} правок {v['applied']}/{len(v['issues'])} → {fn}.txt")
    print('итого $%.3f'%tot)
