# LEGO · text.luna6.mp [std] — многопромптовая схема (промпты 00–14 из таблицы Baserow 978, правит менеджер)
import sys,json,re; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
import build_luna6 as BL
LABEL=BL.LABEL
import os
PFX=os.environ.get('PFX','')
EVAL=os.environ.get('EVAL','')=='1'
EVT=int(os.environ.get('EVT','8'))
MODNAME=os.environ.get('MODNAME','LEGO · text.luna6.mp [std]')
MODKEY=os.environ.get('MODKEY','text.luna6.mp')
PROMPTS_TABLE=int(os.environ.get('PT','978'))
STEPS=[  # (шаг, json?, max_tokens, effort по умолчанию, номер части для {{ПЛАН_ЧАСТИ}})
 ('00',True,24000,'medium',0),('01',True,12000,'low',0),('02',False,28000,'medium',1),('03',True,12000,'low',0),('04',True,6000,'low',0),
 ('05',False,28000,'medium',2),('06',True,12000,'low',0),('10',False,30000,'medium',3),('11',True,14000,'low',0),
 ('12',False,32000,'medium',4),('14',True,12000,'low',0),('15',True,12000,'medium',0),('13',True,10000,'low',0)]
if EVAL:  # независимый оценщик концовок: E1/E2/E3 после шагов 03/06/11 (промпт — строка E в таблице)
    _o=[]
    for _x in STEPS:
        _o.append(_x)
        if _x[0]=='03': _o+= [('E1',True,6000,'low',1),('E1b',True,6000,'low',1)]
        if _x[0]=='06': _o+= [('E2',True,6000,'low',2),('E2b',True,6000,'low',2)]
        if _x[0]=='11': _o+= [('E3',True,6000,'low',3),('E3b',True,6000,'low',3)]
    STEPS=_o
    _mx={'01':9000,'14':16000,'15':16000}
    STEPS=[(x[0],x[1],(14000 if x[0].startswith('E') else _mx.get(x[0],x[2])),x[3],x[4]) for x in STEPS]
    if os.environ.get('JOIN')=='1':
        STEPS=[y for x in STEPS for y in ([x,('J',True,14000,'medium',0)] if x[0]=='12' else [x])]
