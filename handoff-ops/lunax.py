import sys,json,re,random,threading
sys.path.insert(0,'/home/user/ops')
from n8n import req
from llm import LLM,text
pr=json.load(open('/home/user/ops/gen4m_prompt.json'))
w=req('GET','/api/v1/workflows/b9crSDPva1ILFdk2')
jb=[n for n in w['nodes'] if n['name']=='Story Writer 3 Parts2'][0]['parameters']['jsonBody']
SCHEMA=json.loads(re.search(r'"schema": (\{.*\})\s*\}\s*\}, "store"',jb,re.S).group(1))
LEN="\n\n=== ТОЧНЫЙ ОБЪЁМ В ЗНАКАХ (проверь перед ответом) ===\nТы склонна писать короче, чем нужно. Ориентир в знаках с пробелами: part1 3400–4000, part2 2800–3300, part3 3400–4000, part4 6500–8000. Добирай объём не водой, а сценами: диалогом, физической деталью, внутренней реакцией. Если часть короче нижней границы, допиши в неё ещё одну сцену."
PLAN="\n\n=== СНАЧАЛА ПЛАН (поле plan, читатель его не увидит) ===\nПрежде чем писать, заполни поле plan (до 150 слов): 1) главная тайна и почему её скрывали; 2) три поворота, которых читатель не ждёт, — по одному в частях 2, 3, 4, и каждый меняет смысл предыдущего; 3) по 3–4 сцены на каждую часть одной строкой (место, конфликт, деталь); 4) последняя сцена и последняя строка, которые возможны только в этой истории. Потом пиши части строго по плану."
def body(model,system,user,schema,extra=None):
    b={'model':model,'max_output_tokens':16000,'input':[{'role':'system','content':system},{'role':'user','content':user}],
       'text':{'format':{'type':'json_schema','name':'story_parts','strict':True,'schema':schema}},'store':False}
    if extra: b.update(extra)
    return b
def plan_schema():
    s=json.loads(json.dumps(SCHEMA)); s['properties']={'plan':{'type':'string'},**s['properties']}; s['required']=['plan']+s['required']; return s
LOGIC="\n\n=== ПРОВЕРКА ЛОГИКИ (самое важное для редактора) ===\nПеред правкой пройди историю как следователь и исправь каждую дыру: хронология и даты (сроки, дедлайны, возраст, сколько прошло времени); где физически находится каждый герой и особенно младенец в каждой сцене и кто с ним; что умеет ребёнок в своём возрасте; откуда герой знает то, что говорит; документы и деньги работают правдоподобно; ни один предмет или угроза не исчезают без следа. Исправляй минимально, не ломая сюжет и сцены. Не сокращай текст.\n"
EDIT_SYS="Ты главный редактор вирусных историй для Facebook. Тебе дают черновик истории из четырёх частей (JSON) и правила, по которым он написан. Твоя задача — переписать его так, чтобы он стал заметно сильнее, сохранив сюжет, героев, имена, язык и все правила.\nЧто улучшать:\n- Каждое место, где рассказчик объясняет смысл («так открылась…», «я поняла, что…», «это было не просто…»), замени сценой: действием, репликой, деталью. Показывай, не объясняй.\n- Повороты в частях 2–4 сделай неожиданнее и острее: читатель должен ахнуть, а не кивнуть.\n- Диалоги — короче и злее, с подтекстом. Убери реплики, которые просто сообщают информацию.\n- Первая фраза part1 и последняя строка part4 — самые сильные в истории.\n- Убери повторы, вату, общие слова. Объём каждой части не уменьшай (ориентир: part1 3400–4000 знаков, part2 2800–3300, part3 3400–4000, part4 6500–8000).\nВерни тот же JSON целиком.\n\n=== ПРАВИЛА ИСТОРИИ ===\n"
def gen(L,kind,res,key):
    if kind=='5.6': r=L.call(body('gpt-5.6-luna',pr['system'],pr['user'],SCHEMA))
    elif kind=='L': r=L.call(body('gpt-6-luna',pr['system']+LEN,pr['user'],SCHEMA))
    elif kind=='P': r=L.call(body('gpt-6-luna',pr['system']+LEN+PLAN,pr['user'],plan_schema()))
    elif kind=='E':
        r1=L.call(body('gpt-6-luna',pr['system']+LEN,pr['user'],SCHEMA)); t1=text(r1)
        r=L.call(body('gpt-6-luna',EDIT_SYS+pr['system'],'ИСХОДНИК:\n'+pr['user']+'\n\nЧЕРНОВИК (JSON):\n'+t1,SCHEMA))
        r['_t']=r1.get('_t',0)+r.get('_t',0); r['_u1']=r1.get('usage'); r['_draft']=t1
    elif kind=='PE':
        r1=L.call(body('gpt-6-luna',pr['system']+LEN+PLAN,pr['user'],plan_schema())); j1=json.loads(text(r1)); j1.pop('plan',None)
        r=L.call(body('gpt-6-luna',EDIT_SYS+LOGIC+pr['system'],'ИСХОДНИК:\n'+pr['user']+'\n\nЧЕРНОВИК (JSON):\n'+json.dumps(j1,ensure_ascii=False),SCHEMA))
        r['_t']=r1.get('_t',0)+r.get('_t',0); r['_u1']=r1.get('usage')
    res[key]=r
if __name__=='__main__':
    jobs=[(k,i) for k,i in [(x.split('#')[0],int(x.split('#')[1])) for x in sys.argv[1:]]] if len(sys.argv)>1 else [(k,i) for k in ['5.6','L','P','E'] for i in (1,2)]
    try: res=json.load(open('/home/user/ops/lunax_raw.json'))
    except: res={}
    with LLM() as L:
        th=[threading.Thread(target=gen,args=(L,k,res,f'{k}#{i}')) for k,i in jobs]
        [t.start() for t in th]; [t.join() for t in th]
    json.dump(res,open('/home/user/ops/lunax_raw.json','w'),ensure_ascii=False)
    for k in sorted(res):
        if len(sys.argv)>1 and k not in sys.argv[1:]: continue
        r=res[k]; t=text(r)
        if not t: print(k,'ERR',str(r)[:300]); continue
        j=json.loads(t); u=r['usage']; u1=r.get('_u1') or {'input_tokens':0,'output_tokens':0}
        pi,po=(0.2,1.2) if k.startswith('5.6') else (0.1,0.5)
        cost=(u['input_tokens']+u1['input_tokens'])/1e6*pi+(u['output_tokens']+u1['output_tokens'])/1e6*po
        print(k,r['_t'],'с слов',[len(j[p].split()) for p in ['part1','part2','part3','part4']],sum(len(j[p].split()) for p in ['part1','part2','part3','part4']),'$%.4f'%cost, r.get('status'))
