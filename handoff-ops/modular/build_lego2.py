# LEGO этап 2: модули CTA (cta.da, cta.discussion) + подключение в оркестратор gbg0frW7DPmlmYoq.
# Только НОВЫЕ workflow «LEGO · …». Источники (MjMH0 / b9cr / disc_nodes.py) читаются GET-ом, не меняются.
# Модули ничего не пишут наружу: только code/if/http→api.openai.com.
# Запуск: python3 build_lego2.py  (повтор: бэкап + PUT своих workflow по id из lego_ids.json)
import sys,json,copy,uuid,os,time,re
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/fbr/v2')
from n8n import req
from common import code,subtrig,check
import disc_nodes
D='/home/user/ops/modular'; IDS=D+'/lego_ids.json'
OAI={'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}
MODEL='gpt-5.6-luna'

# --- источник «Да»: узел Code in JavaScript2 (запасные пакеты T) и langKey из Assemble Outputs2 в MjMH0
src=req('GET','/api/v1/workflows/MjMH0iRoOzuJbLej'); SRC_UPD=src['updatedAt']
snd={n['name']:n for n in src['nodes']}
_a=snd['Assemble Outputs2']['parameters']['jsCode']
LANGKEY_JS=_a[_a.index('const _NAMES'):_a.index('\n',_a.index('const langKey = '))]
assert 'const langKey' in LANGKEY_JS
NAMES_JSON=json.dumps(disc_nodes.NAMES,ensure_ascii=False)

# ---------------------------------------------------------------- cta.da
DA_IN_JS="""// LEGO cta.da вход: {story, lang, mode:'da'}. Без внешних записей.
const j = $input.first().json || {};
const story = j.story || j.body?.story;
if (!story || typeof story !== 'object') throw new Error('cta.da: нет входа {story}');
const langRaw = String(j.lang || j.body?.lang || '').trim();
if (!langRaw) throw new Error('cta.da: нет входа lang');
const mode = String(j.mode || 'da').trim().toLowerCase();
if (mode !== 'da') throw new Error('cta.da: mode должен быть da, пришло ' + mode);
%s
const key = langKey(langRaw) || langRaw.toLowerCase().slice(0, 2);
const NAMES = %s;
const language = NAMES[langRaw.toLowerCase()] || NAMES[key] || langRaw;
// Запасные пакеты «Да» (из Code in JavaScript2 генератора 4parts MjMH0; без подстановки имени героя: «историю Анна» ломало падеж)
const T = {
  ru: { p1: [
      '❤️ Спасибо, что дочитали эту часть истории.\\n\\nПродолжение ждёт вас в первом комментарии. 👇\\nЕсли комментарий не появился сразу, нажмите «Показать все комментарии».\\nЕсли хотите узнать, что было дальше, поставьте лайк и напишите «Да».',
      '❤️ Спасибо, что остались до самого напряжённого момента.\\n\\nПродолжение уже в первом комментарии. 👇\\nЕсли его не видно, нажмите «Показать все комментарии».\\nХотите финал — поставьте лайк и напишите «Да».'],
    p2: '❤️ Спасибо, что дочитали! Если готовы узнать финал, поставьте лайк и напишите «Да» 👇' },
  en: { p1: [
      '❤️ Thank you for staying with this story this far.\\n\\nThe continuation is waiting in the first comment. 👇\\nIf it does not appear right away, tap "Show all comments."\\nIf you want to know what happened next, leave a like and write "Yes" below.',
      '❤️ Thank you for reading up to this moment.\\n\\nThe rest is already in the first comment. 👇\\nIf you cannot see it, tap "Show all comments."\\nWant the ending? Leave a like and write "Yes".'],
    p2: '❤️ Thank you for reading! If you are ready for the ending, leave a like and write "Yes" 👇' },
  pl: { p1: ['❤️ Dziękuję, że dotarłeś aż do tego momentu.\\n\\nDalszy ciąg czeka w pierwszym komentarzu. 👇\\nJeśli nie pojawił się od razu, kliknij „Pokaż wszystkie komentarze".\\nJeśli chcesz poznać ciąg dalszy, zostaw lajka i napisz „Tak".'],
    p2: '❤️ Dziękuję za przeczytanie! Jeśli chcesz poznać zakończenie, zostaw lajka i napisz „Tak" 👇' },
  uk: { p1: ['❤️ Дякую, що дочитали до цього моменту.\\n\\nПродовження чекає в першому коментарі. 👇\\nЯкщо коментар не з\\'явився одразу, натисніть «Показати всі коментарі».\\nЯкщо хочете дізнатися, що було далі, поставте лайк і напишіть «Так».'],
    p2: '❤️ Дякую, що дочитали! Якщо готові дізнатися фінал, поставте лайк і напишіть «Так» 👇' },
  es: { p1: ['❤️ Gracias por acompañar esta historia hasta aquí.\\n\\nLa continuación te espera en el primer comentario. 👇\\nSi no aparece de inmediato, toca "Ver todos los comentarios".\\nSi quieres saber qué pasó después, deja un like y escribe "Sí".'],
    p2: '❤️ ¡Gracias por leer! Si quieres conocer el final, deja un like y escribe "Sí" 👇' }
};
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
const pack = T[key];
const seed1 = pick(T.ru.p1), seed2 = T.ru.p2;
return [{ json: { t0: Date.now(), story, lang_raw: langRaw, lang_key: key, language, need_llm: !pack,
  cta_part1: pack ? pick(pack.p1) : '', cta_part2: pack ? pack.p2 : '', source: pack ? 'dict' : 'pending_llm', seed1, seed2 } }];
""" % (LANGKEY_JS,NAMES_JSON)

DA_AI_IN_JS="""// запрос перевода шаблона «Да» на язык истории (только для языков вне словаря)
const a = $('CTA In').first().json;
const SYS = 'You adapt two short social-media call-to-action blocks into the target language. Output ONLY a JSON object {"cta_part1":"...","cta_part2":"..."} with no markdown and no comments.\\nRules:\\n- Translate naturally into the target language, as a native editor would write it, not word by word.\\n- Keep every emoji exactly as many times and in the same places (❤️ at the start, 👇 where it is).\\n- Keep the line structure of cta_part1 exactly: 5 lines with one empty line after the first line.\\n- Keep all four meaning steps of cta_part1: thanks; where the continuation is (first comment); what to do if the comment is not visible (tap "Show all comments" - use the real Facebook UI wording of the target language); ask to leave a like and write the confirmation word. The word «Да» (Yes) must become the natural short word for Yes in the target language, in quotation marks of that language.\\n- cta_part2 is one line, same idea (ready for the ending: like and write Yes), ends with 👇.\\n- No links, no hashtags, no foreign scripts, no explanations.';
const user = 'Target language: ' + a.language + '\\n\\ncta_part1 (Russian template):\\n' + a.seed1 + '\\n\\ncta_part2 (Russian template):\\n' + a.seed2;
return [{ json: { body: { model: '%s', max_output_tokens: 3000, input: [ { role: 'system', content: SYS }, { role: 'user', content: user } ] } } }];
""" % MODEL

DA_OUT_JS="""// LEGO cta.da выход: {ok, mode, lang, cta_part1, cta_part2, comment_tail, part3_label, meta}
const a = $('CTA In').first().json;
const story = a.story;
const CJK = /[\\u3040-\\u30ff\\u3400-\\u4dbf\\u4e00-\\u9fff\\uac00-\\ud7af]/;
function textOf(r) { try { return (r.output || []).filter(o => o.type === 'message').map(o => (o.content || []).map(c => c.text || '').join('')).join('\\n'); } catch (e) { return ''; } }
const ensureArrow = (t) => {
  t = String(t || '').trim();
  if (t.includes('👇')) return t;
  const lines = t.split('\\n'); const idx = lines.findIndex((l, i) => i > 0 && l.trim().length > 0);
  if (idx > 0) { lines[idx] = lines[idx].trimEnd() + ' 👇'; return lines.join('\\n'); }
  return t + ' 👇';
};
let c1 = a.cta_part1, c2 = a.cta_part2, source = a.source, model = null, tokens = 0, warn = null, daPresent = true;
if (a.need_llm) {
  let ai = null; try { ai = $('Da AI').first().json; } catch (e) {}
  let ok = false;
  if (ai && !ai.error) {
    tokens = (ai.usage && ai.usage.total_tokens) || 0; model = ai.model || '%s';
    let t = textOf(ai).replace(/^```[a-z]*\\n?/i, '').replace(/```$/, '').trim();
    let o = null; try { o = JSON.parse(t); } catch (e) { const m = t.match(/\\{[\\s\\S]*\\}/); if (m) { try { o = JSON.parse(m[0]); } catch (e2) {} } }
    if (o && typeof o.cta_part1 === 'string' && typeof o.cta_part2 === 'string') {
      const x1 = o.cta_part1.replace(/\\r\\n?/g, '\\n').trim(), x2 = o.cta_part2.replace(/\\r\\n?/g, '\\n').trim();
      const cjkLang = /^(chinese|japanese|korean)/i.test(a.language);
      const bad = [];
      if (x1.split('\\n').filter(s => s.trim()).length < 3) bad.push('cta1_lines');
      if (!x1.includes('👇') || !x1.includes('❤')) bad.push('cta1_emoji');
      if (!x2.includes('👇')) bad.push('cta2_emoji');
      if (x1.length > 700 || x2.length > 300 || x2.length < 15) bad.push('len');
      if (/https?:\\/\\/|www\\./i.test(x1 + x2)) bad.push('url');
      if (!cjkLang && CJK.test(x1 + x2)) bad.push('cjk');
      if (!/^(russian|ukrainian|bulgarian|serbian|macedonian|belarusian|kazakh)/i.test(a.language) && /[\\u0400-\\u04FF]/.test(x1 + x2)) bad.push('cyrillic');
      if (!bad.length) { c1 = x1; c2 = x2; source = 'llm'; ok = true; } else warn = 'llm_invalid: ' + bad.join(',');
    } else warn = 'llm_unparsable';
  } else warn = 'llm_failed: ' + String((ai && ai.error && (ai.error.message || JSON.stringify(ai.error))) || 'no response').slice(0, 200);
  if (!ok) { // запасной вариант: призыв из TEXT-модуля на языке истории, но БЕЗ «Да»
    c1 = String(story.cta_part1 || '').trim(); c2 = String(story.cta_part2 || '').trim(); source = 'keep_text_cta'; daPresent = false;
  }
}
c1 = ensureArrow(c1); c2 = ensureArrow(c2);
const ok = !!c1 && !!c2;
return [{ json: {
  ok, mode: 'da', lang: a.language,
  cta_part1: c1, cta_part2: c2, comment_tail: c2, part3_label: String(story.part3_label || ''),
  meta: { module: 'cta.da', source, da_present: daPresent, model, tokens, duration_s: Math.round((Date.now() - a.t0) / 100) / 10, lang_key: a.lang_key, warning: warn, error: ok ? null : 'пустой призыв' }
} }];
""" % MODEL

def build_da():
    ai={'name':'Da AI','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[1000,200],'credentials':{'openAiApi':OAI},
        'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput',
        'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':120000}}}
    need={'name':'Need LLM?','type':'n8n-nodes-base.if','typeVersion':2.2,'position':[400,0],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':'n1','leftValue':'={{ $json.need_llm }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}}}
    nodes=[subtrig('Start',-200,0),code('CTA In',DA_IN_JS,100,0),need,code('Da Input',DA_AI_IN_JS,700,200),ai,code('CTA Out',DA_OUT_JS,1300,0),
      {'name':'Sticky LEGO','type':'n8n-nodes-base.stickyNote','typeVersion':1,'position':[-220,-340],'parameters':{'width':620,'height':260,'content':'## LEGO · cta.da\nВход: {story, lang, mode:"da"} → выход {ok, mode, lang, cta_part1, cta_part2, comment_tail, part3_label, meta}.\nПризыв «лайк + Да» (логика Code in JavaScript2 / Select CTA «original» из 4parts MjMH0).\nЯзыки ru/en/pl/uk/es — из словаря без LLM; остальные — перевод шаблона через OpenAI (gpt-5.6-luna), при сбое — призыв из TEXT без «Да» (meta.da_present=false).\nНичего не пишет в WP/FB/Baserow.'}}]
    c=lambda a,b,i=0:{'node':b,'type':'main','index':i}
    conns={'Start':{'main':[[c(0,'CTA In')]]},'CTA In':{'main':[[c(0,'Need LLM?')]]},
           'Need LLM?':{'main':[[c(0,'Da Input')],[c(0,'CTA Out')]]},'Da Input':{'main':[[c(0,'Da AI')]]},'Da AI':{'main':[[c(0,'CTA Out')]]}}
    return {'name':'LEGO · cta.da','nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','executionTimeout':600,'callerPolicy':'workflowsFromSameOwner'}}