WHY_S='подстановка токенов {{…}} в промпт из таблицы, выбор строки по языку, разбор ответа модели и проверки (язык, начало части, длина) — стандартной нодой не сделать'
OSNVIS='{ "01": 2, "02": 1, "03": 2, "05": 2, "06": 3, "10": 3 }' if PFX else '{}'
HELP=r"""
const J = (s) => { let t = String(s || '').trim().replace(/^```(?:json)?\s*/i, '').replace(/```\s*$/, ''); const a = t.indexOf('{'), b = t.lastIndexOf('}'); if (a < 0 || b < a) throw new Error('нет JSON в ответе: ' + t.slice(0, 120)); try { return JSON.parse(t.slice(a, b + 1)); } catch (e1) { let d = 0, q = false, esc = false; for (let i = a; i < t.length; i++) { const ch = t[i]; if (q) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') q = false; continue; } if (ch === '"') q = true; else if (ch === '{') d++; else if (ch === '}') { d--; if (d === 0) return JSON.parse(t.slice(a, i + 1).replace(/[\u0000-\u001f]/g, (c) => c === '\n' ? '\\n' : ' ')); } } throw e1; } };
const TXT = (j) => { if (j.error) throw new Error('OpenAI: ' + String((j.error && j.error.message) || j.error).slice(0, 300)); if (j.status && j.status !== 'completed') throw new Error('ответ OpenAI не завершён: ' + j.status + ' ' + ((j.incomplete_details && j.incomplete_details.reason) || '')); const o = (j.output || []).find(x => x && x.type === 'message'); const c = o && (o.content || []).find(x => x && x.type === 'output_text'); const t = c ? c.text : ''; if (!t) throw new Error('пустой ответ модели'); return typeof t === 'string' ? t : JSON.stringify(t); };
const addUsage = (ctx, j) => { const u = j.usage || {}; ctx.usage.in += Number(u.input_tokens || 0); ctx.usage.out += Number(u.output_tokens || 0); };
const clean = (t) => String(t || '').replace(/\r/g, '').replace(/^\s*(ЧАСТЬ|Часть|PART|Part)\s*\d+\s*[:.\-—]?\s*$/gm, '').replace(/\*\*/g, '').replace(/\n{3,}/g, '\n\n').trim();
const pcnt = (t) => String(t || '').split(/\n+/).filter(x => x.trim()).length;
const CYR = ['russian','ru','ukrainian','uk','ua','bulgarian','bg','belarusian','be','by','kazakh','kk','kz','serbian','sr'];
const SCRIPTS = [['Cyrillic', 'кириллица', /\p{Script=Cyrillic}/u], ['Georgian', 'грузинский', /\p{Script=Georgian}/u], ['Armenian', 'армянский', /\p{Script=Armenian}/u], ['Greek', 'греческий', /\p{Script=Greek}/u], ['Arabic', 'арабский', /\p{Script=Arabic}/u], ['Hebrew', 'иврит', /\p{Script=Hebrew}/u], ['CJK', 'иероглифы', /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u], ['Indic', 'индийское письмо', /[\p{Script=Devanagari}\p{Script=Bengali}\p{Script=Tamil}\p{Script=Thai}]/u], ['Latin', 'латиница', /\p{Script=Latin}/u]];
const ownScript = (l) => CYR.includes(l) ? 'Cyrillic' : ['georgian','ka','ge'].includes(l) ? 'Georgian' : ['armenian','hy','am'].includes(l) ? 'Armenian' : ['greek','el','gr'].includes(l) ? 'Greek' : ['arabic','ar'].includes(l) ? 'Arabic' : ['hebrew','he','iw'].includes(l) ? 'Hebrew' : 'Latin';
const badLang = (t, lang) => { const l = String(lang || '').toLowerCase(); const L = (String(t).match(/\p{L}/gu) || []); if (L.length < 40) return '';
  const own = ownScript(l); const share = {}; let known = 0;
  for (const [k, , re] of SCRIPTS) { share[k] = L.filter((ch) => re.test(ch)).length / L.length; known += share[k]; }
  share.Other = Math.max(0, 1 - known);
  // чужое = всё, что не свой алфавит; латиницу терпим до 15% в нелатинских языках (имена), в латинских она своя
  let foreign = 0; const names = [];
  for (const [k, ru] of SCRIPTS) { if (k === own) continue; if (k === 'Latin') { if (own !== 'Latin' && share.Latin > 0.15) { foreign += share.Latin; names.push(ru + ' ' + Math.round(share.Latin * 100) + '%'); } continue; } if (share[k] > 0.005) { foreign += share[k]; names.push(ru + ' ' + Math.round(share[k] * 100) + '%'); } }
  if (share.Other > 0.01) { foreign += share.Other; names.push('прочие ' + Math.round(share.Other * 100) + '%'); }
  const lim = own === 'Latin' ? 0.03 : 0.04;
  if (foreign > lim) return 'чужой алфавит ' + Math.max(1, Math.round(foreign * 100)) + '% (' + names.join(', ') + ') в тексте на языке «' + l + '»';
  if (own !== 'Latin' && share[own] < 0.7) return 'чужой алфавит ' + Math.round((1 - share[own]) * 100) + '% (своего алфавита только ' + Math.round(share[own] * 100) + '%) в тексте на языке «' + l + '»';
  return ''; };
const startOk = (orig, neu) => { const n = (s) => String(s).replace(/\s+/g, ' ').trim(); const o = n(orig), m = n(neu); return m.startsWith(o.slice(0, Math.floor(o.length * 0.6))); };
const OSN_VIS = __OSNVIS__;
const osnFor = (o, step) => { if (!o) return ''; const k = OSN_VIS[step]; if (!k) return JSON.stringify(o); const c = Object.assign({}, o); delete c.secret; delete c.events_known; delete c.events_to_invent; c.parts = (o.parts || []).slice(0, k); return JSON.stringify(c); };
const fill = (tpl, ctx, n, step) => { const R = ctx.rules || ''; let t = String(tpl).split('{{ПРАВИЛА}}').join(R);
  const plan = (() => { const o = ctx.osnova; if (!o || !o.parts || !o.parts[n - 1]) return ''; const p = o.parts[n - 1]; if (!Array.isArray(p.beats) || !p.beats.length) return 'События: ' + p.events + '\nОбрыв части (на чём заканчивается): ' + p.cliff; const L = [];
    if (n > 1) L.push('ОТВЕТ НА ОБРЫВ ПРОШЛОЙ ЧАСТИ (в первых 2 абзацах, новыми словами, с действием): ' + String((o.parts[n - 2] || {}).cliff_answer || ''));
    L.push('СЦЕНЫ (пиши по порядку):'); p.beats.forEach((x, i) => L.push((i + 1) + '. [' + x.where + '; ' + x.who + '] ' + x.action + ' → новый факт: ' + x.new_fact));
    const done = o.parts.slice(0, n - 1).flatMap(x => (x.beats || []).map(b => b.new_fact)).filter(Boolean); if (done.length) L.push('УЖЕ ИЗВЕСТНО ЧИТАТЕЛЮ (не повторять; сослаться можно 3–5 словами): ' + done.join('; '));
    const later = o.parts.slice(n).flatMap(x => (x.beats || []).map(b => b.new_fact)).filter(Boolean); if (later.length) L.push('НЕ РАСКРЫВАТЬ В ЭТОЙ ЧАСТИ: ' + later.join('; '));
    const ch = o.characters || []; L.push('УЖЕ ЗНАКОМЫ ЧИТАТЕЛЮ: ' + ch.filter(c => Number(c.enters || 1) < n).map(c => c.name + ' — ' + c.role).join('; '));
    const nw = ch.filter(c => Number(c.enters || 1) === n); if (nw.length) L.push('ПОЯВЛЯЮТСЯ ВПЕРВЫЕ (при первом появлении скажи, кто это рассказчице): ' + nw.map(c => c.name + ' — ' + c.role).join('; '));
    if (n >= 3 && o.promise) L.push('СЦЕНА-ОБЕЩАНИЕ (показать действием в части 3 или 4): ' + o.promise);
    if (n < 4) L.push('ОБРЫВ ЧАСТИ (последний абзац, оканчивается «…»): ' + p.cliff);
    return L.join('\n'); })();
  const map = { 'ЯЗЫК': ctx.label, 'ИСХОДНИК': ctx.text_original, 'ОСНОВА': osnFor(ctx.osnova, step), 'ЗАГОЛОВОК': ctx.title || '', 'ЧАСТЬ1': ctx.part1 || '', 'ЧАСТЬ2': ctx.part2 || '', 'ЧАСТЬ3': ctx.part3 || '', 'ЧАСТЬ4': ctx.part4 || '', 'ПЛАН_ЧАСТИ': plan, 'КОНЕЦ_ЧАСТИ1': String(ctx.part1 || '').slice(-900), 'КОНЕЦ_ЧАСТИ2': String(ctx.part2 || '').slice(-900), 'КОНЕЦ_ЧАСТИ3': String(ctx.part3 || '').slice(-900), 'ЗАМЕЧАНИЯ': ctx.qc_notes || '', 'ЧАСТИ_НУМЕРОВАННЫЕ': [1, 2, 3, 4].map(k => 'ЧАСТЬ ' + k + ':\n' + String(ctx['part' + k] || '').split(/\n+/).filter(x => x.trim()).map((x, i) => '[' + k + '.' + (i + 1) + '] ' + x).join('\n')).join('\n\n'), 'НАЧАЛО_ЧАСТИ4': String(ctx.part4 || '').split(/\n+/).filter(x => x.trim()).slice(0, 4).join('\n\n'), 'СИД_КАТЕГОРИЯ': (ctx.seed && ctx.seed.cat) || '', 'СИД_ТЕКСТ': (ctx.seed && ctx.seed.text) || '' };
  if (step === 'J') { const P_ = (k) => String(ctx['part' + k] || '').split(/\n+/).filter(x => x.trim()); const L = []; for (let n = 1; n <= 3; n++) { const a = P_(n), b = P_(n + 1); L.push('=== СТЫК ' + n + '→' + (n + 1) + ' ===\nКОНЕЦ ЧАСТИ ' + n + ' (последние абзацы):\n' + a.slice(-3).join('\n\n') + '\n\nНАЧАЛО ЧАСТИ ' + (n + 1) + ' (первые абзацы, с номерами):\n' + b.slice(0, 3).map((x, i) => (i + 1) + '. ' + x).join('\n\n')); } map['СТЫКИ'] = L.join('\n\n'); map['ГЕРОИ'] = ((ctx.osnova && ctx.osnova.characters) || []).map(c => c.name + ' — ' + c.role + ' (появляется в части ' + (c.enters || 1) + ')').join('; '); map['ЧАСТЬ1_КОРОТКО'] = P_(1).slice(0, 3).join('\n\n'); map['ЧАСТЬ2_КОРОТКО'] = P_(2).slice(0, 2).join('\n\n'); map['ЧАСТЬ3_КОРОТКО'] = P_(3).slice(0, 2).join('\n\n'); }
  const ev = /^E(\d)b?$/.exec(step || ''); if (ev) { const en = Number(ev[1]); const pt = String(ctx['part' + en] || ''); const ps = pt.split(/\n+/).filter(x => x.trim()); map['НОМЕР_ЧАСТИ'] = en; map['ТЕКУЩАЯ_ЧАСТЬ'] = pt; map['КОНЦОВКА'] = ps.slice(-3).join('\n\n'); map['ПОРОГ'] = __EVT__; map['КОНЕЦ_ПРЕДЫДУЩЕЙ'] = en > 1 ? String(ctx['part' + (en - 1)] || '').slice(-900) : ''; map['ТИЗЕР'] = en === 3 ? String(ctx.teaser || '') : ''; }
  for (const k of Object.keys(map)) t = t.split('{{' + k + '}}').join(String(map[k])); return t; };
const SEEDS = [ { cat: 'neutral', w: 20, t: ['Продолжение истории находится в первом комментарии. 👇','Вторая часть уже опубликована в первом комментарии. 👇','Оставшаяся часть истории находится в первом комментарии.','История продолжается в комментариях. 👇','Финальная часть опубликована в первом комментарии.','Остальная часть уже доступна в комментариях.','Продолжение размещено в первом комментарии.','Читайте дальше в комментариях. 👇','История продолжается в первом комментарии.'] },
  { cat: 'emotional', w: 15, t: ['❤️ Признаюсь честно, финал этой истории тронул меня до глубины души.\nПродолжение уже в первом комментарии. 👇','Честно говоря, я еще долго не мог прийти в себя после того, чем всё закончилось.\nПродолжение — в комментариях. 👇','После этого момента невозможно остаться равнодушным…\nПродолжение находится в первом комментарии. 👇','Иногда одна история может изменить взгляд на многие вещи.\nПродолжение находится в комментариях. 👇','После этих событий многое стало совсем другим…\nПродолжение находится в первом комментарии. 👇'] },
  { cat: 'gratitude', w: 20, t: ['❤️ Спасибо, что дочитали до этого момента.\nПродолжение уже ждет вас в первом комментарии. 👇','Спасибо, что уделили этой истории свое время.\nПродолжение находится в комментариях. 👇','Спасибо, что остались до самого интересного.\nПродолжение находится в первом комментарии. 👇','Я искренне благодарен каждому, кто дочитывает истории до конца.\nПродолжение уже ниже. 👇','Спасибо, что уделили несколько минут этой истории.\nПродолжение находится в комментариях. 👇','Спасибо за ваше время и интерес к этой истории.\nПродолжение находится в комментариях. 👇'] },
  { cat: 'intrigue', w: 15, t: ['Именно в этот момент всё пошло совсем не так…\nПродолжение уже в первом комментарии. 👇','То, что произошло дальше, никто не мог предвидеть.\nПродолжение находится в комментариях. 👇','Самое неожиданное произошло сразу после этого…\nПродолжение — в первом комментарии. 👇','Никто не ожидал такого поворота событий.\nПродолжение находится в комментариях. 👇','То, что случилось дальше, невозможно было объяснить сразу.\nПродолжение уже в первом комментарии. 👇'] } ];
const pickSeed = () => { let r = Math.random() * SEEDS.reduce((a, c) => a + c.w, 0); let ch = SEEDS[0]; for (const c of SEEDS) { if (r < c.w) { ch = c; break; } r -= c.w; } return { cat: ch.cat, text: ch.t[Math.floor(Math.random() * ch.t.length)] }; };
const prep = (ctx, step, n, cfg) => { const pr = ctx.prompts[step] || (/^E\db?$/.test(step) ? ctx.prompts['E'] : null); if (!pr) throw new Error('в таблице промптов нет активного шага ' + step); const prompt = fill(pr.prompt, ctx, n, step) + ((ctx.extra && ctx.extra[step]) || '') + '\n\nЖЁСТКОЕ ТРЕБОВАНИЕ К ЯЗЫКУ: весь текст — ТОЛЬКО на языке результата (' + String(ctx.lang || '') + ') и ТОЛЬКО его алфавитом. Никаких слов и букв других языков и алфавитов (русского, армянского, грузинского, греческого, арабского, латиницы там, где язык не латинский — кроме общепринятых имён собственных).';
  const eff = ['low','medium','high'].includes(String(pr.effort || '').toLowerCase()) ? String(pr.effort).toLowerCase() : cfg.effort;
  const eb = /^E(\d)b$/.exec(step); if (eb) { const r1 = ((ctx.eval || {})['p' + eb[1]]) || {}; if (typeof r1.before !== 'number' || r1.before >= __EVT__) return { model: String(pr.model || '').trim() || 'gpt-6-luna', effort: 'low', max: 300, prompt: 'Ответь ТОЛЬКО этим JSON и ничего больше: {"skip": true}', step }; }
  return { model: String(pr.model || '').trim() || 'gpt-6-luna', effort: eff, max: cfg.max, prompt, step }; };
"""
HELP=HELP.replace('__OSNVIS__',OSNVIS).replace('__EVT__',str(EVT))
PARSE_SUB=lambda: None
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
const PFX = __PFX__; const prompts = {}; let rules = ''; const ovr = {}; let rulesOvr = '';
for (const r of rows) { const st = String(r.step || '').trim(); if (!st || off(r.active)) continue; const rl = String(r.lang || '').trim().toLowerCase(); if (rl && rl !== lang && rl !== String(label).toLowerCase()) continue;
  const rec = { prompt: String(r.prompt || ''), model: r.model, effort: r.effort, lang: rl };
  if (PFX && st.toUpperCase() === PFX.toUpperCase() + 'RULES') { rulesOvr = rec.prompt; continue; }
  if (PFX && st.startsWith(PFX) && /^\d/.test(st.slice(PFX.length))) { ovr[st.slice(PFX.length)] = rec; continue; }
  if (st.toUpperCase() === 'RULES') { if (!rules || rl) rules = rec.prompt; } else if (!prompts[st] || rl) prompts[st] = rec; }
