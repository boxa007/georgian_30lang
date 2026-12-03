# LEGO · cta.da [std] v2 (fix_kw6, 03.12): хвосты поста/комментария = готовые английские фразы из списков (по 100) + точный перевод.
# Код выбора/кодирования и декодирования берётся ЖИВЫМ из прода MjMH0iRoOzuJbLej (узлы Select CTA Variant1 / Code in JavaScript2),
# промпт перевода — из Render Story Prompt того же workflow. Так правки прода попадают сюда пересборкой (sync.py check показывает расхождение).
import sys,json,re; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
from n8n import req
PROD='MjMH0iRoOzuJbLej'
NAMES={"ge":"Georgian","gr":"Greek","cz":"Czech","se":"Swedish","dk":"Danish","ee":"Estonian","am":"Armenian","by":"Belarusian","kz":"Kazakh","pt":"Portuguese","portuguese":"Portuguese","it":"Italian","italian":"Italian","de":"German","german":"German","fr":"French","french":"French","ru":"Russian","russian":"Russian","pl":"Polish","polish":"Polish","uk":"Ukrainian","ua":"Ukrainian","es":"Spanish","spanish":"Spanish","en":"English","english":"English","ro":"Romanian","hu":"Hungarian","bg":"Bulgarian","sk":"Slovak","tr":"Turkish","nl":"Dutch","fi":"Finnish","no":"Norwegian","lt":"Lithuanian","lv":"Latvian","hr":"Croatian","sr":"Serbian","ar":"Arabic","he":"Hebrew","ja":"Japanese","zh":"Chinese","ko":"Korean","ka":"Georgian","el":"Greek","hy":"Armenian","kk":"Kazakh","be":"Belarusian","cs":"Czech","sv":"Swedish","da":"Danish","et":"Estonian"}
SCHEMA=json.dumps({'type':'object','additionalProperties':False,'required':['cta_part1','cta_part2'],'properties':{'cta_part1':{'type':'string'},'cta_part2':{'type':'string'}}})
_T="($json.output||[]).find(o=>o.type==='message').content.find(c=>c.type==='output_text').text"
TXT="(()=>{const t="+_T+";return typeof t==='string'?JSON.parse(t):t})()"

def live():
    w=req('GET','/api/v1/workflows/'+PROD); N={n['name']:n for n in w['nodes']}
    sel=N['Select CTA Variant1']['parameters']['jsCode']; dec=N['Code in JavaScript2']['parameters']['jsCode']
    def walk(o):
        if isinstance(o,str):
            if 'ТОЧНЫЙ ПЕРЕВОД ГОТОВЫХ ФРАЗ' in o: yield o
        elif isinstance(o,dict):
            for v in o.values(): yield from walk(v)
        elif isinstance(o,list):
            for v in o: yield from walk(v)
    t=next(walk(N['Render Story Prompt']['parameters']))
    i=t.index('Правила перевода:'); j=t.index('=== САМОПРОВЕРКА ПЕРЕД ОТВЕТОМ')
    rules=t[i:j].strip()
    k=t.index('=== САМОПРОВЕРКА ПЕРЕД ОТВЕТОМ'); selfc=t[k:k+3000]
    cut=re.split(r'\n===\s',selfc[3:],1)[0]   # блок самопроверки до следующего раздела
    return sel,dec,rules,('=== '+cut.strip() if False else selfc[:selfc.find('\n\n=== ',10)] if '\n\n=== ' in selfc[10:] else selfc)

