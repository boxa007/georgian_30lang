import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *

DICT={
 'ru':dict(rx='^(ru|rus|russian|русский|русс.*)$',p1=['❤️ Спасибо, что дочитали эту часть истории.\n\nПродолжение ждёт вас в первом комментарии. 👇\nЕсли комментарий не появился сразу, нажмите «Показать все комментарии».\nЕсли хотите узнать, что было дальше, поставьте лайк и напишите «Да».',
   '❤️ Спасибо, что остались до самого напряжённого момента.\n\nПродолжение уже в первом комментарии. 👇\nЕсли его не видно, нажмите «Показать все комментарии».\nХотите финал — поставьте лайк и напишите «Да».'],
   p2='❤️ Спасибо, что дочитали! Если готовы узнать финал, поставьте лайк и напишите «Да» 👇'),
 'en':dict(rx='^(en|eng|english|английский|англ.*)$',p1=['❤️ Thank you for staying with this story this far.\n\nThe continuation is waiting in the first comment. 👇\nIf it does not appear right away, tap "Show all comments."\nIf you want to know what happened next, leave a like and write "Yes" below.',
   '❤️ Thank you for reading up to this moment.\n\nThe rest is already in the first comment. 👇\nIf you cannot see it, tap "Show all comments."\nWant the ending? Leave a like and write "Yes".'],
   p2='❤️ Thank you for reading! If you are ready for the ending, leave a like and write "Yes" 👇'),
 'pl':dict(rx='^(pl|pol|polish|polski|поль.*)$',p1=['❤️ Dziękuję, że dotarłeś aż do tego momentu.\n\nDalszy ciąg czeka w pierwszym komentarzu. 👇\nJeśli nie pojawił się od razu, kliknij „Pokaż wszystkie komentarze".\nJeśli chcesz poznać ciąg dalszy, zostaw lajka i napisz „Tak".'],
   p2='❤️ Dziękuję za przeczytanie! Jeśli chcesz poznać zakończenie, zostaw lajka i napisz „Tak" 👇'),
 'uk':dict(rx='^(uk|ua|ukr|ukrainian|украинский|українська|укр.*)$',p1=['❤️ Дякую, що дочитали до цього моменту.\n\nПродовження чекає в першому коментарі. 👇\nЯкщо коментар не з\'явився одразу, натисніть «Показати всі коментарі».\nЯкщо хочете дізнатися, що було далі, поставте лайк і напишіть «Так».'],
   p2='❤️ Дякую, що дочитали! Якщо готові дізнатися фінал, поставте лайк і напишіть «Так» 👇'),
 'es':dict(rx='^(es|esp|spanish|español|espanol|испанский|испа.*)$',p1=['❤️ Gracias por acompañar esta historia hasta aquí.\n\nLa continuación te espera en el primer comentario. 👇\nSi no aparece de inmediato, toca "Ver todos los comentarios".\nSi quieres saber qué pasó después, deja un like y escribe "Sí".'],
   p2='❤️ ¡Gracias por leer! Si quieres conocer el final, deja un like y escribe "Sí" 👇'),
}
LANGNAME={'ru':'Russian','en':'English','pl':'Polish','uk':'Ukrainian','es':'Spanish'}
NAMES={"ge":"Georgian","gr":"Greek","cz":"Czech","se":"Swedish","dk":"Danish","ee":"Estonian","am":"Armenian","by":"Belarusian","kz":"Kazakh","pt":"Portuguese","portuguese":"Portuguese","it":"Italian","italian":"Italian","de":"German","german":"German","germany":"German","fr":"French","french":"French","france":"French","ro":"Romanian","romanian":"Romanian","romunian":"Romanian","tr":"Turkish","turkish":"Turkish","cs":"Czech","czech":"Czech","bg":"Bulgarian","bulgarian":"Bulgarian","hu":"Hungarian","hungarian":"Hungarian","hungerian":"Hungarian","ka":"Georgian","georgian":"Georgian","hy":"Armenian","armenian":"Armenian","sr":"Serbian","serbian":"Serbian","el":"Greek","greek":"Greek","nl":"Dutch","dutch":"Dutch","sk":"Slovak","slovak":"Slovak","hr":"Croatian","croatian":"Croatian","lt":"Lithuanian","lv":"Latvian","et":"Estonian","fi":"Finnish","sv":"Swedish","da":"Danish","no":"Norwegian","kk":"Kazakh","az":"Azerbaijani","uz":"Uzbek","he":"Hebrew","ar":"Arabic","be":"Belarusian"}
def lit(s): return json.dumps(s,ensure_ascii=False)
def pick(arr): return '={{ ['+', '.join(lit(x) for x in arr)+'][ $now.toMillis() % '+str(len(arr))+' ] }}' if len(arr)>1 else '='+arr[0]

