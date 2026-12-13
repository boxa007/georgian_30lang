# LEGO · text.luna6.mp [std] — многопромптовая схема (промпты 00–14 из таблицы Baserow 978, правит менеджер)
import sys,json,re; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
import build_luna6 as BL
LABEL=BL.LABEL
PROMPTS_TABLE=978
STEPS=[  # (шаг, json?, max_tokens, effort по умолчанию, номер части для {{ПЛАН_ЧАСТИ}})
 ('00',True,16000,'medium',0),('01',True,5000,'low',0),('02',False,16000,'medium',1),('03',True,12000,'low',0),('04',True,3000,'low',0),
 ('05',False,16000,'medium',2),('06',True,12000,'low',0),('10',False,18000,'medium',3),('11',True,14000,'low',0),
 ('12',False,20000,'medium',4),('14',True,12000,'low',0),('15',True,26000,'medium',0),('13',True,6000,'low',0)]
WHY_S='подстановка токенов {{…}} в промпт из таблицы, выбор строки по языку, разбор ответа модели и проверки (язык, начало части, длина) — стандартной нодой не сделать'
HELP=r"""
const J = (s) => { let t = String(s || '').trim().replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/, ''); const a = t.indexOf('{'), b = t.lastIndexOf('}'); if (a < 0 || b < a) throw new Error('нет JSON в ответе: ' + t.slice(0, 120)); try { return JSON.parse(t.slice(a, b + 1)); } catch (e1) { let d = 0, q = false, esc = false; for (let i = a; i < t.length; i++) { const ch = t[i]; if (q) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') q = false; continue; } if (ch === '"') q = true; else if (ch === '{') d++; else if (ch === '}') { d--; if (d === 0) return JSON.parse(t.slice(a, i + 1).replace(/[\u0000-\u001f]/g, (c) => c === '\n' ? '\\n' : ' ')); } } throw e1; } };
const TXT = (j) => { if (j.error) throw new Error('OpenAI: ' + String((j.error && j.error.message) || j.error).slice(0, 300)); if (j.status && j.status !== 'completed') throw new Error('ответ OpenAI не завершён: ' + j.status + ' ' + ((j.incomplete_details && j.incomplete_details.reason) || '')); const o = (j.output || []).find(x => x && x.type === 'message'); const c = o && (o.content || []).find(x => x && x.type === 'output_text'); const t = c ? c.text : ''; if (!t) throw new Error('пустой ответ модели'); return typeof t === 'string' ? t : JSON.stringify(t); };
const addUsage = (ctx, j) => { const u = j.usage || {}; ctx.usage.in += Number(u.input_tokens || 0); ctx.usage.out += Number(u.output_tokens || 0); };
const clean = (t) => String(t || '').replace(/\r/g, '').replace(/^\s*(ЧАСТЬ|Часть|PART|Part)\s*\d+\s*[:.\-—]?\s*$/gm, '').replace(/\*\*/g, '').replace(/\n{3,}/g, '\n\n').trim();
const CYR = ['russian','ru','ukrainian','uk','ua','bulgarian','bg','belarusian','be','by','kazakh','kk','kz','serbian','sr'];
const badLang = (t, lang) => { const l = String(lang || '').toLowerCase(); const L = (String(t).match(/\p{L}/gu) || []); if (L.length < 40) return ''; const cnt = (re) => L.filter(ch => re.test(ch)).length;
  const cyr = cnt(/\p{Script=Cyrillic}/u) / L.length, geo = cnt(/\p{Script=Georgian}/u) / L.length, cjk = cnt(/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u) / L.length;
  if (CYR.includes(l)) return cyr >= 0.85 ? '' : 'кириллицы только ' + Math.round(cyr * 100) + '%';
  if (['georgian','ka','ge'].includes(l)) return geo >= 0.85 ? '' : 'грузинских букв только ' + Math.round(geo * 100) + '%';
  if (cjk > 0.02) return 'иероглифы в тексте'; if (cyr > 0.05) return 'кириллица ' + Math.round(cyr * 100) + '% в тексте не на кириллическом языке'; return ''; };
const startOk = (orig, neu) => { const n = (s) => String(s).replace(/\s+/g, ' ').trim(); const o = n(orig), m = n(neu); return m.startsWith(o.slice(0, Math.floor(o.length * 0.6))); };
const fill = (tpl, ctx, n) => { const R = ctx.rules || ''; let t = String(tpl).split('{{ПРАВИЛА}}').join(R);
  const plan = (ctx.osnova && ctx.osnova.parts && ctx.osnova.parts[n - 1]) ? ('События: ' + ctx.osnova.parts[n - 1].events + '\nОбрыв части (на чём заканчивается): ' + ctx.osnova.parts[n - 1].cliff) : '';
  const map = { 'ЯЗЫК': ctx.label, 'ИСХОДНИК': ctx.text_original, 'ОСНОВА': ctx.osnova ? JSON.stringify(ctx.osnova) : '', 'ЗАГОЛОВОК': ctx.title || '', 'ЧАСТЬ1': ctx.part1 || '', 'ЧАСТЬ2': ctx.part2 || '', 'ЧАСТЬ3': ctx.part3 || '', 'ЧАСТЬ4': ctx.part4 || '', 'ПЛАН_ЧАСТИ': plan, 'КОНЕЦ_ЧАСТИ1': String(ctx.part1 || '').slice(-900), 'КОНЕЦ_ЧАСТИ2': String(ctx.part2 || '').slice(-900), 'КОНЕЦ_ЧАСТИ3': String(ctx.part3 || '').slice(-900), 'ЗАМЕЧАНИЯ': ctx.qc_notes || '', 'СИД_КАТЕГОРИЯ': (ctx.seed && ctx.seed.cat) || '', 'СИД_ТЕКСТ': (ctx.seed && ctx.seed.text) || '' };
  for (const k of Object.keys(map)) t = t.split('{{' + k + '}}').join(String(map[k])); return t; };
const SEEDS = [ { cat: 'neutral', w: 20, t: ['Продолжение истории находится в первом комментарии. 👇','Вторая часть уже опубликована в первом комментарии. 👇','Оставшаяся часть истории находится в первом комментарии.','История продолжается в комментариях. 👇','Финальная часть опубликована в первом комментарии.','Остальная часть уже доступна в комментариях.','Продолжение размещено в первом комментарии.','Читайте дальше в комментариях. 👇','История продолжается в первом комментарии.'] },
  { cat: 'emotional', w: 15, t: ['❤️ Признаюсь честно, финал этой истории тронул меня до глубины души.\nПродолжение уже в первом комментарии. 👇','Честно говоря, я еще долго не мог прийти в себя после того, чем всё закончилось.\nПродолжение — в комментариях. 👇','После этого момента невозможно остаться равнодушным…\nПродолжение находится в первом комментарии. 👇','Иногда одна история может изменить взгляд на многие вещи.\nПродолжение находится в комментариях. 👇','После этих событий многое стало совсем другим…\nПродолжение находится в первом комментарии. 👇'] },
  { cat: 'gratitude', w: 20, t: ['❤️ Спасибо, что дочитали до этого момента.\nПродолжение уже ждет вас в первом комментарии. 👇','Спасибо, что уделили этой истории свое время.\nПродолжение находится в комментариях. 👇','Спасибо, что остались до самого интересного.\nПродолжение находится в первом комментарии. 👇','Я искренне благодарен каждому, кто дочитывает истории до конца.\nПродолжение уже ниже. 👇','Спасибо, что уделили несколько минут этой истории.\nПродолжение находится в комментариях. 👇','Спасибо за ваше время и интерес к этой истории.\nПродолжение находится в комментариях. 👇'] },
  { cat: 'intrigue', w: 15, t: ['Именно в этот момент всё пошло совсем не так…\nПродолжение уже в первом комментарии. 👇','То, что произошло дальше, никто не мог предвидеть.\nПродолжение находится в комментариях. 👇','Самое неожиданное произошло сразу после этого…\nПродолжение — в первом комментарии. 👇','Никто не ожидал такого поворота событий.\nПродолжение находится в комментариях. 👇','То, что случилось дальше, невозможно было объяснить сразу.\nПродолжение уже в первом комментарии. 👇'] } ];
const pickSeed = () => { let r = Math.random() * SEEDS.reduce((a, c) => a + c.w, 0); let ch = SEEDS[0]; for (const c of SEEDS) { if (r < c.w) { ch = c; break; } r -= c.w; } return { cat: ch.cat, text: ch.t[Math.floor(Math.random() * ch.t.length)] }; };
const prep = (ctx, step, n, cfg) => { const pr = ctx.prompts[step]; if (!pr) throw new Error('в таблице промптов нет активного шага ' + step); const prompt = fill(pr.prompt, ctx, n);
  const eff = ['low','medium','high'].includes(String(pr.effort || '').toLowerCase()) ? String(pr.effort).toLowerCase() : cfg.effort;
  return { model: String(pr.model || '').trim() || 'gpt-6-luna', effort: eff, max: cfg.max, prompt, step }; };
"""
def s_code(i):
    step,isjson,mx,eff,part=STEPS[i]
    nxt=STEPS[i]
    body=HELP
    if i==0:
        body+=r"""
const inn = $('In').first().json; const rows = ($('Read Prompts').first().json.results) || [];
if (!rows.length) throw new Error('таблица промптов пуста или недоступна');
const LABEL = __LABEL__; const lang = String(inn.lang || '').toLowerCase(); const label = LABEL[lang] || inn.lang;
const off = (v) => ['0','false','нет','no','off','выкл'].includes(String(v === undefined || v === null ? '1' : v).trim().toLowerCase());
const prompts = {}; let rules = '';
for (const r of rows) { const st = String(r.step || '').trim(); if (!st || off(r.active)) continue; const rl = String(r.lang || '').trim().toLowerCase(); if (rl && rl !== lang && rl !== String(label).toLowerCase()) continue;
  const rec = { prompt: String(r.prompt || ''), model: r.model, effort: r.effort, lang: rl }; if (st.toUpperCase() === 'RULES') { if (!rules || rl) rules = rec.prompt; } else if (!prompts[st] || rl) prompts[st] = rec; }
const ctx = { lang: inn.lang, label, text_original: String(inn.text_original || '').slice(0, 14000), prompts, rules: rules.split('{{ЯЗЫК}}').join(label), usage: { in: 0, out: 0 }, log: [], t0: inn.t0 };
if (!rules) throw new Error('в таблице нет строки RULES');
const req = prep(ctx, '00', 0, __CFG__); ctx.prompts_src = Object.keys(prompts).sort().join(',');
return [{ json: { ctx, req } }];
"""
    else:
        pstep,pjson,_,_,ppart=STEPS[i-1]
        prev="$('S%s').first().json"%pstep
        body+="\nconst P = %s; const ctx = P.ctx; const j = $input.first().json; addUsage(ctx, j); const raw = TXT(j);\n"%prev
        body+=PARSE[pstep]
        body+="\nconst req = prep(ctx, '%s', %d, __CFG__);\nreturn [{ json: { ctx, req } }];\n"%(step,part)
    return body.replace('__CFG__',json.dumps({'effort':eff,'max':mx})).replace('__LABEL__',json.dumps(LABEL,ensure_ascii=False))