Object.assign(prompts, ovr); if (rulesOvr) rules = rulesOvr;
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
    return body.replace('__P4MIN__','2000').replace('__EVT__',str(EVT)).replace('__CFG__',json.dumps({'effort':eff,'max':mx})).replace('__LABEL__',json.dumps(LABEL,ensure_ascii=False)).replace('__PFX__',json.dumps(PFX))
PARSE={
'00':r"""
const o = J(raw); if (!o.parts || o.parts.length !== 4 || !o.conflict) throw new Error('анализ 00: нет conflict или 4 частей'); o.parts.forEach(p => { if (Array.isArray(p.beats)) p.events = p.beats.map(b => String(b.action || '')).join('; '); }); const nb = o.parts.filter(p => Array.isArray(p.beats) && p.beats.length >= 2 && p.beats.every(b => b.action && b.new_fact)).length;  ctx.osnova = o; ctx.hooks = o.title_hooks || []; ctx.cliffs = o.parts.map(x => x.cliff); ctx.hero_name = String(o.hero_name || (o.characters && o.characters[0] && o.characters[0].name) || '').trim(); ctx.log.push('00 анализ: ' + o.parts.length + ' части в плане');
""",
'01':r"""
const o = J(raw); const okT = (x) => { const t = String(x || '').trim(); const L = t.length; return L >= 60 && L <= 125 && (t.split('«').length === t.split('»').length) && (t.split('"').length % 2 === 1) && !/побледн|замер|перестал[аи]? улыба|резко|дрогнул/i.test(t); }; const un = (x) => String(x || '').trim().replace(/^«(.*)»$/s, '$1').replace(/^"(.*)"$/s, '$1'); let cand = [o.best].concat(o.variants || []).map(un).filter(okT); let t = cand[0] || un(o.best || (o.variants || [])[0]); if (t.length < 25) throw new Error('заголовок слишком короткий: ' + t); const bl = badLang(t, ctx.lang); if (bl) throw new Error('заголовок: ' + bl); ctx.title = t; ctx.variants = o.variants || []; ctx.log.push('01 заголовок: ' + (o.variants || []).length + ' вариантов');
""",
'02':r"""
const t = clean(raw); if (t.length < 1200) throw new Error('часть 1 слишком короткая: ' + t.length); { const pc = t.split(/\n+/).filter(x => x.trim()).length; if (t.length > 1500 && pc < 6) throw new Error('часть 1 без абзацев (слитный текст): абзацев ' + pc); } const bl = badLang(t, ctx.lang); if (bl) { const pct = Number((String(bl).match(/(\d+)%/) || [])[1] || 100); if (pct > 30) throw new Error('часть 1: ' + bl); ctx.extra = ctx.extra || {}; ctx.extra['03'] = (ctx.extra['03'] || '') + '\n\nАВТОПРОВЕРКА КОДОМ: в тексте части остались русские слова и фразы (' + pct + '%). Верни ВСЮ часть целиком, переведя все русские слова и фразы на язык результата; остальное не меняй.'; ctx.log.push('часть 1: ' + bl + ' — отправлена на исправление в шаге 03'); } ctx.part1 = t; ctx.log.push('02 часть 1: ' + t.length);
""",
'03':r"""
const o = J(raw); const t = clean(o.text); if (t.length >= 0.85 * ctx.part1.length && startOk(ctx.part1, t) && pcnt(t) >= 0.7 * pcnt(ctx.part1) && !badLang(t, ctx.lang)) { ctx.part1 = t; ctx.log.push('03 обрыв части 1 изменён'); } else ctx.log.push('03 правка отклонена (изменено начало/короче/язык) — оставлена прежняя часть 1');
ctx.seed = pickSeed();
""",
'04':r"""
const o = J(raw); let a = String(o.cta_part1 || '').trim(); let b = String(o.cta_part2 || '').trim(); if (a.length < 10 || b.length < 5) throw new Error('04: пустой указатель');
if (!/👇|⬇/.test(a)) a += ' 👇'; if (/[?？]/.test(a) || /[«»„“"]/.test(a)) throw new Error('04: в указателе вопрос или кавычки (R-69): ' + a.slice(0, 80)); const w = a.replace(/[\u{1F300}-\u{1FAFF}☀-➿⬆⬇❤️]/gu, ' ').split(/\s+/).filter(Boolean).length; if (w > 45) throw new Error('04: указатель длиннее 45 слов');
const bl = badLang(a + ' ' + b, ctx.lang); if (bl) throw new Error('04: ' + bl); ctx.cta = { cta_part1: a, cta_part2: b }; ctx.log.push('04 указатель «' + ctx.seed.cat + '»');
""",
'05':r"""
const t = clean(raw); if (t.length < 1200) throw new Error('часть 2 слишком короткая: ' + t.length); { const pc = t.split(/\n+/).filter(x => x.trim()).length; if (t.length > 1500 && pc < 6) throw new Error('часть 2 без абзацев (слитный текст): абзацев ' + pc); } const bl = badLang(t, ctx.lang); if (bl) { const pct = Number((String(bl).match(/(\d+)%/) || [])[1] || 100); if (pct > 30) throw new Error('часть 2: ' + bl); ctx.extra = ctx.extra || {}; ctx.extra['06'] = (ctx.extra['06'] || '') + '\n\nАВТОПРОВЕРКА КОДОМ: в тексте части остались русские слова и фразы (' + pct + '%). Верни ВСЮ часть целиком, переведя все русские слова и фразы на язык результата; остальное не меняй.'; ctx.log.push('часть 2: ' + bl + ' — отправлена на исправление в шаге 06'); } ctx.part2 = t; ctx.log.push('05 часть 2: ' + t.length);
""",
'06':r"""
const o = J(raw); const t = clean(o.text); if (t.length >= 0.85 * ctx.part2.length && startOk(ctx.part2, t) && pcnt(t) >= 0.7 * pcnt(ctx.part2) && !badLang(t, ctx.lang)) { ctx.part2 = t; ctx.log.push('06 обрыв части 2 изменён'); } else ctx.log.push('06 правка отклонена — оставлена прежняя часть 2');
""",
'10':r"""
const t = clean(raw); if (t.length < 1200) throw new Error('часть 3 слишком короткая: ' + t.length); { const pc = t.split(/\n+/).filter(x => x.trim()).length; if (t.length > 1500 && pc < 6) throw new Error('часть 3 без абзацев (слитный текст): абзацев ' + pc); } const bl = badLang(t, ctx.lang); if (bl) { const pct = Number((String(bl).match(/(\d+)%/) || [])[1] || 100); if (pct > 30) throw new Error('часть 3: ' + bl); ctx.extra = ctx.extra || {}; ctx.extra['11'] = (ctx.extra['11'] || '') + '\n\nАВТОПРОВЕРКА КОДОМ: в тексте части остались русские слова и фразы (' + pct + '%). Верни ВСЮ часть целиком, переведя все русские слова и фразы на язык результата; остальное не меняй.'; ctx.log.push('часть 3: ' + bl + ' — отправлена на исправление в шаге 11'); } ctx.part3 = t; ctx.log.push('10 часть 3: ' + t.length);
""",
'11':r"""
const o = J(raw); const t = clean(o.text); if (t.length >= 0.85 * ctx.part3.length && startOk(ctx.part3, t) && pcnt(t) >= 0.7 * pcnt(ctx.part3) && !badLang(t, ctx.lang)) { ctx.part3 = t; ctx.log.push('11 обрыв части 3 изменён'); } else ctx.log.push('11 правка отклонена — оставлена прежняя часть 3');
let tz = String(o.teaser || '').trim(); if (tz.length < 15) { tz = ({russian:'Самое важное только начинается. Что скрывает этот разговор — в финальной части.'})[String(ctx.lang||'').toLowerCase()] || ''; if (!tz) throw new Error('11: пустой тизер'); ctx.log.push('11 тизер пуст — подставлен нейтральный'); } ctx.teaser = tz;
""",
'12':r"""
const t = clean(raw); if (t.length < __P4MIN__) throw new Error('часть 4 слишком короткая: ' + t.length); { const pc = t.split(/\n+/).filter(x => x.trim()).length; if (t.length > 1500 && pc < 6) throw new Error('часть 4 без абзацев (слитный текст): абзацев ' + pc); } const bl = badLang(t, ctx.lang); if (bl) throw new Error('часть 4: ' + bl); ctx.part4 = t; ctx.log.push('12 часть 4: ' + t.length);
""",
'13':r"""
const o = J(raw);
__QUOTE__
const need = ['part2_label','part3_label','part4_label','final_badge','final_title','final_quote','final_button','final_note']; const miss = need.filter(k => !String(o[k] || '').trim()); if (miss.length) throw new Error('13: нет полей ' + miss.join(',')); ctx.card = {}; for (const k of need) ctx.card[k] = String(o[k]).trim(); ctx.log.push('13 карточка и метки готовы');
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
const o = J(raw); const ops = Array.isArray(o.ops) ? o.ops.slice(0, 10) : []; const PP = { 1: String(ctx.part1).split(/\n+/).filter(x => x.trim()), 2: String(ctx.part2).split(/\n+/).filter(x => x.trim()), 3: String(ctx.part3).split(/\n+/).filter(x => x.trim()), 4: String(ctx.part4).split(/\n+/).filter(x => x.trim()) };
const N = (x) => String(x || '').replace(/\s+/g, ' ').trim().toLowerCase().slice(0, 14); const rej = []; let done = 0; const del = { 1: 0, 2: 0, 3: 0, 4: 0 }; const total = { 1: PP[1].length, 2: PP[2].length, 3: PP[3].length, 4: PP[4].length };
const sorted = ops.map((x, i) => Object.assign({ i }, x)).sort((a, b) => (a.part - b.part) || ((b.para || b.from || 0) - (a.para || a.from || 0)));
for (const op of sorted) { const n = Number(op.part); const ps = PP[n]; if (!ps) { rej.push('часть ' + op.part + '?'); continue; } const at = Number(op.para || op.from); if (!(at >= 1 && at <= ps.length)) { rej.push('ч' + n + ': нет абзаца ' + at); continue; }
  if (N(ps[at - 1]) !== N(op.start)) { rej.push('ч' + n + ': начало абзаца ' + at + ' не совпало'); continue; }
  const last = ps.length; const protectedP = (k) => k === 1 || (n < 4 && k === last);
  if (op.op === 'delete') { const to = Number(op.to || at); if (to < at || to > ps.length) { rej.push('ч' + n + ': диапазон'); continue; } let bad = false; for (let k = at; k <= to; k++) if (protectedP(k)) bad = true; if (bad) { rej.push('ч' + n + ': защищённый абзац'); continue; } if (del[n] + (to - at + 1) > 0.4 * total[n]) { rej.push('ч' + n + ': больше 40% абзацев'); continue; }
    const rest = ps.filter((_, k) => k + 1 < at || k + 1 > to).join('\n\n'); if (rest.length < (n === 4 ? 2500 : 1500)) { rej.push('ч' + n + ': после удаления слишком коротко'); continue; } ps.splice(at - 1, to - at + 1); del[n] += to - at + 1; done++; }
  else if (op.op === 'replace') { if (protectedP(at)) { rej.push('ч' + n + ': защищённый абзац'); continue; } const t = clean(op.text); if (t.length < 20 || badLang(t, ctx.lang)) { rej.push('ч' + n + ': текст замены'); continue; } ps[at - 1] = t; done++; }
  else if (op.op === 'insert_after') { if (n < 4 && at === last) { rej.push('ч' + n + ': после обрыва'); continue; } const t = clean(op.text); if (t.length < 20 || badLang(t, ctx.lang)) { rej.push('ч' + n + ': текст вставки'); continue; } ps.splice(at, 0, t); done++; }
  else rej.push('ч' + n + ': операция ' + op.op); }
ctx.part1 = PP[1].join('\n\n'); ctx.part2 = PP[2].join('\n\n'); ctx.part3 = PP[3].join('\n\n'); ctx.part4 = PP[4].join('\n\n');
ctx.edit = { changed: done, rejected: rej, notes: String(o.notes || '').slice(0, 300) }; ctx.log.push('15 редактор: операций применено ' + done + (rej.length ? ', отклонено: ' + rej.join('; ') : ''));
""",
}