# ---------------------------------------------------------------- cta.discussion
DISC_IN_JS="""// LEGO cta.discussion вход: {story, lang, mode:'discussion'}. Заменяет Assemble Base генератора b9cr (только то, что нужно блоку споров).
const j = $input.first().json || {};
const story = j.story || j.body?.story;
if (!story || typeof story !== 'object') throw new Error('cta.discussion: нет входа {story}');
const lang = String(j.lang || j.body?.lang || '').trim();
if (!lang) throw new Error('cta.discussion: нет входа lang');
const mode = String(j.mode || 'discussion').trim().toLowerCase();
if (mode !== 'discussion') throw new Error('cta.discussion: mode должен быть discussion, пришло ' + mode);
const clean = (str) => String(str || '').replace(/\\r\\n?/g, '\\n').replace(/[ \\t]+\\n/g, '\\n').replace(/\\n{3,}/g, '\\n\\n').trim();
const part1 = clean(story.part1), part2 = clean(story.part2);
if (!part1 || !part2) throw new Error('cta.discussion: пустые part1/part2');
const cta1 = clean(story.cta_part1).replace(/\\n{2,}/g, '\\n');   // одной «строкой-абзацем», чтобы страховка по «лайк» заменяла её целиком
const headline = clean(story.headline);
const text = headline + '\\n\\n' + part1.replace(/\\n{2,}/g, '\\n') + (cta1 ? '\\n\\n' + cta1 : '');
return [{ json: { t0: Date.now(), story, lang_raw: lang, text, headline, part1, part2,
  part2_label: clean(story.part2_label) || 'PART 2', part3_label: clean(story.part3_label) || 'PART 3' } }];
"""
DISC_OUT_JS="""// LEGO cta.discussion выход: {ok, mode, lang, cta_part1, cta_part2, comment_tail, part3_label, meta}
const j = $json || {};
const a = $('CTA In').first().json;
const story = a.story;
const block = String(j.discussion_block || '').trim();
const status = j.discussion_status || 'fallback';
// пост: если страховка заменила «лайк»-призыв — берём её (последний абзац текста поста), иначе призыв из TEXT
let cta1 = String(story.cta_part1 || '').trim();
if (j.post_cta_replaced) { const ch = String(j.text || '').split('\\n\\n'); cta1 = ch[ch.length - 1]; }
// метка ЧАСТЬ 3 с «ФИНАЛ» — последняя строка comment_text (её строит код по словарю FINAL)
const lines = String(j.comment_text || '').split('\\n');
const p3 = block ? lines[lines.length - 1].trim() : String(story.part3_label || '').trim();
const tailsSet = !!j.discussion_tails_set;
const warn = [];
if (status === 'fallback') warn.push('ИИ не дал блок за 2 попытки: комментарий без призыва');
if (status === 'soft') warn.push('блок принят «мягко» (не все проверки)');
if (block && !tailsSet) warn.push('нет TAILS/FINAL для языка ' + j.discussion_lang + ': 2 финальные фразы и «ФИНАЛ» не добавлены (автоперевод не делается)');
return [{ json: {
  ok: true, mode: 'discussion', lang: j.discussion_lang || a.lang_raw,
  cta_part1: cta1, cta_part2: block, comment_tail: block, part3_label: p3,
  meta: { module: 'cta.discussion', status, degraded: status === 'fallback', attempts: j.discussion_attempts, reasons: j.discussion_reasons, tokens: j.discussion_tokens,
          tails_set: tailsSet, post_cta_replaced: !!j.post_cta_replaced, comment_breaks: j.comment_breaks, model: '%s',
          duration_s: Math.round((Date.now() - a.t0) / 100) / 10, warning: warn.length ? warn.join('; ') : null, error: null }
} }];
""" % MODEL
DISC_FAIL_JS="""// LEGO cta.discussion: ошибка в сборке блока
const a = (() => { try { return $('CTA In').first().json; } catch (e) { return {}; } })();
const j = $json || {}; let msg = j.error; if (msg && typeof msg === 'object') msg = msg.message || JSON.stringify(msg);
return [{ json: { ok: false, mode: 'discussion', lang: a.lang_raw || null, cta_part1: '', cta_part2: '', comment_tail: '', part3_label: '', meta: { module: 'cta.discussion', error: String(msg || 'ошибка сборки блока').slice(0, 500) } } }];
"""
def build_disc():
    inp=disc_nodes.INPUT_JS
    assert "$('Assemble Base').first().json" in inp and "$('Edit Fields4').first().json.lang" in inp
    inp=inp.replace("$('Assemble Base')","$('CTA In')").replace("$('Edit Fields4').first().json.lang","$('CTA In').first().json.lang_raw")
    mg=disc_nodes.MERGE_JS
    assert "$('Assemble Base').first().json" in mg and "discussion_status: status," in mg
    mg=mg.replace("$('Assemble Base')","$('CTA In')").replace("discussion_status: status,","discussion_status: status, discussion_tails_set: !!(block && TAILS[lang]), discussion_lang: lang,")
    assert 'Assemble Base' not in inp and 'Assemble Base' not in mg and 'Edit Fields4' not in inp+mg
    nodes=disc_nodes.build_nodes(0,0,OAI)
    for n in nodes:
        if n['name']=='Discussion Input': n['parameters']['jsCode']=inp
        if n['name']=='Assemble Outputs2': n['parameters']['jsCode']=mg
        n['position']=[n['position'][0]+300,n['position'][1]]
        n['id']=str(uuid.uuid4())
    nodes+=[subtrig('Start',-200,0),code('CTA In',DISC_IN_JS,100,0),code('CTA Out',DISC_OUT_JS,2200,0),code('CTA Fail',DISC_FAIL_JS,2200,300),
      {'name':'Sticky LEGO','type':'n8n-nodes-base.stickyNote','typeVersion':1,'position':[-220,-340],'parameters':{'width':700,'height':260,'content':'## LEGO · cta.discussion\nВход: {story, lang, mode:"discussion"} → выход {ok, mode, lang, cta_part1, cta_part2, comment_tail, part3_label, meta}.\nБлок «У каждого своя правда» — копия узлов Discussion* из b9cr (disc_nodes.py: промпт v9, проверки, TAILS/FINAL по языкам).\n2 финальные фразы и «ФИНАЛ» — из словарей TAILS/FINAL; для языка без записи не добавляются, автоперевода нет.\nНичего не пишет в WP/FB/Baserow, из внешнего — только api.openai.com.'}}]
    c=lambda b,i=0:{'node':b,'type':'main','index':i}
    conns=copy.deepcopy(disc_nodes.CONN)
    conns['Start']={'main':[[c('CTA In')]]}; conns['CTA In']={'main':[[c('Discussion Input')]]}
    conns['Assemble Outputs2']={'main':[[c('Disc Out')],[c('CTA Fail')]]}
    for n in nodes:
        if n['name']=='CTA Out': n['name']='Disc Out'
    conns['Disc Out']={'main':[[]]}
    # Disc Out внутри кода ссылается на 'CTA In' — это входной узел, имя остаётся
    return {'name':'LEGO · cta.discussion','nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','executionTimeout':600,'callerPolicy':'workflowsFromSameOwner'}}