PARSE={
'00':r"""
const o = J(raw); if (!o.parts || o.parts.length !== 4 || !o.conflict) throw new Error('анализ 00: нет conflict или 4 частей'); ctx.osnova = o; ctx.hooks = o.title_hooks || []; ctx.cliffs = o.parts.map(x => x.cliff); ctx.hero_name = String(o.hero_name || (o.characters && o.characters[0] && o.characters[0].name) || '').trim(); ctx.log.push('00 анализ: ' + o.parts.length + ' части в плане');
""",
'01':r"""
const o = J(raw); let t = String(o.best || (o.variants || [])[0] || '').trim().replace(/^["«]|["»]$/g, ''); if (t.length < 25) throw new Error('заголовок слишком короткий: ' + t); const bl = badLang(t, ctx.lang); if (bl) throw new Error('заголовок: ' + bl); ctx.title = t; ctx.variants = o.variants || []; ctx.log.push('01 заголовок: ' + (o.variants || []).length + ' вариантов');
""",
'02':r"""
const t = clean(raw); if (t.length < 1500) throw new Error('часть 1 слишком короткая: ' + t.length); const bl = badLang(t, ctx.lang); if (bl) throw new Error('часть 1: ' + bl); ctx.part1 = t; ctx.log.push('02 часть 1: ' + t.length);
""",
'03':r"""
const o = J(raw); const t = clean(o.text); if (t.length >= 0.85 * ctx.part1.length && startOk(ctx.part1, t) && !badLang(t, ctx.lang)) { ctx.part1 = t; ctx.log.push('03 обрыв части 1 изменён'); } else ctx.log.push('03 правка отклонена (изменено начало/короче/язык) — оставлена прежняя часть 1');
ctx.seed = pickSeed();
""",
'04':r"""
const o = J(raw); let a = String(o.cta_part1 || '').trim(); let b = String(o.cta_part2 || '').trim(); if (a.length < 10 || b.length < 5) throw new Error('04: пустой указатель');
if (!/👇|⬇/.test(a)) a += ' 👇'; if (/[?？]/.test(a) || /[«»„“"]/.test(a)) throw new Error('04: в указателе вопрос или кавычки (R-69): ' + a.slice(0, 80)); const w = a.replace(/[\u{1F300}-\u{1FAFF}☀-➿⬆⬇❤️]/gu, ' ').split(/\s+/).filter(Boolean).length; if (w > 45) throw new Error('04: указатель длиннее 45 слов');
const bl = badLang(a + ' ' + b, ctx.lang); if (bl) throw new Error('04: ' + bl); ctx.cta = { cta_part1: a, cta_part2: b }; ctx.log.push('04 указатель «' + ctx.seed.cat + '»');
""",
'05':r"""
const t = clean(raw); if (t.length < 1500) throw new Error('часть 2 слишком короткая: ' + t.length); const bl = badLang(t, ctx.lang); if (bl) throw new Error('часть 2: ' + bl); ctx.part2 = t; ctx.log.push('05 часть 2: ' + t.length);
""",
'06':r"""
const o = J(raw); const t = clean(o.text); if (t.length >= 0.85 * ctx.part2.length && startOk(ctx.part2, t) && !badLang(t, ctx.lang)) { ctx.part2 = t; ctx.log.push('06 обрыв части 2 изменён'); } else ctx.log.push('06 правка отклонена — оставлена прежняя часть 2');
""",
'10':r"""
const t = clean(raw); if (t.length < 1500) throw new Error('часть 3 слишком короткая: ' + t.length); const bl = badLang(t, ctx.lang); if (bl) throw new Error('часть 3: ' + bl); ctx.part3 = t; ctx.log.push('10 часть 3: ' + t.length);
""",
'11':r"""
const o = J(raw); const t = clean(o.text); if (t.length >= 0.85 * ctx.part3.length && startOk(ctx.part3, t) && !badLang(t, ctx.lang)) { ctx.part3 = t; ctx.log.push('11 обрыв части 3 изменён'); } else ctx.log.push('11 правка отклонена — оставлена прежняя часть 3');
let tz = String(o.teaser || '').trim(); if (tz.length < 15) { tz = ({russian:'Самое важное только начинается. Что скрывает этот разговор — в финальной части.'})[String(ctx.lang||'').toLowerCase()] || ''; if (!tz) throw new Error('11: пустой тизер'); ctx.log.push('11 тизер пуст — подставлен нейтральный'); } ctx.teaser = tz;
""",
'12':r"""
const t = clean(raw); if (t.length < 2500) throw new Error('часть 4 слишком короткая: ' + t.length); const bl = badLang(t, ctx.lang); if (bl) throw new Error('часть 4: ' + bl); ctx.part4 = t; ctx.log.push('12 часть 4: ' + t.length);
""",
'13':r"""
const o = J(raw); const need = ['part2_label','part3_label','part4_label','final_badge','final_title','final_quote','final_button','final_note']; const miss = need.filter(k => !String(o[k] || '').trim()); if (miss.length) throw new Error('13: нет полей ' + miss.join(',')); ctx.card = {}; for (const k of need) ctx.card[k] = String(o[k]).trim(); ctx.log.push('13 карточка и метки готовы');
""",
'14':r"""
const o = J(raw); const issues = Array.isArray(o.issues) ? o.issues : [];
const parts = { 1: ctx.part1, 2: ctx.part2, 3: ctx.part3, 4: ctx.part4 }; let applied = 0; const open = [];
const paras = (t) => t.split(/\n+/).filter(x => x.trim());
for (const it of issues.slice(0, 12)) { const q = String(it.quote || '').trim(); const f = String(it.fix || '').trim(); const n = Number(it.part) || 0; const tag = (it.type || '?') + ' ч' + n + ': ' + String(it.note || '').slice(0, 160);
  if (!q || !f || q.length < 15 || !parts[n]) { open.push(tag + ' [нет правки]'); continue; }
  if (parts[n].split(q).length !== 2) { open.push(tag + ' [цитата не найдена ровно один раз]'); continue; }
  const ps = paras(parts[n]); if (n < 4 && (((ps[0] || '').includes(q)) || ((ps[ps.length - 1] || '').includes(q)))) { open.push(tag + ' [правка в обрыве запрещена]'); continue; }
  const r = f.length / q.length; if (r < 0.6 || r > 1.6) { open.push(tag + ' [длина правки]'); continue; }
  if (badLang(f, ctx.lang)) { open.push(tag + ' [язык правки]'); continue; }
  parts[n] = parts[n].replace(q, () => f); applied++; }
ctx.part1 = parts[1]; ctx.part2 = parts[2]; ctx.part3 = parts[3]; ctx.part4 = parts[4];
ctx.qc = { issues: issues.length, applied, open }; ctx.qc_notes = open.length ? open.join('\n') : 'замечаний нет'; ctx.log.push('14 проверка: ' + issues.length + ' замечаний, исправлено ' + applied);
""",
'15':r"""
const o = J(raw); const ch = Array.isArray(o.changes) ? o.changes : []; let done = 0; const rej = [];
const orig = { 1: ctx.part1, 2: ctx.part2, 3: ctx.part3, 4: ctx.part4 }; const ncmp = (x) => String(x).replace(/\s+/g, ' ').trim();
for (const c of ch.slice(0, 3)) { const n = Number(c.part) || 0; const t = clean(c.text); const old = orig[n]; if (!old) { rej.push('часть ' + n + ' неизвестна'); continue; }
  const r = t.length / old.length; if (r < 0.5 || r > 1.3 || t.length < (n === 4 ? 2500 : 1800)) { rej.push('ч' + n + ': длина ' + Math.round(r * 100) + '%'); continue; }
  if (ncmp(t).slice(0, 160) !== ncmp(old).slice(0, 160)) { rej.push('ч' + n + ': изменено начало (стык)'); continue; }
  if (n < 4 && !/…\s*$/.test(t)) { rej.push('ч' + n + ': нет «…» в конце'); continue; }
  if (badLang(t, ctx.lang)) { rej.push('ч' + n + ': язык'); continue; }
  ctx['part' + n] = t; done++; }
ctx.edit = { changed: done, rejected: rej, notes: String(o.notes || '').slice(0, 300) }; ctx.log.push('15 редактор: переписано частей ' + done + (rej.length ? ', отклонено: ' + rej.join('; ') : ''));
""",
}
FINAL=HELP+r"""
const P = $('S13').first().json; const ctx = P.ctx; const j = $input.first().json; addUsage(ctx, j); const raw = TXT(j);
const o = J(raw); const need = ['part2_label','part3_label','part4_label','final_badge','final_title','final_quote','final_button','final_note']; const miss = need.filter(k => !String(o[k] || '').trim()); if (miss.length) throw new Error('13: нет полей ' + miss.join(',')); const c = {}; for (const k of need) c[k] = String(o[k]).trim(); ctx.log.push('13 карточка и метки готовы');
const lint = (t) => { let u = String(t).replace(/(^|\n)[ \t]*[—–-][ \t]*[—–-][ \t]*/g, '$1— ').replace(/([?!])\.(?!\.)/g, '$1').replace(/[ \t]+([,.!?…])/g, '$1').replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n'); return u.trim(); };
const story = { headline: ctx.title, hero_name: ctx.hero_name, part1: lint(ctx.part1), part2: lint(ctx.part2), part3: lint(ctx.part3), part4: lint(ctx.part4), cta_part1: ctx.cta.cta_part1, cta_part2: ctx.cta.cta_part2, part2_label: c.part2_label, part3_label: c.part3_label, part4_label: c.part4_label, final_badge: c.final_badge, final_title: c.final_title, final_lead: ctx.teaser, final_quote: c.final_quote, final_button: c.final_button, final_note: c.final_note };
const cost = Math.round((ctx.usage.in * 0.1 + ctx.usage.out * 0.5) / 100) / 10000;
return [{ json: { story, qc: Object.assign({}, ctx.qc, { edit: ctx.edit }), log: ctx.log, usage: ctx.usage, cost_usd: cost, prompts: ctx.prompts_src, lang_key: String(ctx.lang || ''), debug: { hooks: ctx.hooks, variants: ctx.variants, cliffs: ctx.cliffs } } }];
"""
def build():
    w=WF('LEGO · text.luna6.mp [std]',timeout=1500)
    w.add(trigger())
    w.add(setn('In',[('row','={{ $json.row }}','object'),
      ('lang',"={{ Array.isArray($json.row?.lang) ? ($json.row.lang[0]?.value ?? '') : ($json.row?.lang?.value ?? $json.row?.lang ?? '') }}",'string'),
      ('text_original',"={{ $json.row?.['text-orig'] || $json.row?.text_original || '' }}",'string'),
      ('prompts_table',"={{ $json.row?.prompts_table || %d }}"%PROMPTS_TABLE,'number'),
      ('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(ifn('Input OK?',[cond('={{ $json.text_original }}','notEmpty'),cond('={{ $json.lang }}','notEmpty')]))
    w.add(setn('Msg input',[('fail_msg','text-orig/lang пусты или нет входа {row}','string')]))
    JS_LOG.append(('Read Prompts (HTTP)','Baserow открывается только токеном базы (REST); стандартная Baserow-нода входит в другую рабочую область'))
    w.add({'name':'Read Prompts','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'retryOnFail':True,'maxTries':3,'waitBetweenTries':3000,'onError':'continueErrorOutput',
      'parameters':{'method':'GET','url':"={{ 'https://kuts.air2.top:8443/api/database/rows/table/' + $json.prompts_table + '/?user_field_names=true&size=200' }}",
        'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':30000}},
      'credentials':{'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}})
    names=[]
    for i,(step,isjson,mx,eff,part) in enumerate(STEPS):
        w.add(js('S'+step,s_code(i),WHY_S,err='continueErrorOutput'))
        w.add(openai('AI '+step,"={{ $json.req.model }}","Выполни задачу строго по инструкции пользователя. Отвечай только тем, что просят.","={{ $json.req.prompt }}",
            max_tokens="={{ $json.req.max }}",effort="={{ $json.req.effort }}",err='continueErrorOutput',tries=3,timeout=420000))
        names+=['S'+step,'AI '+step]
    w.add(js('SX',FINAL,'применение точечных правок контроля качества, чистка швов, сборка 17 полей',err='continueErrorOutput'))
    F=['headline','hero_name','part1','part2','part3','part4','cta_part1','cta_part2','part2_label','part3_label','part4_label','final_badge','final_title','final_lead','final_quote','final_button','final_note']
    w.add(setn('Out',[('ok',"={{ !!$json.story.headline && !!$json.story.part1 && !!$json.story.part2 && !!$json.story.part3 && !!$json.story.part4 }}",'boolean'),
      ('story','={{ $json.story }}','object'),
      ('meta',"={{ { module:'text.luna6.mp', model:'gpt-6-luna', duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, error:null, lang_key:$json.lang_key, steps:$json.log, qc:$json.qc, usage:$json.usage, cost_usd:$json.cost_usd, prompts:$json.prompts, debug:$json.debug } }}",'object')],keep=False))
    w.add(setn('Fail',[('ok','={{ false }}','boolean'),('story','={{ null }}','object'),
      ('meta',"={{ { module:'text.luna6.mp', model:'gpt-6-luna', duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, error:String($json.fail_msg || $json.error?.message || $json.error || $json.message || 'неизвестная ошибка').slice(0,800), failed_at:$prevNode.name } }}",'object')],keep=False))
    L=w.link
    L('Start','In'); L('In','Input OK?'); L('Input OK?','Read Prompts',0); L('Input OK?','Msg input',1); L('Msg input','Fail')
    L('Read Prompts','S00',0); L('Read Prompts','Fail',1)
    seq=[x for pair in [('S'+s[0],'AI '+s[0]) for s in STEPS] for x in pair]+['SX','Out']
    for a,b in zip(seq,seq[1:]):
        L(a,b,0)
        if a.startswith('S') or a.startswith('AI'): L(a,'Fail',1)
    w.add(sticky('Sticky','LEGO text.luna6.mp [std]: многопромптовая схема. Промпты берутся из таблицы Baserow (по умолчанию 978): шаги 00–14 + RULES, язык = колонка lang (пусто = все). Вход {row}; выход {ok, story{17 полей}, meta{steps, qc, usage, cost_usd}}.\nJS-ИСКЛЮЧЕНИЯ: S00…S14, SX (подстановка токенов, разбор, проверки). HTTP: Read Prompts (Baserow REST).'))
    return w
if __name__=='__main__':
    w=build(); print('nodes',len(w.nodes)); print('deploy ->',deploy(w,key='text.luna6.mp'))