if EVAL:
    PARSE['E1']=r'''
{ const o = J(raw); const n = 1; const pt = String(ctx['part' + n]); const ps = pt.split(/\n+/).filter(x => x.trim()); const sb = Number(o.score_before), sa = Number(o.score_after); ctx.eval = ctx.eval || {};
  const rec = { before: Number.isFinite(sb) ? sb : null, after: Number.isFinite(sa) ? sa : null, reason: String(o.reason || '').slice(0, 300), changed: false };
  const K = Math.min(3, Math.max(1, Number(o.replace_last) || 0)); const ne = clean(o.new_ending || '');
  if (rec.before !== null && rec.before < __EVT__ && ne && ps.length > K) { let nps = ne.split(/\n+/).filter(x => x.trim()); if (nps.length >= 1 && nps.length <= 4 && ne.length >= 80 && !badLang(ne, ctx.lang)) { let m = ps.slice(0, ps.length - K).concat(nps).join('\n\n');
      if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(m)) m = /\?[»"]?$/.test(m) ? m.replace(/\?([»"]?)$/, '?..$1') : m.replace(/[.!]*([»"]?)$/, '…$1');
      if (m.length >= 0.8 * pt.length && startOk(pt, m) && rec.after !== null && rec.after >= rec.before) { ctx['part' + n] = m; rec.changed = true; if (n === 3) { const tz = String(o.teaser || '').trim(); if (tz.length >= 15) ctx.teaser = tz; } } else rec.rejected = true; } else rec.rejected = true; }
  ctx.eval['p' + n] = rec; ctx.log.push('E' + n + ' концовка части ' + n + ': ' + rec.before + (rec.changed ? ' → переписана, ' + rec.after : rec.rejected ? ' (правка отклонена)' : ' (ок)')); }
'''
    PARSE['E2']=r'''
{ const o = J(raw); const n = 2; const pt = String(ctx['part' + n]); const ps = pt.split(/\n+/).filter(x => x.trim()); const sb = Number(o.score_before), sa = Number(o.score_after); ctx.eval = ctx.eval || {};
  const rec = { before: Number.isFinite(sb) ? sb : null, after: Number.isFinite(sa) ? sa : null, reason: String(o.reason || '').slice(0, 300), changed: false };
  const K = Math.min(3, Math.max(1, Number(o.replace_last) || 0)); const ne = clean(o.new_ending || '');
  if (rec.before !== null && rec.before < __EVT__ && ne && ps.length > K) { let nps = ne.split(/\n+/).filter(x => x.trim()); if (nps.length >= 1 && nps.length <= 4 && ne.length >= 80 && !badLang(ne, ctx.lang)) { let m = ps.slice(0, ps.length - K).concat(nps).join('\n\n');
      if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(m)) m = /\?[»"]?$/.test(m) ? m.replace(/\?([»"]?)$/, '?..$1') : m.replace(/[.!]*([»"]?)$/, '…$1');
      if (m.length >= 0.8 * pt.length && startOk(pt, m) && rec.after !== null && rec.after >= rec.before) { ctx['part' + n] = m; rec.changed = true; if (n === 3) { const tz = String(o.teaser || '').trim(); if (tz.length >= 15) ctx.teaser = tz; } } else rec.rejected = true; } else rec.rejected = true; }
  ctx.eval['p' + n] = rec; ctx.log.push('E' + n + ' концовка части ' + n + ': ' + rec.before + (rec.changed ? ' → переписана, ' + rec.after : rec.rejected ? ' (правка отклонена)' : ' (ок)')); }
'''
    PARSE['E3']=r'''
{ const o = J(raw); const n = 3; const pt = String(ctx['part' + n]); const ps = pt.split(/\n+/).filter(x => x.trim()); const sb = Number(o.score_before), sa = Number(o.score_after); ctx.eval = ctx.eval || {};
  const rec = { before: Number.isFinite(sb) ? sb : null, after: Number.isFinite(sa) ? sa : null, reason: String(o.reason || '').slice(0, 300), changed: false };
  const K = Math.min(3, Math.max(1, Number(o.replace_last) || 0)); const ne = clean(o.new_ending || '');
  if (rec.before !== null && rec.before < __EVT__ && ne && ps.length > K) { let nps = ne.split(/\n+/).filter(x => x.trim()); if (nps.length >= 1 && nps.length <= 4 && ne.length >= 80 && !badLang(ne, ctx.lang)) { let m = ps.slice(0, ps.length - K).concat(nps).join('\n\n');
      if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(m)) m = /\?[»"]?$/.test(m) ? m.replace(/\?([»"]?)$/, '?..$1') : m.replace(/[.!]*([»"]?)$/, '…$1');
      if (m.length >= 0.8 * pt.length && startOk(pt, m) && rec.after !== null && rec.after >= rec.before) { ctx['part' + n] = m; rec.changed = true; if (n === 3) { const tz = String(o.teaser || '').trim(); if (tz.length >= 15) ctx.teaser = tz; } } else rec.rejected = true; } else rec.rejected = true; }
  ctx.eval['p' + n] = rec; ctx.log.push('E' + n + ' концовка части ' + n + ': ' + rec.before + (rec.changed ? ' → переписана, ' + rec.after : rec.rejected ? ' (правка отклонена)' : ' (ок)')); }
'''

    PARSE['E1b']=r'''
{ const o = J(raw); const n = 1; if (!o.skip && o.score_before !== undefined) { const pt = String(ctx['part' + n]); const ps = pt.split(/\n+/).filter(x => x.trim()); const sb = Number(o.score_before), sa = Number(o.score_after); const rec = ctx.eval['p' + n] || {};
  rec.b2 = Number.isFinite(sb) ? sb : null; rec.c2 = false; rec.reason2 = String(o.reason || '').slice(0, 300);
  const K = Math.min(3, Math.max(1, Number(o.replace_last) || 0)); const ne = clean(o.new_ending || '');
  if (rec.b2 !== null && rec.b2 < __EVT__ && ne && ps.length > K) { const nps = ne.split(/\n+/).filter(x => x.trim()); if (nps.length >= 1 && nps.length <= 4 && ne.length >= 80 && !badLang(ne, ctx.lang)) { let m = ps.slice(0, ps.length - K).concat(nps).join('\n\n');
      if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(m)) m = /\?[»"]?$/.test(m) ? m.replace(/\?([»"]?)$/, '?..$1') : m.replace(/[.!]*([»"]?)$/, '…$1');
      if (m.length >= 0.8 * pt.length && startOk(pt, m) && Number.isFinite(sa) && sa >= sb) { ctx['part' + n] = m; rec.c2 = true; rec.a2 = sa; if (n === 3) { const tz = String(o.teaser || '').trim(); if (tz.length >= 15) ctx.teaser = tz; } } } }
  ctx.eval['p' + n] = rec; ctx.log.push('E' + n + 'b вторая попытка: ' + rec.b2 + (rec.c2 ? ' → переписана, ' + rec.a2 : ' (ок/без правки)')); } }
'''
    PARSE['E2b']=r'''
{ const o = J(raw); const n = 2; if (!o.skip && o.score_before !== undefined) { const pt = String(ctx['part' + n]); const ps = pt.split(/\n+/).filter(x => x.trim()); const sb = Number(o.score_before), sa = Number(o.score_after); const rec = ctx.eval['p' + n] || {};
  rec.b2 = Number.isFinite(sb) ? sb : null; rec.c2 = false; rec.reason2 = String(o.reason || '').slice(0, 300);
  const K = Math.min(3, Math.max(1, Number(o.replace_last) || 0)); const ne = clean(o.new_ending || '');
  if (rec.b2 !== null && rec.b2 < __EVT__ && ne && ps.length > K) { const nps = ne.split(/\n+/).filter(x => x.trim()); if (nps.length >= 1 && nps.length <= 4 && ne.length >= 80 && !badLang(ne, ctx.lang)) { let m = ps.slice(0, ps.length - K).concat(nps).join('\n\n');
      if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(m)) m = /\?[»"]?$/.test(m) ? m.replace(/\?([»"]?)$/, '?..$1') : m.replace(/[.!]*([»"]?)$/, '…$1');
      if (m.length >= 0.8 * pt.length && startOk(pt, m) && Number.isFinite(sa) && sa >= sb) { ctx['part' + n] = m; rec.c2 = true; rec.a2 = sa; if (n === 3) { const tz = String(o.teaser || '').trim(); if (tz.length >= 15) ctx.teaser = tz; } } } }
  ctx.eval['p' + n] = rec; ctx.log.push('E' + n + 'b вторая попытка: ' + rec.b2 + (rec.c2 ? ' → переписана, ' + rec.a2 : ' (ок/без правки)')); } }
'''
    PARSE['E3b']=r'''
{ const o = J(raw); const n = 3; if (!o.skip && o.score_before !== undefined) { const pt = String(ctx['part' + n]); const ps = pt.split(/\n+/).filter(x => x.trim()); const sb = Number(o.score_before), sa = Number(o.score_after); const rec = ctx.eval['p' + n] || {};
  rec.b2 = Number.isFinite(sb) ? sb : null; rec.c2 = false; rec.reason2 = String(o.reason || '').slice(0, 300);
  const K = Math.min(3, Math.max(1, Number(o.replace_last) || 0)); const ne = clean(o.new_ending || '');
  if (rec.b2 !== null && rec.b2 < __EVT__ && ne && ps.length > K) { const nps = ne.split(/\n+/).filter(x => x.trim()); if (nps.length >= 1 && nps.length <= 4 && ne.length >= 80 && !badLang(ne, ctx.lang)) { let m = ps.slice(0, ps.length - K).concat(nps).join('\n\n');
      if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(m)) m = /\?[»"]?$/.test(m) ? m.replace(/\?([»"]?)$/, '?..$1') : m.replace(/[.!]*([»"]?)$/, '…$1');
      if (m.length >= 0.8 * pt.length && startOk(pt, m) && Number.isFinite(sa) && sa >= sb) { ctx['part' + n] = m; rec.c2 = true; rec.a2 = sa; if (n === 3) { const tz = String(o.teaser || '').trim(); if (tz.length >= 15) ctx.teaser = tz; } } } }
  ctx.eval['p' + n] = rec; ctx.log.push('E' + n + 'b вторая попытка: ' + rec.b2 + (rec.c2 ? ' → переписана, ' + rec.a2 : ' (ок/без правки)')); } }
'''

    PARSE['J']=r'''
{ const o = J(raw); const arr = Array.isArray(o.joins) ? o.joins : []; ctx.joins = [];
  for (const j of arr) { const n = Number(j.n); if (!(n >= 1 && n <= 3)) continue; const rec = { n, ok: j.ok !== false, problem: String(j.problem || '').slice(0, 300), changed: false };
    const K = Math.min(2, Math.max(1, Number(j.replace_first) || 0)); const ne = clean(j.new_start || ''); const tgt = 'part' + (n + 1); const pt = String(ctx[tgt]); const ps = pt.split(/\n+/).filter(x => x.trim());
    if (!rec.ok && ne && ps.length > K + 1) { const nps = ne.split(/\n+/).filter(x => x.trim()); if (nps.length >= 1 && nps.length <= 3 && ne.length >= 60 && !badLang(ne, ctx.lang)) { const m = nps.concat(ps.slice(K)).join('\n\n'); if (m.length >= 0.85 * pt.length && m.length <= 1.2 * pt.length) { ctx[tgt] = m; rec.changed = true; } else rec.rejected = true; } else rec.rejected = true; }
    ctx.joins.push(rec); }
  ctx.log.push('J стыки: ' + ctx.joins.map(r => r.n + '→' + (r.n + 1) + (r.ok ? ' ок' : r.changed ? ' исправлен' : ' замечание без правки')).join(', ')); }
'''

