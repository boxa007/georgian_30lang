import sys,json,re,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax, fable56 as F
from llm import LLM,text
P=json.load(open('/home/user/ops/lunax3_prompts.json'))
NAME={'russian':'русский','georgian':'грузинский (ქართული ენა, Georgian), только грузинским алфавитом (მხედრული)','hungerian':'венгерский (magyar nyelv, Hungarian)'}
def sysfix(lang,s):
    return s.replace('ЯЗЫК ВЫВОДА: '+lang,'ЯЗЫК ВЫВОДА: '+NAME[lang]).replace('ЯЗЫКЕ ВЫВОДА ('+lang+')','ЯЗЫКЕ ВЫВОДА ('+NAME[lang].split(' (')[0].split(',')[0]+')')
PLAN_FIELD="""

=== ПОЛЕ plan (заполни ПЕРВЫМ, до текста; читатель его не увидит) ===
Прежде чем писать части, заполни поле plan (до 250 слов, по-русски): facts — 8–12 фактов исходника, которые нельзя менять (родство, чей дом, кто платил, возрасты, города); cast — не больше 6 лиц, из них не больше 2 новых; secret — одна тайна виновного и один простой бытовой мотив; clues — 2–3 улики, которые читатель увидит в частях 1–2, не поняв их; proof — один уже существующий источник правды и как рассказчик его получил; timeline — по дням и часам; parts — по 2 сцены на части 1–3 и 3 сцены на часть 4 (место, кто присутствует, где ребёнок), на чём обрыв; hooks — 3 обрыва и точный ответ на каждый в следующей части; ending — цена для виновного и выбор рассказчика. Правила плана: тайна не отменяет ни одного факта; никаких наследств, фондов, завещаний и тайных прав собственности, если их нет в исходнике; ни одного совпадения в пользу героя; документ делает только то, что он делает в жизни; поворот части 4 — следствие тайны или поступок человека, а не новый документ. Потом пиши части строго по плану."""
def plan_schema():
    s=json.loads(json.dumps(lunax.SCHEMA)); s['properties']={'plan':{'type':'string'},**s['properties']}; s['required']=['plan']+s['required']; return s
PRICE={'gpt-5.6-luna':(0.2,1.2),'gpt-6-luna':(0.1,0.5)}
def cost(model,rs): pi,po=PRICE[model]; return sum(r.get('usage',{}).get('input_tokens',0)*pi/1e6+r.get('usage',{}).get('output_tokens',0)*po/1e6 for r in rs)
res={}
def guard(d,st):
    kept=[]
    for p in ['part1','part2','part3','part4']:
        if len(st[p])<0.85*len(d[p]): st[p]=d[p]; kept.append(p)
    return kept
def f3(L,lang,model,key):
    pr=P[lang]; sysw=sysfix(lang,pr['system'])
    r0=L.call({'model':model,'max_output_tokens':6000,'input':[{'role':'system','content':F.PLANNER},{'role':'user','content':pr['user']}],'text':{'format':{'type':'json_object'}},'store':False}); plan=text(r0)
    r1=L.call(lunax.body(model,sysw+F.WRITER_ADD+(lunax.LEN if model=='gpt-6-luna' else ''),pr['user']+'\n\nПЛАН (обязателен к исполнению):\n'+plan,lunax.SCHEMA)); draft=text(r1)
    r2=L.call(lunax.body(model,F.EDITOR.replace('строго на языке черновика','строго на языке черновика ('+NAME[lang]+')'),'ИСХОДНИК:\n'+pr['user']+'\n\nПЛАН:\n'+plan+'\n\nЧЕРНОВИК (JSON):\n'+draft,F.ed_schema()))
    out=json.loads(text(r2)); d=json.loads(draft); st=out['story']; kept=guard(d,st)
    res[key]={'story':st,'draft':d,'issues':out['issues'],'kept':kept,'cost':cost(model,[r0,r1,r2]),'t':sum(r.get('_t',0) for r in (r0,r1,r2))}
def p2(L,lang,model,key):
    pr=P[lang]; sysw=sysfix(lang,pr['system'])
    r1=L.call(lunax.body(model,sysw+F.WRITER_ADD.replace('Пиши строго по ПЛАНУ из сообщения пользователя','Пиши строго по своему полю plan')+PLAN_FIELD+(lunax.LEN if model=='gpt-6-luna' else ''),pr['user'],plan_schema()))
    d=json.loads(text(r1)); plan=d.pop('plan')
    r2=L.call(lunax.body(model,F.EDITOR.replace('строго на языке черновика','строго на языке черновика ('+NAME[lang]+')'),'ИСХОДНИК:\n'+pr['user']+'\n\nПЛАН:\n'+plan+'\n\nЧЕРНОВИК (JSON):\n'+json.dumps(d,ensure_ascii=False),F.ed_schema()))
    out=json.loads(text(r2)); st=out['story']; kept=guard(d,st)
    res[key]={'story':st,'draft':d,'plan':plan,'issues':out['issues'],'kept':kept,'cost':cost(model,[r1,r2]),'t':sum(r.get('_t',0) for r in (r1,r2))}
def safe(fn,*a):
    try: fn(*a)
    except Exception as e: res[a[-1]]={'error':str(e)[:300]}
def mix(lang,s):
    c=len(re.findall(r'[А-Яа-яЁё]',s)); g=len(re.findall(r'[Ⴀ-ჿ]',s)); l=len(re.findall(r'[A-Za-zÁÉÍÓÖŐÚÜŰáéíóöőúüű]',s))
    f={'russian':g+l,'georgian':c+l,'hungerian':c+g}[lang]; return 100*f/max(1,c+g+l)
if __name__=='__main__':
    jobs=[]
    for lang in P:
        for i in (1,2):
            jobs+=[(f3,lang,'gpt-6-luna',f'{lang}|6F3#{i}'),(p2,lang,'gpt-5.6-luna',f'{lang}|56P2#{i}'),(p2,lang,'gpt-6-luna',f'{lang}|6P2#{i}')]
    with LLM() as L:
        th=[threading.Thread(target=safe,args=(fn,L,lang,m,k)) for fn,lang,m,k in jobs]
        for t in th: t.start()
        for t in th: t.join()
    json.dump(res,open('/home/user/ops/round2_raw.json','w'),ensure_ascii=False)
    for k in sorted(res):
        v=res[k]
        if 'error' in v: print(k,'ERR',v['error']); continue
        s=v['story']; lang=k.split('|')[0]
        print(f"{k:20} {round(v['t']):4}с ${v['cost']:.4f} слов {[len(s[p].split()) for p in ['part1','part2','part3','part4']]} чужих {mix(lang,' '.join(s[p] for p in ['headline','part1','part2','part3','part4'])):.2f}% откат {v['kept']}")
