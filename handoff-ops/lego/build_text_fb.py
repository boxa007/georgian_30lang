# LEGO · text.fb [std] — FB-статья: один длинный пост (~11 тыс. знаков) + комментарий-концовка. Порт «FB Story Writer» (Sergey 3.1 FB article) без CTA (CTA добавляют LEGO-модули cta.da / cta.discussion).
import sys,json,re; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
import build_luna6 as BL
LABEL=BL.LABEL
S='/tmp/claude-0/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88/scratchpad/'
sysmsg=open(S+'fb_sys.txt').read().lstrip('=')
# убрать блок CTA и подставить константы лимитов
a=sysmsg.index('=== CTA (поле cta'); b=sysmsg.index('=== КОММЕНТАРИЙ (поле comment')
sysmsg=sysmsg[:a]+sysmsg[b:]
rep={"{{ $('Edit Fields4').first().json.lang }}":"__LANG__",
 "{{ $('FB Limits').first().json.post_target_min_fmt }}":"10 500","{{ $('FB Limits').first().json.post_target_max_fmt }}":"11 500",
 "{{ $('FB Limits').first().json.post_paras_min }}":"30","{{ $('FB Limits').first().json.post_paras_max }}":"36",
 "{{ $('FB Limits').first().json.post_words_min }}":"1600","{{ $('FB Limits').first().json.post_words_max }}":"1900",
 "{{ $('FB Limits').first().json.comment_target_min_fmt }}":"__CMIN__","{{ $('FB Limits').first().json.comment_target_max_fmt }}":"__CMAX__",
 "{{ $('FB Limits').first().json.comment_max_fmt }}":"__CHARD__","{{ $('FB Limits').first().json.comment_paras_min }}":"8",
 "{{ $('FB Limits').first().json.comment_paras_max }}":"__CPAR__","{{ $('FB Limits').first().json.comment_para_len }}":"320",
 "{{ $('FB Limits').first().json.comment_words_min }}":"__CWMIN__","{{ $('FB Limits').first().json.comment_words_max }}":"__CWMAX__"}