DOF_HELP = r"""
const STOPW = new Set(['котор','потом','всего','когда','чтобы','после','тольк','своей','своег','перед','сказа','знает','знала','хотел','могла','никто','рассказ']);
const stems = (s) => [...new Set((String(s).toLowerCase().match(/\p{L}{6,}/gu) || []).map(w => w.slice(0, 5)))].filter(w => !STOPW.has(w));
const leakHits = (secret, known, probe) => { const kn = new Set(stems(known)); const pr = String(probe).toLowerCase(); return stems(secret).filter(st => !kn.has(st) && pr.includes(st)); };
const CONF = /(это (была |был )?я (сказал|сделал|взял|подделал|солгал|обещал)|признаюсь|я виноват)/iu;
const lastP = (t) => { const ps = String(t).split(/\n+/).filter(x => x.trim()); return ps[ps.length - 1] || ''; };
const cliffBad = (t) => { const l = lastP(t).trim(); const r = [];
  if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(l)) r.push('нет «…» в конце');
  if ((l.match(/[.!?…]+(\s|$)/g) || []).length > 2 || l.length > 320) r.push('последний абзац длиннее 2 предложений');
  if (/^[—–]\s*(стой|подожди|постой|погоди|слушай|послушай)(?!\p{L})/iu.test(l)) r.push('пустой оклик');
  if (/^я (не )?(знала|понимала|думала|догадывалась)/iu.test(l)) r.push('мысль рассказчицы');
  return r; };
const fixEnd = (t) => { const ps = String(t).split(/\n+/).filter(x => x.trim()); if (!ps.length) return t; let l = ps[ps.length - 1].trim();
  if (!/(…|\.\.\.|\?\.\.)[»"]?$/.test(l)) { if (/\?[»"]?$/.test(l)) l = l.replace(/\?([»"]?)$/, '?..$1'); else l = l.replace(/[.!]*([»"]?)$/, '…$1'); }
  ps[ps.length - 1] = l; return ps.join('\n\n'); };
"""
def _pre(step_next, part):
    return "\n{ const r = cliffBad(t); if (r.length) { ctx.extra = ctx.extra || {}; ctx.extra['%s'] = (ctx.extra['%s'] || '') + '\\n\\nАВТОПРОВЕРКА КОДОМ: последний абзац — ' + r.join('; ') + '. Исправь по чек-листу.'; ctx.log.push('обрыв части %s: ' + r.join('; ')); } }\n"%(step_next,step_next,part)