def build():
    sel,dec,rules,selfcheck=live()
    SYS=('Ты локализуешь два коротких готовых хвоста для Facebook (cta_part1 — хвост поста, cta_part2 — хвост комментария) на язык вывода. Ты их НЕ сочиняешь, а ПЕРЕВОДИШЬ один в один. '
         'Ответ — ТОЛЬКО JSON-объект {"cta_part1":"...","cta_part2":"..."} без markdown и комментариев.\n\n'+rules+'\n\n'+selfcheck)
    w=WF('LEGO · cta.da [std]')
    w.add(trigger())
    w.add(setn('In',[('story','={{ $json.story }}','object'),('lang_raw',"={{ String($json.lang||'').trim() }}",'string'),
      ('lang',"={{ String($json.lang||'').trim() }}",'string'),
      ('lang_l',"={{ String($json.lang||'').trim().toLowerCase() }}",'string'),('mode',"={{ String($json.mode||'da').trim().toLowerCase() }}",'string'),
      ('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(ifn('Input OK?',[cond("={{ typeof $json.story }}",'equals','object'),cond('={{ $json.lang_raw }}','notEmpty'),cond('={{ $json.mode }}','equals','da')]))
    w.add(setn('CTA Fail',[('ok','={{ false }}','boolean'),('mode','da','string'),
      ('meta',"={{ { module:'cta.da', error:'нужны story, lang и mode=da', duration_s:null } }}",'object')],keep=False))
    w.add(js('Select CTA Variant1',sel,'выбор фразы из списков (по 100), кодирование эмодзи/заглавных/кавычек в метки ⟦E⟧⟦U⟧⟦Q⟧ — regex-замены с функцией, стандартными нодами не делаются; код = боевой узел прода (fix_kw6)'))
    w.add(ifn('English?',[cond("={{ $json.cta_lang_key }}",'equals','en')]))
    w.add(setn('Prep LLM',[('language','={{ ('+json.dumps(NAMES)+")[$('In').first().json.lang_l] || $('In').first().json.lang_raw }}",'string'),
      ('src1','={{ $json.cta_enc1 }}','string'),('src2','={{ $json.cta_enc2 }}','string'),('info1','={{ $json.cta_info1 }}','string'),('info2','={{ $json.cta_info2 }}','string')],keep=False))
    w.add(openai('Da AI','gpt-5.6-luna',SYS,"=Язык вывода: {{ $json.language }}\n\nИСХОДНИК cta_part1 (английский, с метками): {{ $json.src1 }}\n(в нём {{ $json.info1 }}; в переводе их должно быть СТОЛЬКО ЖЕ)\nИСХОДНИК cta_part2 (английский, с метками): {{ $json.src2 }}\n(в нём {{ $json.info2 }}; в переводе их должно быть СТОЛЬКО ЖЕ)",schema=SCHEMA,schema_name='cta_kw6',max_tokens=3000))
    w.add(setn('Parse AI',[('cta_part1',"={{ String("+TXT+".cta_part1||'').trim() }}",'string'),('cta_part2',"={{ String("+TXT+".cta_part2||'').trim() }}",'string'),
      ('tokens',"={{ $json.usage?.total_tokens || 0 }}",'number')],keep=False,err='continueErrorOutput'))
    w.add(setn('No LLM',[('cta_part1','','string'),('cta_part2','','string')],keep=False))
    w.add(js('Code in JavaScript2',dec,'расшифровка меток обратно в эмодзи/ЗАГЛАВНЫЕ/кавычки языка, проверки письменности и длины, нейтральный запас; код = боевой узел прода (fix_kw6)'))
    w.add(setn('Result',[('ok',"={{ !!$json.cta_part1 && !!$json.cta_part2 }}",'boolean'),('mode','da','string'),('lang',"={{ $json.cta_lang }}",'string'),
      ('cta_part1','={{ $json.cta_part1 }}','string'),('cta_part2','={{ $json.cta_part2 }}','string'),('comment_tail','={{ $json.cta_part2 }}','string'),
      ('part3_label',"={{ String($('In').first().json.story.part3_label||'') }}",'string'),
      ('meta',"={{ { module:'cta.da', version:'kw6', source:$json.cta_source, kw6:$json.cta_kw6, model:$json.cta_lang==='en'?null:'gpt-5.6-luna', duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, lang_key:$json.cta_lang, error:null } }}",'object')],keep=False))
    w.link('Start','In'); w.link('In','Input OK?'); w.link('Input OK?','Select CTA Variant1',0); w.link('Input OK?','CTA Fail',1)
    w.link('Select CTA Variant1','English?'); w.link('English?','No LLM',0); w.link('English?','Prep LLM',1)
    w.link('Prep LLM','Da AI'); w.link('Da AI','Parse AI',0); w.link('Da AI','No LLM',1)
    w.link('Parse AI','Code in JavaScript2',0); w.link('Parse AI','No LLM',1)
    w.link('No LLM','Code in JavaScript2'); w.link('Code in JavaScript2','Result')
    w.add(sticky('Sticky','LEGO cta.da [std] v2 (fix_kw6, 03.12). Хвост поста и хвост комментария = английские фразы из списков по 100 (в коде Select CTA Variant1), код выбирает случайно, переводит один LLM-вызов (OpenAI-нода), код декодирует метки и проверяет.\nВход {story, lang, mode:"da"}; выход {ok,mode,lang,cta_part1,cta_part2,comment_tail,part3_label,meta}.\nКод в двух узлах = боевые узлы прода MjMH0 (sync.py: part cta.da).',w=520,h=220))
    return w
if __name__=='__main__':
    print(deploy(build(),key='cta.da')); print(JS_LOG)
