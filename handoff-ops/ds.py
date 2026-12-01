import sys,json,threading,re
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax, luna6_prompts as LP, scen
from orllm import OR, text as otext
from llm import LLM, text as ltext
PR=json.load(open('/home/user/ops/iter2545/prompt_2545_ru.json'))
DSP='deepseek/deepseek-v4-pro-0813'; DSF='deepseek/deepseek-v4.1-flash'
PART4_FIX="""
ЧАСТЬ 4 (жёстко): одна сцена с ОДНИМ новым событием и физическим поступком рассказчика; никаких переговоров-условий («Хорошо. — Понимаю.»), списков договорённостей и итоговых абзацев с моралью. Никаких заранее заготовленных острот-афоризмов: ирония только через предмет и жест. Финальный образ — один раз, без повтора."""
SHORT_SYS=scen.SCEN_SYS.replace("Объём сценария — 1500–2200 слов.","Это КРАТКИЙ сценарий: по 1–2 строки на сцену, крючки и последняя строка — дословно. Объём 400–700 слов.")+PART4_FIX
DETAIL_SYS="""Ты сценарист. Тебе дают ИСХОДНИК и КРАТКИЙ СЦЕНАРИЙ истории из 4 частей. Разверни его в ПОДРОБНЫЙ сценарий, ничего не меняя в сюжете, героях и крючках: для каждой сцены — место, время суток, кто где стоит и как вошёл; 8–12 битов действия по порядку; ВСЕ реплики диалога черновиком (коротко, с подтекстом, без называния чувств); 2–3 точные бытовые детали; что нового узнаёт читатель; последняя строка части дословно. Проверь логику: кто где находится, кто что знает и откуда, сроки и суммы сходятся, ни одной сцены-повтора, ни одного предмета, который не сработает, никто не говорит из другой комнаты. По-русски, действие в России. Объём 1800–2600 слов."""+PART4_FIX
PROSE_ADD=scen.EXPAND.replace("В сообщении пользователя есть СЦЕНАРИЙ.","В сообщении пользователя есть ПОДРОБНЫЙ СЦЕНАРИЙ.").replace("Ключевые реплики, ироничные наблюдения, последние строки","Реплики сценария, последние строки")+PART4_FIX+"\nВерни один JSON-объект с полями: headline, hero_name, part1, part2, part3, part4, cta_part1, cta_part2, part2_label, part3_label, part4_label, final_badge, final_title, final_lead, final_quote, final_button, final_note."
WHOLE_ADD=LP.ADD_V8+"\nВерни один JSON-объект с полями: plan, headline, hero_name, part1, part2, part3, part4, cta_part1, cta_part2, part2_label, part3_label, part4_label, final_badge, final_title, final_lead, final_quote, final_button, final_note."
def pj(t):
    t=re.sub(r'^```(?:json)?\s*|\s*```$','',(t or '').strip()); return json.loads(t[t.find('{'):t.rfind('}')+1])
def ds(O,model,sysm,user,js=True,maxt=32000):
    b={'model':model,'max_tokens':maxt,'messages':[{'role':'system','content':sysm},{'role':'user','content':user}]}
    if js: b['response_format']={'type':'json_object'}
    r=O.call(b); 
    if 'error' in r and not r.get('choices'): raise RuntimeError(str(r['error'])[:300])
    return r, otext(r), float((r.get('usage') or {}).get('cost') or 0)
res={}
def whole(O,model,key):
    try:
        r,t,c=ds(O,model,PR['system']+WHOLE_ADD,PR['user']); st=pj(t); st.pop('plan',None); res[key]={'story':st,'cost':c,'t':r.get('_t')}
    except Exception as e: res[key]={'error':repr(e)[:300]}
def three(O,L,prose,key):
    try:
        r1,sh,c1=ds(O,DSP,SHORT_SYS,PR['user'],js=False,maxt=12000)
        r2,de,c2=ds(O,DSP,DETAIL_SYS,PR['user']+'\n\nКРАТКИЙ СЦЕНАРИЙ:\n'+sh,js=False,maxt=16000)
        if prose=='ds':
            r3,t,c3=ds(O,DSP,PR['system']+PROSE_ADD,PR['user']+'\n\nПОДРОБНЫЙ СЦЕНАРИЙ:\n'+de); st=pj(t)
        else:
            r3=L.call(lunax.body('gpt-6-luna',PR['system']+PROSE_ADD,PR['user']+'\n\nПОДРОБНЫЙ СЦЕНАРИЙ:\n'+de,lunax.SCHEMA,{'max_output_tokens':32000})); st=json.loads(ltext(r3))
            u=r3.get('usage',{}); c3=u.get('input_tokens',0)*0.1e-6+u.get('output_tokens',0)*0.5e-6
        res[key]={'story':st,'short':sh,'detail':de,'cost':c1+c2+c3,'t':r1.get('_t',0)+r2.get('_t',0)+r3.get('_t',0)}
    except Exception as e: res[key]={'error':repr(e)[:300]}
if __name__=='__main__':
    with OR() as O, LLM() as L:
        th=[threading.Thread(target=whole,args=(O,DSP,f'dsp_whole_{i}')) for i in (1,2)]
        th+=[threading.Thread(target=whole,args=(O,DSF,f'dsf_whole_{i}')) for i in (1,2)]
        th+=[threading.Thread(target=three,args=(O,L,'ds',f'ds3_{i}')) for i in (1,2)]
        th+=[threading.Thread(target=three,args=(O,L,'luna',f'ds2luna_{i}')) for i in (1,2)]
        [t.start() for t in th]; [t.join() for t in th]
    json.dump(res,open('/home/user/ops/iter2545/ds_raw.json','w'),ensure_ascii=False)
    tot=0
    for k,v in sorted(res.items()):
        if 'error' in v: print(k,'ERR',v['error']); continue
        s=v['story']; tot+=v['cost']
        open(f'/home/user/ops/iter2545/{k}.txt','w').write('\n\n'.join(f'=== {p} ===\n{s.get(p,"")}' for p in ['headline','part1','part2','part3','part4']))
        if 'detail' in v: open(f'/home/user/ops/iter2545/{k}_scenario.txt','w').write('КРАТКИЙ:\n'+v['short']+'\n\nПОДРОБНЫЙ:\n'+v['detail'])
        print(k,f"${v['cost']:.4f}",round(v['t']),'с','слов',[len(str(s.get(p,'')).split()) for p in ['part1','part2','part3','part4']],'| H:',str(s.get('headline'))[:110])
    print('итого $%.3f'%tot)