LEAK10 = r"""
{ const sec = (ctx.osnova && ctx.osnova.secret) || ''; const tail = t.split(/\n+/).filter(x => x.trim()).slice(-4).join(' ');
  const hit = leakHits(sec, ctx.title + ' ' + ctx.part1 + ' ' + ctx.part2, tail); const cf = CONF.test(tail); ctx.extra = ctx.extra || {};
  if (hit.length >= 3 || cf) { ctx.extra['11'] = (ctx.extra['11'] || '') + '\n\nАВТОПРОВЕРКА КОДОМ: в последних абзацах части 3 есть ' + (hit.length ? 'слова главного ответа (' + hit.join(', ') + ')' : '') + (cf ? ' признание' : '') + '. Перепиши последние 2–4 абзаца так, чтобы ответ не угадывался.'; ctx.log.push('10 риск утечки: ' + hit.join(',') + (cf ? ' +признание' : '')); } }
"""
LEAK11 = r"""
{ ctx.part3 = fixEnd(ctx.part3); const sec = (ctx.osnova && ctx.osnova.secret) || ''; const known = ctx.title + ' ' + ctx.part1 + ' ' + ctx.part2;
  const th = leakHits(sec, known + ' ' + ctx.part3, ctx.teaser);
  if (th.length >= 2) { const fb = ({ russian: 'Ещё один шаг — и станет ясно, что на самом деле произошло. Ответ — в финальной части.' })[String(ctx.lang || '').toLowerCase()]; if (fb) ctx.teaser = fb; ctx.log.push('11 тизер с подсказкой из финала (' + th.join(',') + ')' + (fb ? ' — заменён' : '')); }
  const ps3 = ctx.part3.split(/\n+/).filter(x => x.trim()); const bad = [];
  ps3.forEach((p, x) => { if (x > 0 && x < ps3.length - 1 && (leakHits(sec, known, p).length >= 2 || CONF.test(p))) bad.push('3.' + (x + 1)); });
  if (bad.length) ctx.leak3 = 'РАННИЙ_ОТВЕТ ч3: абзацы ' + bad.join(', ') + ' содержат слова главного ответа или признание — замени полупризнанием/отказом'; }
"""
PP14 = r"""
{ const NOTE = []; const ru = ['russian','ru'].includes(String(ctx.lang || '').toLowerCase());
const isRep = (p) => /^\s*[—–]/.test(p);
const wc = (p) => p.replace(/[—–,.!?…«»"]/g, ' ').split(/\s+/).filter(Boolean).length;
const META = /(это объясняло|не объясняло|предстояло понять|я ещё не знала|я еще не знала|вопрос был в другом|оставалось понять|пыталась понять|попытался понять)/i;
const STAMP = /(побледн|замер(?:ла|ли)?(?!\p{L})|резко(?!\p{L})|дрогнул)/giu;
for (const k of [1, 2, 3, 4]) { const ps = String(ctx['part' + k]).split(/\n+/).filter(x => x.trim()); const last = ps.length; const prot = (i) => i === 1 || (k < 4 && i === last);
  let i = 0; while (i < ps.length) { if (!isRep(ps[i])) { i++; continue; } let j = i; while (j + 1 < ps.length && isRep(ps[j + 1])) j++;
    const run = j - i + 1, sh = ps.slice(i, j + 1).filter(p => wc(p) <= 7).length;
    if (run >= 4 || sh >= 3) NOTE.push('ПИНГПОНГ ч' + k + ': абзацы ' + k + '.' + (i + 1) + '–' + k + '.' + (j + 1) + ' (' + run + ' реплик подряд, коротких ' + sh + ')' + (prot(i + 1) ? ' [абзац ' + k + '.' + (i + 1) + ' защищён, начинай с ' + k + '.' + (i + 2) + ']' : '') + ', start «' + ps[i].slice(0, 20) + '»');
    i = j + 1; }
  const share = ps.filter(isRep).length / Math.max(1, ps.length); if (share > 0.55) NOTE.push('ДИАЛОГ ч' + k + ': реплики — ' + Math.round(share * 100) + '% абзацев, сожми расспросы в действие');
  ps.forEach((p, x) => { if (!prot(x + 1) && META.test(p)) NOTE.push('УХОД ч' + k + ': абзац ' + k + '.' + (x + 1) + ' — рассказчица проговаривает вопрос, start «' + p.slice(0, 20) + '»'); });
  const st = (String(ctx['part' + k]).match(STAMP) || []).length; if (st > 1) NOTE.push('ШТАМП ч' + k + ': реакций-штампов ' + st);
  if (ru) ps.forEach((p, x) => { if (/(^|[^\p{L}])(мистер|миссис|мисс|сэр)(?!\p{L})/iu.test(p)) NOTE.push('ИМЯ ч' + k + ': абзац ' + k + '.' + (x + 1) + ' — «мистер/миссис» в русской истории'); }); }
if (ctx.leak3) NOTE.push(ctx.leak3);
if (NOTE.length) ctx.qc_notes = 'НАЙДЕНО КОДОМ (номера абзацев точные):\n' + NOTE.slice(0, 14).join('\n') + '\n' + ctx.qc_notes;
ctx.log.push('14 код: меток ' + NOTE.length); }
"""
QUOTE = r"""
if (!String(o.final_quote || '').trim()) { const ps3 = String(ctx.part3).split(/\n+/).filter(x => x.trim()); const q = (ps3[Math.max(0, ps3.length - 3)] || '').replace(/^[—–]\s*/, '').slice(0, 160); o.final_quote = '«' + q + '»'; ctx.log.push('13 цитата пуста — подставлена из части 3'); }
"""
if PFX:
    HELP += DOF_HELP
    PARSE['02'] += _pre('03','1')
    PARSE['03'] += "\nctx.part1 = fixEnd(ctx.part1);\n"
    PARSE['05'] += _pre('06','2')
    PARSE['06'] += "\nctx.part2 = fixEnd(ctx.part2);\n"
    PARSE['10'] += _pre('11','3') + LEAK10
    PARSE['11'] += LEAK11
    PARSE['14'] += PP14