for k,v in rep.items(): sysmsg=sysmsg.replace(k,v)
sysmsg=sysmsg.replace('Ответ уходит по строгой схеме из четырёх полей: narrator_gender, post, cta, comment. В post — только текст статьи. В cta — только блок перехода. В comment — только окончание статьи.','Ответ уходит по строгой схеме из трёх полей: narrator_gender, post, comment. В post — только текст статьи. В comment — только окончание статьи.')
sysmsg=sysmsg.replace('Все призывы — только в блоке перехода, в отдельном поле cta.','Призывы и блок перехода добавит система — не пиши их.')
assert '{{' not in sysmsg, re.findall(r'\{\{[^}]*\}\}',sysmsg)
SCHEMA={"type":"object","additionalProperties":False,"required":["narrator_gender","post","comment"],"properties":{"narrator_gender":{"type":"string","enum":["male","female"]},"post":{"type":"string"},"comment":{"type":"string"}}}
FIXSCHEMA={"type":"object","additionalProperties":False,"required":["post","comment"],"properties":{"post":{"type":"string"},"comment":{"type":"string"}}}
LIM=r"""
const LATIN = ['en','pl','es','de','fr','it','pt','ro','tr','cs','sk','nl','hu','lt','lv','et','hr','sl','sq','az','uz','id','ms','vi','fi','sv','da','no','nb','tl','sw','ca','eu','gl'];
const CYR = ['ru','uk','be','bg','sr','mk','kk','ky','tg','mn'];
const NAMES = { rus:'ru', russian:'ru', 'русский':'ru', eng:'en', english:'en', ge:'ka', geo:'ka', kat:'ka', georgian:'ka', 'ქართული':'ka', ua:'uk', ukr:'uk', ukrainian:'uk', 'українська':'uk', pol:'pl', polish:'pl', esp:'es', spanish:'es', ger:'de', german:'de', fre:'fr', french:'fr', ita:'it', italian:'it', por:'pt', portuguese:'pt', rom:'ro', romanian:'ro', tur:'tr', turkish:'tr', bulgarian:'bg', czech:'cs' };
const langCode = (raw) => { const r = String(raw || '').trim().toLowerCase(); return NAMES[r] || (r.length === 2 ? r : (NAMES[r.slice(0, 3)] || 'en')); };
const COMMENT_MAX_BY = { ru: 3600, en: 3800, ka: 1400 };
const limitsFor = (code) => { let cmax = COMMENT_MAX_BY[code]; if (!cmax) cmax = CYR.includes(code) ? 3600 : LATIN.includes(code) ? 3800 : 1400; return { POST_MIN: 9500, POST_MAX: 12500, COMMENT_MAX: cmax, COMMENT_MIN: Math.round(cmax * 0.45), cmin: Math.round(cmax * 0.78), cmax: Math.round(cmax * 0.94) }; };
const len = (s) => Array.from(String(s || '')).length;
const breaks = (s) => (String(s || '').match(/\n/g) || []).length;
const cleanT = (s) => String(s || '').replace(/\r\n?/g, '\n').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').replace(/\*\*/g, '').trim();
const problems = (story, L) => { const P = []; const lp = len(story.post), lc = len(story.comment);
  if (lp < L.POST_MIN) P.push({ f: 'post', why: 'короче нормы: ' + lp + ' знаков при норме ' + L.POST_MIN + '–' + L.POST_MAX + ' — ДОПИШИ сцены и диалоги (не пересказ)' });
  if (lp > L.POST_MAX) P.push({ f: 'post', why: 'длиннее нормы: ' + lp + ' знаков при максимуме ' + L.POST_MAX + ' — СОКРАТИ до 11 000 знаков (убери ' + (lp - 11000) + ' знаков), сохранив обрыв на многоточии' });
  if (lc > L.COMMENT_MAX) P.push({ f: 'comment', why: 'длиннее нормы: ' + lc + ' знаков при максимуме ' + L.COMMENT_MAX + ' — СОКРАТИ до ' + Math.round(L.COMMENT_MAX * 0.88) + ' знаков (убери ' + (lc - Math.round(L.COMMENT_MAX * 0.88)) + ' знаков: лишние повторы и описания), сохранив раскрытие и финал' });
  if (lc < L.COMMENT_MIN) P.push({ f: 'comment', why: 'слишком короткий: ' + lc + ' знаков, нужно минимум ' + L.COMMENT_MIN + ' — допиши раскрытие и развязку' });
  if (breaks(story.post) > 95) P.push({ f: 'post', why: 'больше 95 переводов строки (' + breaks(story.post) + '): склей короткие абзацы' });
  if (breaks(story.comment) > 95) P.push({ f: 'comment', why: 'больше 95 переводов строки: склей короткие абзацы' });
  return P; };
"""
IN_CODE=LIM+r"""
const j = $input.first().json || {}; const row = j.row || (j.body && j.body.row) || j;
const text = String(row['text-orig'] || row.text_original || '').slice(0, 14000);
let lang = row.lang; if (Array.isArray(lang)) lang = lang[0]; if (lang && typeof lang === 'object') lang = lang.value; lang = String(lang || '').trim();
if (!text || !lang) throw new Error('text.fb: нужны text-orig и lang');
const LABEL = __LABEL__; const label = LABEL[lang.toLowerCase()] || lang; const code = langCode(lang); const L = limitsFor(code);
const f = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
let sys = __SYS__; sys = sys.split('__LANG__').join(label).split('__CMIN__').join(f(L.cmin)).split('__CMAX__').join(f(L.cmax)).split('__CHARD__').join(f(L.COMMENT_MAX)).split('__CPAR__').join(String(Math.max(8, Math.round(L.cmax / 320)))).split('__CWMIN__').join(String(Math.round(L.cmin / 6.2))).split('__CWMAX__').join(String(Math.round(L.cmax / 6.2)));
return [{ json: { sys, user: 'ORIGINAL STORY:\n' + text, lang: label, lang_code: code, L, usage: { in: 0, out: 0 }, t0: Date.now(), text_original: text } }];
"""
MEASURE=LIM+r"""
// разбор ответа писателя / исправителя и замер; PREV — имя предыдущей ноды (S: In + писатель)
const J = (s) => { let t = String(s || '').trim().replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/, ''); const a = t.indexOf('{'), b = t.lastIndexOf('}'); if (a < 0 || b < a) throw new Error('нет JSON в ответе: ' + t.slice(0, 120)); return JSON.parse(t.slice(a, b + 1)); };
const TXT = (j) => { if (j.error) throw new Error('OpenAI: ' + String((j.error && j.error.message) || j.error).slice(0, 300)); if (j.status && j.status !== 'completed') throw new Error('ответ OpenAI не завершён: ' + j.status + ' ' + ((j.incomplete_details && j.incomplete_details.reason) || '')); const o = (j.output || []).find(x => x && x.type === 'message'); const c = o && (o.content || []).find(x => x && x.type === 'output_text'); if (!c || !c.text) throw new Error('пустой ответ модели'); return typeof c.text === 'string' ? c.text : JSON.stringify(c.text); };
const prev = __PREV__; const j = $input.first().json; const ctx = prev.ctx || prev; const u = j.usage || {}; ctx.usage = ctx.usage || { in: 0, out: 0 }; ctx.usage.in += Number(u.input_tokens || 0); ctx.usage.out += Number(u.output_tokens || 0);
const o = J(TXT(j)); let story = prev.story ? Object.assign({}, prev.story) : {};
for (const k of ['narrator_gender', 'post', 'comment']) if (typeof o[k] === 'string' && o[k].trim()) story[k] = cleanT(o[k]); else if (story[k] === undefined && o[k] !== undefined) story[k] = o[k];
if (!story.post || !story.comment) throw new Error('text.fb: модель не вернула post/comment');
const P = problems(story, ctx.L);
return [{ json: { ctx, story, need_fix: P.length ? 'да' : '', problems: P, lens: { post: len(story.post), comment: len(story.comment) } } }];
"""
FIXPREP=LIM+r"""
const p = $input.first().json; const L = p.ctx.L; const f = p.problems.map(x => '- поле ' + x.f + ': ' + x.why).join('\n');
const sys = 'Ты редактор вирусных историй для Facebook. Тебе дан готовый пост и комментарий (концовка). Исправь ТОЛЬКО перечисленные проблемы длины и формата, остальное сохрани: сюжет, героев, диалоги, стиль, язык (' + p.ctx.lang + '), грамматический род рассказчика. Пост обрывается многоточием «...» перед главным раскрытием — сохрани это. Не добавляй разметку, заголовки, призывы, метки частей. Верни оба поля целиком (то, что не нужно менять, верни без изменений). Абзацы разделяй пустой строкой.';
const user = 'ЛИМИТЫ (символы с пробелами): пост ' + L.POST_MIN + '–' + L.POST_MAX + ', комментарий ' + L.COMMENT_MIN + '–' + L.COMMENT_MAX + ', не больше 95 переводов строки в каждом.\nПРОБЛЕМЫ:\n' + f + '\n\nПОСТ:\n' + p.story.post + '\n\nКОММЕНТАРИЙ:\n' + p.story.comment;
return [{ json: { ctx: p.ctx, story: p.story, fix_sys: sys, fix_user: user } }];
"""
FINAL=LIM+r"""
const prev = __PREV__; const ctx = prev.ctx; const story = prev.story; const P = problems(story, ctx.L);
const hard = P.filter(x => /короче нормы|длиннее нормы|слишком короткий/.test(x.why)); 
const first = String(story.post).split(/\n+/)[0].replace(/^[«"—-]\s*/, '').slice(0, 118).trim();
const headline = first.length >= 20 ? first : String(story.post).slice(0, 118).trim();
const full = Object.assign({}, story, { headline, hero_name: '', part1: story.post, part2: story.comment, part3: '—', part4: '—', cta_part1: '', cta_part2: '', part2_label: '', part3_label: '', part4_label: '', final_badge: '', final_title: '', final_lead: '', final_quote: '', final_button: '', final_note: '', fb_only: true });
const cost = Math.round((ctx.usage.in * 0.1 + ctx.usage.out * 0.5) / 100) / 10000;
if (hard.length) return [{ json: { ok: false, story: null, meta: { module: 'text.fb', model: 'gpt-6-luna', duration_s: Math.round((Date.now() - ctx.t0) / 100) / 10, error: 'text.fb: лимиты после правок не выдержаны: ' + hard.map(x => x.f + ' ' + x.why).join('; ').slice(0, 300), usage: ctx.usage, cost_usd: cost } } }];
return [{ json: { ok: true, story: full, meta: { module: 'text.fb', model: 'gpt-6-luna', duration_s: Math.round((Date.now() - ctx.t0) / 100) / 10, error: null, lang_key: ctx.lang_code, usage: ctx.usage, cost_usd: cost, lens: { post: len(story.post), comment: len(story.comment) }, soft_warnings: P.map(x => x.f + ': ' + x.why).slice(0, 4) } } }];
"""
def build():
    w=WF('LEGO · text.fb [std]',timeout=1500)
    w.add(trigger())
    w.add(js('In',IN_CODE.replace('__LABEL__',json.dumps(LABEL,ensure_ascii=False)).replace('__SYS__',json.dumps(sysmsg,ensure_ascii=False)),'подстановка языка/лимитов в промпт и расчёт лимитов FB по языку — стандартной нодой не сделать',err='continueErrorOutput'))
    w.add(openai('Writer','gpt-6-luna','={{ $json.sys }}','={{ $json.user }}',SCHEMA,'fb_story',40000,'medium',err='continueErrorOutput',tries=2,timeout=900000))
    w.add(js('Measure1',MEASURE.replace('__PREV__',"$('In').first().json"),'разбор JSON ответа, замер символов и переводов строки — стандартной нодой не сделать',err='continueErrorOutput'))
    w.add(ifn('Fix1?',[cond('={{ $json.need_fix }}','notEmpty')]))
    w.add(js('FixPrep1',FIXPREP,'сбор запроса правки под найденные проблемы длины',err='continueErrorOutput'))
    w.add(openai('Fixer1','gpt-6-luna','={{ $json.fix_sys }}','={{ $json.fix_user }}',FIXSCHEMA,'fb_fix',40000,'medium',err='continueErrorOutput',tries=2,timeout=900000))
    w.add(js('Measure2',MEASURE.replace('__PREV__',"$('FixPrep1').first().json"),'разбор правки и повторный замер',err='continueErrorOutput'))
    w.add(ifn('Fix2?',[cond('={{ $json.need_fix }}','notEmpty')]))
    w.add(js('FixPrep2',FIXPREP,'сбор запроса второй правки',err='continueErrorOutput'))
    w.add(openai('Fixer2','gpt-6-luna','={{ $json.fix_sys }}','={{ $json.fix_user }}',FIXSCHEMA,'fb_fix',40000,'medium',err='continueErrorOutput',tries=2,timeout=900000))
    w.add(js('Measure3',MEASURE.replace('__PREV__',"$('FixPrep2').first().json"),'разбор второй правки и замер',err='continueErrorOutput'))
    w.add(js('Final1',FINAL.replace('__PREV__',"$('Measure1').first().json"),'сборка story и итог по лимитам',err='continueErrorOutput'))
    w.add(js('Final2',FINAL.replace('__PREV__',"$('Measure2').first().json"),'сборка story и итог по лимитам',err='continueErrorOutput'))
    w.add(js('Final3',FINAL.replace('__PREV__',"$('Measure3').first().json"),'сборка story и итог по лимитам',err='continueErrorOutput'))
    w.add(setn('Fail',[('ok','={{ false }}','boolean'),('story','={{ null }}','object'),('meta',"={{ { module:'text.fb', model:'gpt-6-luna', error:String($json.error?.message || $json.error || 'сбой text.fb').slice(0,300) } }}",'object')],keep=False))
    L=w.link
    L('Start','In'); L('In','Writer',0); L('In','Fail',1); L('Writer','Measure1',0); L('Writer','Fail',1)
    L('Measure1','Fix1?',0); L('Measure1','Fail',1); L('Fix1?','FixPrep1',0); L('Fix1?','Final1',1)
    L('FixPrep1','Fixer1',0); L('FixPrep1','Fail',1); L('Fixer1','Measure2',0); L('Fixer1','Fail',1)
    L('Measure2','Fix2?',0); L('Measure2','Fail',1); L('Fix2?','FixPrep2',0); L('Fix2?','Final2',1)
    L('FixPrep2','Fixer2',0); L('FixPrep2','Fail',1); L('Fixer2','Measure3',0); L('Fixer2','Fail',1)
    L('Measure3','Final3',0); L('Measure3','Fail',1)
    return w
if __name__=='__main__':
    w=build(); print('nodes',len(w.nodes)); print('deploy ->',deploy(w,key='text.fb'))