SYS=('You adapt two short social-media call-to-action blocks into the target language. Output ONLY a JSON object {"cta_part1":"...","cta_part2":"..."} with no markdown and no comments.\nRules:\n- Translate naturally into the target language, as a native editor would write it, not word by word.\n- Keep every emoji exactly as many times and in the same places (❤️ at the start, 👇 where it is).\n- Keep the line structure of cta_part1 exactly: 5 lines with one empty line after the first line.\n- Keep all four meaning steps of cta_part1: thanks; where the continuation is (first comment); what to do if the comment is not visible (tap "Show all comments" - use the real Facebook UI wording of the target language); ask to leave a like and write the confirmation word. The word «Да» (Yes) must become the natural short word for Yes in the target language, in quotation marks of that language.\n- cta_part2 is one line, same idea (ready for the ending: like and write Yes), ends with 👇.\n- No links, no hashtags, no foreign scripts, no explanations.')
SCHEMA=json.dumps({'type':'object','additionalProperties':False,'required':['cta_part1','cta_part2'],'properties':{'cta_part1':{'type':'string'},'cta_part2':{'type':'string'}}})
_T="($json.output||[]).find(o=>o.type==='message').content.find(c=>c.type==='output_text').text"
TXT="(()=>{const t="+_T+";return typeof t==='string'?JSON.parse(t):t})()"