FINAL=HELP+r"""
const P = $('S13').first().json; const ctx = P.ctx; const j = $input.first().json; addUsage(ctx, j); const raw = TXT(j);
const o = J(raw); const need = ['part2_label','part3_label','part4_label','final_badge','final_title','final_quote','final_button','final_note']; const miss = need.filter(k => !String(o[k] || '').trim()); if (miss.length) throw new Error('13: нет полей ' + miss.join(',')); const c = {}; for (const k of need) c[k] = String(o[k]).trim(); ctx.log.push('13 карточка и метки готовы');
const lint = (t) => { let u = String(t).replace(/(^|\n)[ \t]*[—–-][ \t]*[—–-][ \t]*/g, '$1— ').replace(/([?!])\.(?!\.)/g, '$1').replace(/[ \t]+([,.!?…])/g, '$1').replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n'); return u.trim(); };
for (const k of [1, 2, 3]) { const b = badLang(ctx['part' + k], ctx.lang); if (b) throw new Error('часть ' + k + ': ' + b + ' (не исправлено шагом правки)'); }
const fixP = (t, n) => { t = String(t || ''); const cnt = (x) => x.split(/\n+/).filter(y => y.trim()).length; if (t.length < 1500 || cnt(t) >= 6) return t;
  let x = t.replace(/[ \t]*\n[ \t]*/g, '\n').replace(/([.!?…»"”])[ \t]+(?=[—–][ \t])/g, '$1\n').replace(/([.!?…])[ \t]+(?=«)/g, '$1\n');
  if (cnt(x) < 6) { const sn = x.split(/(?<=[.!?…»"”])\s+(?=[\p{Lu}«"—–])/u); const out = []; let cur = ''; for (const q of sn) { cur = cur ? cur + ' ' + q : q; if (cur.length >= 330) { out.push(cur); cur = ''; } } if (cur) out.push(cur); x = out.join('\n'); }
  const r = x.split(/\n+/).map(y => y.trim()).filter(Boolean).join('\n\n'); ctx.log.push('часть ' + n + ' была слитным текстом (абзацев ' + cnt(t) + ') — разбита запасным разделителем на ' + cnt(r)); return r; };
const story = { headline: ctx.title, hero_name: ctx.hero_name, part1: fixP(lint(ctx.part1), 1), part2: fixP(lint(ctx.part2), 2), part3: fixP(lint(ctx.part3), 3), part4: fixP(lint(ctx.part4), 4), cta_part1: ctx.cta.cta_part1, cta_part2: ctx.cta.cta_part2, part2_label: c.part2_label, part3_label: c.part3_label, part4_label: c.part4_label, final_badge: c.final_badge, final_title: c.final_title, final_lead: ctx.teaser, final_quote: c.final_quote, final_button: c.final_button, final_note: c.final_note };
const cost = Math.round((ctx.usage.in * 0.1 + ctx.usage.out * 0.5) / 100) / 10000;
return [{ json: { story, qc: Object.assign({}, ctx.qc, { edit: ctx.edit }), log: ctx.log, usage: ctx.usage, cost_usd: cost, prompts: ctx.prompts_src, lang_key: String(ctx.lang || ''), debug: { hooks: ctx.hooks, variants: ctx.variants, cliffs: ctx.cliffs } } }];
"""
if EVAL: FINAL=FINAL.replace('{ edit: ctx.edit }','{ edit: ctx.edit, eval: ctx.eval || null, joins: ctx.joins || null }')
FINAL=FINAL.replace('__QUOTE__',QUOTE if PFX else '')