# ---------------------------------------------------------------- оркестратор
CTA_PREP_JS="""// вход CTA-модуля: story из TEXT, lang из строки, режим из lego_pipelines.cta_mode
const t = $('TEXT module').first().json || {};
const p = $('Prep').first().json;
let lang = p.row && p.row.lang;
if (Array.isArray(lang)) lang = lang[0];
if (lang && typeof lang === 'object') lang = lang.value;
lang = String(lang || '').trim();
const mode = String(p.cfg.cta_mode || '').trim().toLowerCase();
const known = mode === 'da' || mode === 'discussion';
const run = t.ok === true && !!t.story && known;
return [{ json: { story: t.story || null, lang, mode, run_da: run && mode === 'da', run_disc: run && mode === 'discussion',
  skipped: run ? null : (t.ok === true ? ('cta_mode=' + (mode || 'пусто') + ': CTA пропущен') : 'text_failed') } }];"""
CTA_COLLECT_JS="""// сводит три ветки (da / discussion / пропуск) в один объект cta
let r = null, via = null;
for (const [n, m] of [['CTA da module', 'da'], ['CTA discussion module', 'discussion']]) { try { if ($(n).isExecuted) { r = $(n).first().json; via = m; } } catch (e) {} }
const prep = $('CTA Prep').first().json;
if (!r) return [{ json: { ok: null, skipped: prep.skipped || 'cta_mode не задан', mode: prep.mode } }];
if (!r || r.error || r.ok === undefined) return [{ json: { ok: false, mode: via, error: String((r && (r.error && (r.error.message || r.error))) || 'модуль CTA вернул пустой ответ').slice(0, 500) } }];
return [{ json: r }];"""
RESULT_JS="""// ответ теста: конфиг типа + TEXT + CTA; story_final = story с призывом из CTA-модуля
const t = $('TEXT module').first().json || {};
const cta = $('CTA Collect').first().json || {};
const p = $('Prep').first().json;
let story_final = t.story ? Object.assign({}, t.story) : null;
if (story_final && cta.ok === true) { story_final.cta_part1 = cta.cta_part1; story_final.cta_part2 = cta.cta_part2; if (cta.part3_label) story_final.part3_label = cta.part3_label; }
const ctaOk = cta.ok === true || cta.ok === null;
return [{ json: { type: p.cfg.name, cfg: p.cfg, text: t, cta, story_final, ok: t.ok === true && ctaOk } }];"""
def ifn(name,x,y,field):
    return {'name':name,'type':'n8n-nodes-base.if','typeVersion':2.2,'position':[x,y],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':'c1','leftValue':'={{ $json.%s }}'%field,'rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}}}