def build():
    w=WF('LEGO · cta.da [std]')
    w.add(trigger())
    w.add(setn('In',[('story','={{ $json.story }}','object'),('lang_raw',"={{ String($json.lang||'').trim() }}",'string'),
      ('lang_l',"={{ String($json.lang||'').trim().toLowerCase() }}",'string'),('mode',"={{ String($json.mode||'da').trim().toLowerCase() }}",'string'),
      ('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(ifn('Input OK?',[cond("={{ typeof $json.story }}",'equals','object'),cond('={{ $json.lang_raw }}','notEmpty'),cond('={{ $json.mode }}','equals','da')]))
    w.add(setn('CTA Fail',[('ok','={{ false }}','boolean'),('mode','da','string'),
      ('meta',"={{ { module:'cta.da', error:'нужны story, lang и mode=da', duration_s:null } }}",'object')],keep=False))
    w.add(switch('Language',[(k,[cond('={{ $json.lang_l }}','regex',v['rx'])]) for k,v in DICT.items()]))
    for k,v in DICT.items():
        w.add(setn('Dict '+k,[('lang_key',k,'string'),('language',LANGNAME[k],'string'),
            ('cta_part1',pick(v['p1']),'string'),('cta_part2','='+v['p2'],'string'),('source','dict','string'),('da_present','={{ true }}','boolean'),('warning','','string')]))
    w.add(setn('Prep LLM',[('lang_key',"={{ $json.lang_l.slice(0,2) }}",'string'),
      ('language','={{ ('+json.dumps(NAMES)+")[$json.lang_l] || $json.lang_raw }}",'string'),
      ('seed1','='+DICT['ru']['p1'][0],'string'),('seed2','='+DICT['ru']['p2'],'string')]))
    w.add(openai('Da AI','gpt-5.6-luna',SYS,"=Target language: {{ $json.language }}\n\ncta_part1 (Russian template):\n{{ $json.seed1 }}\n\ncta_part2 (Russian template):\n{{ $json.seed2 }}",schema=SCHEMA,schema_name='cta_da',max_tokens=3000))
    w.add(setn('Parse AI',[('x1',"={{ "+TXT+".cta_part1.replace(/\\r\\n?/g,'\\n').trim() }}",'string'),
      ('x2',"={{ "+TXT+".cta_part2.replace(/\\r\\n?/g,'\\n').trim() }}",'string'),
      ('tokens',"={{ $json.usage?.total_tokens || 0 }}",'number')],keep=False,err='continueErrorOutput'))
    P="$('Prep LLM').first().json"
    w.add(ifn('LLM format OK?',[cond('={{ $json.x1 }}','contains','👇'),cond('={{ $json.x1 }}','contains','❤'),cond('={{ $json.x2 }}','contains','👇'),
      cond("={{ $json.x1.split('\\n').filter(s=>s.trim()).length }}",'gte',3,'number'),cond('={{ $json.x1.length }}','lte',700,'number'),
      cond('={{ $json.x2.length }}','lte',300,'number'),cond('={{ $json.x2.length }}','gte',15,'number'),
      cond("={{ $json.x1+' '+$json.x2 }}",'notRegex','https?:\\/\\/|www\\.')]))
    w.add(ifn('Cyrillic OK?',[cond('={{ '+P+'.language }}','regex','^(Russian|Ukrainian|Bulgarian|Serbian|Macedonian|Belarusian|Kazakh)'),
      cond("={{ $json.x1+' '+$json.x2 }}",'notRegex','[\\u0400-\\u04FF]')],'or'))
    w.add(ifn('CJK OK?',[cond('={{ '+P+'.language }}','regex','^(Chinese|Japanese|Korean)'),
      cond("={{ $json.x1+' '+$json.x2 }}",'notRegex','[\\u3040-\\u30ff\\u3400-\\u4dbf\\u4e00-\\u9fff\\uac00-\\ud7af]')],'or'))
    w.add(setn('Use LLM',[('lang_key','={{ '+P+'.lang_key }}','string'),('language','={{ '+P+'.language }}','string'),('cta_part1','={{ $json.x1 }}','string'),('cta_part2','={{ $json.x2 }}','string'),
      ('source','llm','string'),('da_present','={{ true }}','boolean'),('warning','','string')],keep=False))
    w.add(setn('Keep text CTA',[('lang_key','={{ '+P+'.lang_key }}','string'),('language','={{ '+P+'.language }}','string'),
      ('cta_part1','={{ String($("In").first().json.story.cta_part1||"").trim() }}','string'),('cta_part2','={{ String($("In").first().json.story.cta_part2||"").trim() }}','string'),
      ('source','keep_text_cta','string'),('da_present','={{ false }}','boolean'),('warning','llm_invalid_or_failed','string')],keep=False))
    w.add(setn('CTA Out',[('c1',"={{ $json.cta_part1.includes('👇') ? $json.cta_part1.trim() : $json.cta_part1.trim()+' 👇' }}",'string'),
      ('c2',"={{ $json.cta_part2.includes('👇') ? $json.cta_part2.trim() : $json.cta_part2.trim()+' 👇' }}",'string')]))
    w.add(setn('Result',[('ok',"={{ !!$json.c1 && !!$json.c2 }}",'boolean'),('mode','da','string'),('lang','={{ $json.language }}','string'),
      ('cta_part1','={{ $json.c1 }}','string'),('cta_part2','={{ $json.c2 }}','string'),('comment_tail','={{ $json.c2 }}','string'),
      ('part3_label',"={{ String($('In').first().json.story.part3_label||'') }}",'string'),
      ('meta',"={{ { module:'cta.da', source:$json.source, da_present:$json.da_present, model:$json.source==='llm'?'gpt-5.6-luna':null, duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, lang_key:$json.lang_key, warning:$json.warning||null, error:($json.c1&&$json.c2)?null:'пустой призыв' } }}",'object')],keep=False))
    w.link('Start','In'); w.link('In','Input OK?'); w.link('Input OK?','Language',0); w.link('Input OK?','CTA Fail',1)
    for i,k in enumerate(DICT): w.link('Language','Dict '+k,i); w.link('Dict '+k,'CTA Out')
    w.link('Language','Prep LLM',len(DICT)); w.link('Prep LLM','Da AI')
    w.link('Da AI','Parse AI',0); w.link('Da AI','Keep text CTA',1)
    w.link('Parse AI','LLM format OK?',0); w.link('Parse AI','Keep text CTA',1)
    w.link('LLM format OK?','Cyrillic OK?',0); w.link('LLM format OK?','Keep text CTA',1)
    w.link('Cyrillic OK?','CJK OK?',0); w.link('Cyrillic OK?','Keep text CTA',1)
    w.link('CJK OK?','Use LLM',0); w.link('CJK OK?','Keep text CTA',1)
    w.link('Use LLM','CTA Out'); w.link('Keep text CTA','CTA Out'); w.link('CTA Out','Result')
    w.add(sticky('Sticky','LEGO cta.da [std]: только стандартные ноды (Set/IF/Switch/OpenAI), Code и HTTP нет.\nВход {story, lang, mode:"da"}; выход {ok,mode,lang,cta_part1,cta_part2,comment_tail,part3_label,meta}.'))
    return w
if __name__=='__main__':
    print(deploy(build(),key='cta.da'))