def build():
    w=WF(MODNAME,timeout=1500)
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
      ('meta',"={{ { module:'"+MODKEY+"', model:'gpt-6-luna', duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, error:null, lang_key:$json.lang_key, steps:$json.log, qc:$json.qc, usage:$json.usage, cost_usd:$json.cost_usd, prompts:$json.prompts, debug:$json.debug } }}",'object')],keep=False))
    _AIN=json.dumps(['AI '+_st[0] for _st in STEPS])
    FAILJS="""const j = $input.first().json || {}; let i = 0, o = 0;
for (const n of __AIN__) { try { for (const it of $(n).all()) { const u = (it.json || {}).usage || {}; i += Number(u.input_tokens || 0); o += Number(u.output_tokens || 0); } } catch (e) {} }
let t0 = Date.now(); try { t0 = $('In').first().json.t0 || t0; } catch (e) {}
let at = ''; try { at = $prevNode.name; } catch (e) {}
return [{ json: { ok: false, story: null, meta: { module: __MODKEY__, model: 'gpt-6-luna', duration_s: Math.round((Date.now() - t0) / 100) / 10, error: String(j.fail_msg || (j.error && j.error.message) || j.error || j.message || 'неизвестная ошибка').slice(0, 800), failed_at: at, usage: { in: i, out: o }, cost_usd: Math.round((i * 0.1 + o * 0.5) / 100) / 10000 } } }];""".replace('__AIN__',_AIN).replace('__MODKEY__',json.dumps(MODKEY))
    w.add(js('Fail',FAILJS,'сбор токенов всех выполненных AI-шагов для учёта стоимости неудачной попытки (в Set-выражении ссылка на невыполненный узел падает)'))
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
    w=build(); print('nodes',len(w.nodes)); print('deploy ->',deploy(w,key=MODKEY))