def exwf(name,x,y,wid):
    return {'name':name,'type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'position':[x,y],'onError':'continueRegularOutput',
            'parameters':{'source':'database','workflowId':{'__rl':True,'value':wid,'mode':'id'},'mode':'once','options':{'waitForSubWorkflow':True}}}
def patch_orch(cur,ids):
    nodes=[copy.deepcopy(n) for n in cur['nodes'] if n['name']!='CTA (stub)']
    nd={n['name']:n for n in nodes}
    for k in ['IMAGE (stub)','LAYOUT (stub)','PUBLISH (stub)','Result']: nd[k]['position'][0]+=1100
    nd['Result']['parameters']['jsCode']=RESULT_JS
    c=lambda b,i=0:{'node':b,'type':'main','index':i}
    x=1100
    nodes+=[code('CTA Prep',CTA_PREP_JS,x,0),ifn('CTA da?',x+220,0,'run_da'),exwf('CTA da module',x+440,-140,ids['cta.da']),
            ifn('CTA discussion?',x+440,120,'run_disc'),exwf('CTA discussion module',x+660,60,ids['cta.discussion']),
            {'name':'CTA skip','type':'n8n-nodes-base.noOp','typeVersion':1,'position':[x+660,240],'parameters':{},'notes':'cta_mode не da/discussion или TEXT не ok: CTA пропущен','notesInFlow':True},
            code('CTA Collect',CTA_COLLECT_JS,x+880,0)]
    conns=copy.deepcopy(cur['connections'])
    conns.pop('CTA (stub)',None)
    conns['TEXT module']={'main':[[c('CTA Prep')]]}
    conns['CTA Prep']={'main':[[c('CTA da?')]]}
    conns['CTA da?']={'main':[[c('CTA da module')],[c('CTA discussion?')]]}
    conns['CTA discussion?']={'main':[[c('CTA discussion module')],[c('CTA skip')]]}
    for k in ['CTA da module','CTA discussion module','CTA skip']: conns[k]={'main':[[c('CTA Collect')]]}
    conns['CTA Collect']={'main':[[c('IMAGE (stub)')]]}
    for n in nodes:
        if n['name']=='Sticky': n['parameters']['content']='## LEGO · orchestrator (test)\nТолько для тестов. POST /webhook/lego-orch-test {type, row}\n→ lego_pipelines(name=type) → TEXT (text_module_wf_id) → CTA по cta_mode (da → LEGO · cta.da, discussion → LEGO · cta.discussion, иначе пропуск) → JSON.\nIMAGE / LAYOUT / PUBLISH — заглушки, следующий этап.\nНичего не пишет в WP/FB/Baserow.'
    return nodes,conns

