import sys,json,re; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
SRC=json.load(open('/home/user/ops/lego/src/text.v56.json'))
def src(name): return [n for n in SRC['nodes'] if n['name']==name][0]

# --- промпт писателя: берём из боевой копии, ссылки на старые ноды → на ноды модуля
rp={a['name']:a['value'] for a in src('Render Story Prompt')['parameters']['assignments']['assignments']}
def fixref(s):
    s=s.replace("{{ $('Select CTA Variant1').first().json.cta_seed_text }}","Продолжение истории находится в первом комментарии. 👇")
    s=s.replace("{{ $('Select CTA Variant1').first().json.cta_seed_category }}","neutral")
    s=s.replace("$('Edit Fields4').first().json.lang","$('In').first().json.lang").replace("$('Edit Fields4').first().json.text_original","$('In').first().json.text_original")
    assert 'Edit Fields4' not in s and 'Select CTA' not in s
    return s
SYSTEM=fixref(rp['system_prompt']); USER=fixref(rp['user_prompt'])
F=['headline','hero_name','part1','part2','part3','part4','cta_part1','cta_part2','part2_label','part3_label','part4_label','final_badge','final_title','final_lead','final_quote','final_button','final_note']
MIN={'headline':30,'part1':1500,'part2':1500,'part3':1500,'part4':2500}
SCHEMA=json.dumps({'type':'object','properties':{k:({'type':'string','minLength':MIN[k]} if k in MIN else {'type':'string','minLength':1}) for k in F},'required':F,'additionalProperties':False})
_T="($json.output||[]).find(o=>o.type==='message').content.find(c=>c.type==='output_text').text"
TXT="(()=>{const t="+_T+";return typeof t==='string'?JSON.parse(t):t})()"
RETRY_RX='too many requests|rate limit|429|overload|capacity'

# --- Check Story: единственный JS (регулярки по 7 полям + пересечение предложений между частями)
chk=src('Check Story')['parameters']['jsCode']
chk=chk.replace("$('Edit Fields4').first().json.max_ru","$('In').first().json.row.max_ru").replace("$('Edit Fields4').first().json.lang","$('In').first().json.lang")
assert 'Edit Fields4' not in chk

