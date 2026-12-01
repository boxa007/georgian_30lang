import sys,json,re,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax, fable56 as F, round2
from llm import LLM,text
P=json.load(open('/home/user/ops/lunax3_prompts.json'))
REAL_PLAN="""
Пункт realism (обязателен, первым в plan): выпиши детали исходника, которые обычный читатель сочтёт неправдоподобными или нелепыми (служебные вертолёты и спецтехника для личных дел, высокие звания и должности как суперсила героя, «военные поместья», мгновенные суды и аресты, тайные наследства и фонды, невероятные совпадения, преувеличенные числа вроде четверни, если они не нужны сюжету), и для каждой — бытовую правдоподобную замену. СОХРАНИ стержень: кто кому кем приходится, главный конфликт и обиду, главную тайну, сцену-триггер и эмоцию, ради которой читают. Меняй только антураж и масштаб. Если исходник правдоподобен — напиши «realism: правок нет». Поле facts заполняй уже исправленными фактами."""
WRITER_ADD=F.WRITER_ADD.replace('Пиши строго по ПЛАНУ из сообщения пользователя','Пиши строго по своему полю plan').replace('- Факты исходника и части 1 неприкосновенны: поворот может их переосмыслить, но не отменить.','- Факты плана (уже очищенные от неправдоподобного в пункте realism) и части 1 неприкосновенны: поворот может их переосмыслить, но не отменить. Неправдоподобные детали исходника в текст не переносятся — только их замены из плана.')
assert 'realism' in WRITER_ADD
EDITOR=F.EDITOR.replace('A противоречие с исходником или частью 1 (чей дом, кто платил, кто знал, родство);','A противоречие с планом или частью 1 (чей дом, кто платил, кто знал, родство); исходник — только источник стержня, его неправдоподобные детали намеренно заменены и ошибкой не считаются;').replace('K фраза на языке вывода звучит как перевод или бессмысленна.','K фраза на языке вывода звучит как перевод или бессмысленна;\nL неправдоподобный антураж, оставшийся из исходника (служебная техника для личных дел, звания как суперсила, мгновенные решения властей, тайные наследства, совпадения) — замени бытовым, не трогая стержень.')
assert 'L неправдоподобный' in EDITOR and 'намеренно заменены' in EDITOR
def plan_schema():
    s=json.loads(json.dumps(lunax.SCHEMA)); s['properties']={'plan':{'type':'string'},**s['properties']}; s['required']=['plan']+s['required']; return s
res={}
def go(L,lang,i,model='gpt-6-luna'):
    pr=P[lang]; sysw=round2.sysfix(lang,pr['system'])
    r1=L.call(lunax.body(model,sysw+WRITER_ADD+round2.PLAN_FIELD+REAL_PLAN+lunax.LEN,pr['user'],plan_schema()))
    d=json.loads(text(r1)); plan=d.pop('plan')
    r2=L.call(lunax.body(model,EDITOR.replace('строго на языке черновика','строго на языке черновика ('+round2.NAME[lang]+')'),'ИСХОДНИК:\n'+pr['user']+'\n\nПЛАН:\n'+plan+'\n\nЧЕРНОВИК (JSON):\n'+json.dumps(d,ensure_ascii=False),F.ed_schema()))
    out=json.loads(text(r2)); st=out['story']
    for p in ['part1','part2','part3','part4']:
        if len(st[p])<0.85*len(d[p]): st[p]=d[p]
    res[f'{lang}|6R#{i}']={'story':st,'draft':d,'plan':plan,'issues':out['issues'],'cost':round2.cost(model,[r1,r2]),'t':r1.get('_t',0)+r2.get('_t',0)}
def safe(*a):
    try: go(*a)
    except Exception as e: res[f'{a[1]}|6R#{a[2]}']={'error':repr(e)[:300]}
with LLM() as L:
    th=[threading.Thread(target=safe,args=(L,l,i)) for l,i in [('russian',1),('russian',2),('georgian',1),('hungerian',1)]]
    [t.start() for t in th]; [t.join() for t in th]
json.dump(res,open('/home/user/ops/realism_raw.json','w'),ensure_ascii=False)
for k,v in sorted(res.items()):
    if 'error' in v: print(k,'ERR',v['error']); continue
    s=v['story']; lang=k.split('|')[0]
    print('=====',k,f"${v['cost']:.4f}",round(v['t']),'с слов',[len(s[p].split()) for p in ['part1','part2','part3','part4']],'чужих %.2f%%'%round2.mix(lang,' '.join(s[p] for p in ['headline','part1','part2','part3','part4'])))
    m=re.search(r'realism[^\n]*(?:\n(?!\s*facts)[^\n]*)*',v['plan'],re.I); print('REALISM:',(m.group(0) if m else v['plan'][:500])[:900])