def put_own(key,wf,ids):
    check(wf['nodes'])
    if key in ids:
        wid=ids[key]; cur=req('GET','/api/v1/workflows/'+wid); assert cur['name'].startswith('LEGO · '),cur['name']
        json.dump(cur,open(f"/home/user/ops/backups/{wid}_{int(time.time())}_lego_pre.json",'w'),ensure_ascii=False)
        req('PUT','/api/v1/workflows/'+wid,wf)
    else:
        wid=req('POST','/api/v1/workflows',wf)['id']; ids[key]=wid
    json.dump(ids,open(IDS,'w'),indent=1)
    return wid

if __name__=='__main__':
    ids=json.load(open(IDS))
    put_own('cta.da',build_da(),ids); put_own('cta.discussion',build_disc(),ids)
    for k in ['cta.da','cta.discussion']:
        try: req('POST',f"/api/v1/workflows/{ids[k]}/activate"); print(k,ids[k],'active')
        except Exception as e: print(k,ids[k],'activate fail',str(e)[:200])
    # оркестратор: бэкап + проверка updatedAt перед PUT
    oid=ids['orchestrator']; cur=req('GET','/api/v1/workflows/'+oid); assert cur['name'].startswith('LEGO · '); upd=cur['updatedAt']
    json.dump(cur,open(f"/home/user/ops/backups/{oid}_{int(time.time())}_lego2_pre.json",'w'),ensure_ascii=False)
    nodes,conns=patch_orch(cur,ids); check(nodes)
    assert req('GET','/api/v1/workflows/'+oid)['updatedAt']==upd,'оркестратор изменён за время сборки'
    st={k:v for k,v in cur['settings'].items() if k in('executionOrder','executionTimeout','callerPolicy','saveDataSuccessExecution','saveDataErrorExecution','timezone')}
    r=req('PUT','/api/v1/workflows/'+oid,{'name':cur['name'],'nodes':nodes,'connections':conns,'settings':st})
    print('orchestrator updated',upd,'->',r['updatedAt'],'active',r.get('active'))
    try: req('POST',f"/api/v1/workflows/{oid}/activate"); print('orchestrator active')
    except Exception as e: print('activate:',str(e)[:150])
    print('MjMH0 updatedAt при чтении',SRC_UPD)