def build(name,module_key,writer_model,writer_system=None,extra=None):
    w=WF(name,timeout=1200)
    w.add(trigger())
    w.add(setn('In',[('row','={{ $json.row }}','object'),
      ('lang',"={{ Array.isArray($json.row?.lang) ? ($json.row.lang[0]?.value ?? '') : ($json.row?.lang?.value ?? $json.row?.lang ?? '') }}",'string'),
      ('text_original',"={{ $json.row?.['text-orig'] || $json.row?.text_original || '' }}",'string'),
      ('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(ifn('Input OK?',[cond('={{ $json.text_original }}','notEmpty'),cond('={{ $json.lang }}','notEmpty')]))
    w.add(setn('Msg input',[('fail_msg','text-orig/lang пусты или нет входа {row}','string')]))
    w.add(setn('Prompt',[('system_prompt',SYSTEM,'string'),('user_prompt',USER,'string')],keep=False))
    w.add(openai('Story Writer',writer_model,"={{ $json.system_prompt }}","={{ $json.user_prompt }}",schema=SCHEMA,schema_name='story_parts',max_tokens=16000,tries=2,timeout=600000))
    # 429/перегрузка: пауза и повтор (экспонента 15/30/60/120/240 с), без HTTP-пробы
    w.add(ifn('Retry limit?',[cond("={{ String($json.error?.message || $json.error || '') }}",'regex','/'+RETRY_RX+'/i'),cond('={{ $runIndex }}','lt',5,'number')]))
    w.add(wait('Wait limit',"={{ Math.min(240, 15 * Math.pow(2, $runIndex)) }}"))
    w.add(ifn('Completed?',[cond('={{ $json.status }}','equals','completed'),
      cond("={{ ($json.output||[]).some(o=>o.type==='message' && (o.content||[]).some(c=>c.type==='output_text')) }}",'true',None,'boolean')]))
    w.add(setn('Msg writer',[('fail_msg',"={{ 'STORY_WRITER_INCOMPLETE: status=' + $json.status + ($json.incomplete_details?.reason ? ' reason=' + $json.incomplete_details.reason : '') }}",'string')]))
    w.add(setn('Parse story',[('s','={{ '+TXT+' }}','object')],keep=False,err='continueErrorOutput'))
    w.add(setn('Story',[(k,'={{ String($json.s.%s ?? \'\').trim() }}'%k,'string') for k in F]+[('parse_mode','json_ok','string'),('writer_model',writer_model,'string')],keep=False))
    w.add(ifn('Length OK?',[cond('={{ $json.%s.length }}'%k,'gte',MIN[k],'number') for k in MIN]))
    w.add(setn('Msg length',[('fail_msg',"={{ 'STORY_INCOMPLETE: ' + ['headline','part1','part2','part3','part4'].map(k=>k+'='+String($json[k]).length).join(', ') }}",'string')]))
    w.add(js('Check Story',chk,'проверка текста: регулярки по 7 полям (иероглифы/латиница/кириллица/markdown/служебные поля) и пересечение предложений между частями — в IF/Set это не выразить',err='continueErrorOutput'))
    w.add(switch('Check result',[('ok',[cond('={{ $json.check_ok }}','true',None,'boolean')]),('fail',[cond('={{ $json.check_fail }}','true',None,'boolean')])]))
    w.add(setn('Msg check',[('fail_msg',"={{ 'STORY_CHECK_FAIL после ' + $json.check_attempt + ' правок: ' + Object.entries($json.check_issues||{}).map(([f,m])=>f+': '+m.join('; ')).join(' | ').slice(0,400) }}",'string')]))
    fixf=['headline','part1','part2','part3','part4','cta_part1','cta_part2']
    w.add(setn('Build Fix',[
      ('fix_fields',"={{ Object.keys($json.check_issues||{}).filter(f=>%s.includes(f)) }}"%json.dumps(fixf),'array'),
      ('fix_system',"=Ты редактор виральных историй для Facebook. Тебе дают готовую историю из четырёх частей и список проблем в отдельных полях.\nПерепиши ТОЛЬКО поля из задания и верни только их. Остальное дано для контекста, его не трогай и не повторяй.\nПиши строго на языке вывода ({{ $('In').first().json.lang }}), без единого слова другим языком или иероглифами и без латиницы внутри кириллического текста. Грамматический род рассказчика тот же, что в исходных частях.\nСюжет, герои, имена и хронология остаются теми же. Новых сюжетных линий не добавляй, ключевые события, эмоции и интригу сохраняй.\nНикаких имён полей, JSON, кавычек-обрамления, markdown, заголовков частей (ЧАСТЬ/PART/PARTE), эмодзи-призывов внутри текста истории. Призыв поставить лайк и написать комментарий живёт отдельно и в тело частей не входит.\nЕсли поле повторяет предложения из соседней части, перепиши его так, чтобы оно продолжало историю, а не пересказывало прошлую часть.\nЕсли задан максимальный объём, обязательно уложись в него: сократи второстепенные описания и повторы, но сохрани события, эмоции, интригу и последнюю строку. Абзацы разделяй одним переносом строки, без пустых строк.\nКаждая часть обрывается или заканчивается так же, как в исходной (если часть заканчивалась многоточием на крючке, оставь крючок).",'string'),
      ('fix_user',"=ЗАДАНИЕ:\n{{ Object.keys($json.check_issues||{}).filter(f=>%s.includes(f)).map(f=>'- '+f+': '+$json.check_issues[f].join('; ')).join('\\n') }}\n\nИСТОРИЯ (контекст):\n{{ JSON.stringify({headline:$json.headline,part1:$json.part1,part2:$json.part2,part3:$json.part3,part4:$json.part4,cta_part2:$json.cta_part2}) }}"%json.dumps(fixf),'string'),
      ('fix_schema',"={{ { type:'object', additionalProperties:false, required:Object.keys($json.check_issues||{}).filter(f=>%s.includes(f)), properties:Object.fromEntries(Object.keys($json.check_issues||{}).filter(f=>%s.includes(f)).map(f=>[f,{type:'string'}])) } }}"%(json.dumps(fixf),json.dumps(fixf)),'object')]))
    w.add(openai('Story Fixer','gpt-6-sol',"={{ $json.fix_system }}","={{ $json.fix_user }}",schema="={{ JSON.stringify($json.fix_schema) }}",schema_name='fb_fix',max_tokens=16000,tries=2))
    w.add(setn('Parse fix',[('patch','={{ '+TXT+' }}','object')],keep=False,err='continueErrorOutput'))
    B="$('Build Fix').first().json"
    w.add(setn('Apply fix',[(k,("={{ String($json.patch.%s || '').trim() || %s.%s }}"%(k,B,k)) if k in fixf else "={{ %s.%s }}"%(B,k),'string') for k in F]
        +[('fix_rounds',"={{ (%s.fix_rounds || 0) + 1 }}"%B,'number'),('parse_mode','json_ok','string'),('writer_model',writer_model,'string')],keep=False))
    OUT_STORY="{ "+', '.join('%s:$json.%s'%(k,k) for k in F)+" }"
    w.add(setn('Out',[('ok',"={{ !!$json.headline && !!$json.part1 && !!$json.part2 && !!$json.part3 && !!$json.part4 }}",'boolean'),
      ('story','={{ '+OUT_STORY+' }}','object'),
      ('meta',"={{ { module:'%s', model:$json.writer_model, duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, error:null, lang_key:$json.lang_key||null, check_attempt:$json.check_attempt ?? null, parse_mode:$json.parse_mode, fix_rounds:$json.fix_rounds||0 } }}"%module_key,'object')],keep=False))
    w.add(setn('Fail',[('ok','={{ false }}','boolean'),('story','={{ null }}','object'),
      ('meta',"={{ { module:'%s', model:'%s', duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, error:String($json.fail_msg || $json.error?.message || $json.error || $json.message || 'неизвестная ошибка').slice(0,800), failed_at:$prevNode.name } }}"%(module_key,writer_model),'object')],keep=False))
    L=w.link
    L('Start','In'); L('In','Input OK?'); L('Input OK?','Prompt',0); L('Input OK?','Msg input',1); L('Msg input','Fail')
    L('Prompt','Story Writer'); L('Story Writer','Completed?',0); L('Story Writer','Retry limit?',1)
    L('Retry limit?','Wait limit',0); L('Retry limit?','Fail',1); L('Wait limit','Story Writer')
    L('Completed?','Parse story',0); L('Completed?','Msg writer',1); L('Msg writer','Fail')
    L('Parse story','Story',0); L('Parse story','Fail',1); L('Story','Length OK?')
    L('Length OK?','Check Story',0); L('Length OK?','Msg length',1); L('Msg length','Fail')
    L('Check Story','Check result',0); L('Check Story','Fail',1)
    L('Check result','Out',0); L('Check result','Msg check',1); L('Msg check','Fail'); L('Check result','Build Fix',2)
    L('Build Fix','Story Fixer'); L('Story Fixer','Parse fix',0); L('Story Fixer','Fail',1)
    L('Parse fix','Apply fix',0); L('Parse fix','Fail',1); L('Apply fix','Check Story')
    w.add(sticky('Sticky','LEGO %s [std]: стандартные ноды (Set/IF/Switch/Wait/OpenAI). Единственный Code — Check Story (см. lego/README.md).\nВход {row}; выход {ok, story{17 полей}, meta}.'%module_key,))
    return w
if __name__=='__main__':
    w=build('LEGO · text.v56 [std]','text.v56','gpt-5.6-luna')
    print(deploy(w,key='text.v56'))
