# 02.12: концовки по 4 МЕТОДАМ (документ docs/FB_comment_endings_4_methods.md) поверх fix_kw2 (KEYWORD_SHARE=1.0).
# ТОЛЬКО 10 генераторов семейства A метода «Да»/ключевое слово (fix_kw2.FAM_A без pruna q8KMMev2zMuKoJG2); FB-генераторы и pruna НЕ трогать. Споры, Kuts Lab, плагин QZDeu, LEGO, xtL47, 7agD, диспетчер — НЕ трогать.
# Семейство A (11): хвост поста cta_part1 + хвост комментария cta_part2. Семейство FB (5): только хвост поста (поле cta).
# Select CTA Variant1: метод M1..M4 по весам 25/25/25/25; сиды — английские примеры документа (языконейтральные ориентиры);
#   язык статьи -> письменность -> регистр (только для алфавитов с регистром) и кавычки по типографике языка; эмодзи 0–4; слова 10–60; разделитель.
# Промпт: блок «РЕЖИМ ПРИЗЫВА»/CTA заменён блоком «КОНЦОВКИ: МЕТОД ПРИЗЫВА» (параметры приходят строкой cta_brief).
# Запасные (Code in JavaScript2 / FB Measure): язык нормализуется; для языка без пака — только 👇 (никакого чужого языка);
#   M3/M4 — без слова; хвост с чужой письменностью (>1% букв) заменяется запасным; 👇 добавляется с учётом бюджета эмодзи.
# Запуск: python3 fix_kw3.py — сухая проверка; python3 fix_kw3.py apply — бэкап *_prekw3.json, updatedAt, PUT, activate.
# Откат: вернуть бэкапы backups/*_prekw3.json, либо в Select CTA Variant1 поставить CTA_METHOD_FORCE = 1..4 / поменять CTA_METHOD_WEIGHTS.
import sys,json,time,re,copy
sys.path.insert(0,'/home/user/ops')
from n8n import req
ST=('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')
FAM_A=['MjMH0iRoOzuJbLej','RVlvOaAwXpwhSfdO','ye78sZ2foRTQTRxd','q8KMMev2zMuKoJG2','AkV9gsTV0YiY9MUL','UFUbCEGDuPLCiOq7','mnwSYUVQzXpIdThK','ql9yQ260z7eog26j','RkrZKhEInU523FzO','dSfkltZhLfdK1nhZ','icmNiVYbr8zDUJmX']
FAM_FB=['N15uCiA6vtuw9ksv','6BCyUdOypyUznHKu','6qFITNr3uAcKIMcM','g3XsxMcRq71wb9LF','2fhPgOdL6EZ1YLZU']
# 02.12 корректировка владельца: pruna (q8KMMev2zMuKoJG2) и все 5 FB-генераторов НЕ трогать. Применяется ровно к 10 workflow семейства A.
EXCLUDED=frozenset(['q8KMMev2zMuKoJG2']+FAM_FB)
FAM_A=[x for x in FAM_A if x not in EXCLUDED]
ALLOWED=frozenset(FAM_A)          # ТОЛЬКО эти 10
assert len(ALLOWED)==10 and not (ALLOWED & EXCLUDED)
K='“[KEYWORD]”'; D='[STORY DETAIL]'
# Сиды: английские примеры документа (хвост комментария — почти дословно; хвост поста — те же, но «в первом комментарии»).
SEEDS={
 '1':{'post':[f"Please type {K} if you're ready for the next part. It is already in the first comment. 👇👇",
   f"Want to know what happens with {D}? Type {K} — the next part is waiting in the first comment. ⬇️",
   f"Type {K} if you're looking forward to the next part. The story continues in the first comment (tap “View all comments” if you can't see it). ❤️👇",
   f"Please type {K} if you'd love to read the rest of this story. Part 2 is in the first comment. 👇",
   f"Want to know what happened next with {D}? Type {K} and keep reading in the first comment. ⬇️"],
  'comm':[f"Please type {K} if you're ready for the final part. The full ending is available below. 👇👇",
   f"Say {K} if you want to read the full story. 👇",
   f"Type {K} if you're looking forward to the final part. ❤️👇",
   f"Please type {K} if you'd love to read the rest of this story about {D}. 👇",
   f"Want to know how {D} ends? Type {K} and discover the full ending below. ⬇️"]},
 '2':{'post':[f"👉 The NEXT PART and the FULL ENDING of the story are already in the first comment. Type {K} if you're excited to discover what happened next. Thank you, everyone! ❤️👇",
   f"THE FULL STORY IS IN THE FIRST COMMENT! Type {K} if you're enjoying this story. ⬇️💬",
   f"👉 The most important part of the story about {D} is still ahead — in the first comment. Type {K} if you're ready. HOPE YOU ENJOY THIS STORY! 👇",
   f"The next part reveals the complete truth about {D}. It is in the first comment. Type {K} if you're following this story. Thank you for reading! ❤️",
   f"NEXT PART — FULL ENDING — in the first comment. Type {K} if you're excited to find out how everything ends. 👇🏻"],
  'comm':[f"👉 The FULL ENDING of the story is available below. Type {K} if you're excited to discover what happened next. Thank you, everyone! ❤️👇",
   f"THE FULL STORY AND FINAL PART ARE HERE! Type {K} if you're enjoying this story. ⬇️💬",
   f"👉 The most important part of the story is still ahead. Type {K} if you're ready for the ending. HOPE YOU ENJOY THIS STORY! 👇",
   f"The final part reveals the complete truth about {D}. Type {K} if you're following this story. Thank you for reading! ❤️",
   f"FULL ENDING — below. Type {K} if you're excited to find out how everything ends. 👇🏻"]},
 '3kw':{'post':[f"WE NEED YOUR FEEDBACK TO KNOW IF YOU ENJOY READING STORIES LIKE THIS. Please say {K} if you'd like to read more stories like this one. The next part is in the first comment. ❤️👇"],
  'comm':[f"WE NEED YOUR FEEDBACK TO KNOW IF YOU ENJOY READING STORIES LIKE THIS. Please say {K} if you'd like to read more stories like this one. ❤️👇"]},
 '3q':{'post':[f"DEAR READERS, YOUR OPINION MATTERS TO US. What would you have done in {D}? Let us know what you think. The story continues in the first comment. 💬",
   f"WE WOULD LOVE TO HEAR FROM YOU! What do you think about {D} so far? The next part is in the first comment. 👇",
   f"ARE YOU ENJOYING THIS STORY? Please share your thoughts. Your feedback helps us choose our future stories. Part 2 is in the first comment. ❤️",
   f"WE WANT TO KNOW WHAT OUR READERS THINK. Who is right in {D}? The story continues in the first comment. 👇"],
  'comm':[f"DEAR READERS, YOUR OPINION MATTERS TO US. Are you interested in more stories like this? Let us know what you think. 💬",
   f"WE WOULD LOVE TO HEAR FROM YOU! What do you think about {D}? The full ending is available below. 👇",
   f"ARE YOU ENJOYING THIS STORY? Please share your thoughts. Your feedback helps us choose our future stories. ❤️",
   f"WE WANT TO KNOW WHAT OUR READERS THINK. Would you enjoy reading more stories like this? Thank you for being with us! 👇"]},
 '4':{'post':[f"NEXT PART and the FULL ENDING are in the first comment. Your comments and reactions help us understand which stories you enjoy most. Thank you for your support. ⬇️💬",
   f"❤️ WE LOVE OUR READERS! Thank you for every kind word, reaction, and comment. Your support means so much to our team. The story continues in the first comment. 👇",
   f"Dear readers, your support inspires us to keep sharing meaningful stories like this one about {D}. Thank you for being part of our community. Part 2 is in the first comment. ❤️👇",
   f"THE STORY CONTINUES IN THE FIRST COMMENT! Thank you to everyone who reads, shares their thoughts, and supports our page. We truly appreciate you. ❤️",
   f"Your support keeps our community alive. Thank you for reading our stories and sharing your emotions with us. Enjoy the next part in the first comment! ⬇️💬"],
  'comm':[f"The FULL ENDING is here. Your comments and reactions help us understand which stories you enjoy most. Thank you for your support. ⬇️💬",
   f"❤️ WE LOVE OUR READERS! Thank you for every kind word, reaction, and comment. Your support means so much to our team. Read the full ending below. 👇",
   f"Dear readers, your support inspires us to keep sharing meaningful stories. Thank you for being part of our community. The final part is below. ❤️👇",
   f"THE FULL ENDING IS HERE! Thank you to everyone who reads, shares their thoughts, and supports our page. We truly appreciate you. ❤️",
   f"Your support keeps our community alive. Thank you for reading our stories and sharing your emotions with us. Enjoy the final part! ⬇️💬"]}}
# Ровно 50 слов документа «50 English keywords for rotation»: слово выбирает КОД (равномерно, без повтора подряд), модель только переводит.
KW_LIST=['YES','STORY','LIFE','WELL','WOW','GO','NEXT','MORE','READY','FINISH','CONTINUE','GOOD','HI','FINAL','ENDING','FULL STORY','NEXT PART','PLEASE','LOVE','HOPE','THANKS','TRUTH','GREAT','SUPER','NICE','AMAZING','BEAUTIFUL','WONDERFUL','INCREDIBLE','INTERESTING','TOUCHING','EMOTIONAL','MOVING','HEART','KINDNESS','FAITH','FAMILY','JUSTICE','RESPECT','BELIEVE','STRONG','BRAVE','POWERFUL','CURIOUS','WAITING','FOLLOWING',"LET'S GO","I'M READY",'TELL ME','KEEP GOING']
assert len(KW_LIST)==50 and len(set(KW_LIST))==50

# Общий JS: язык -> код, письменность, регистр, типографика кавычек, проверка чужой письменности.
LANG_JS=r"""const CTA_LN = { russian:'ru', rus:'ru', 'русский':'ru', english:'en', eng:'en', ukrainian:'uk', ua:'uk', ukr:'uk', 'українська':'uk', polish:'pl', pol:'pl', polski:'pl',
  spanish:'es', esp:'es', 'español':'es', espanol:'es', portuguese:'pt', por:'pt', italian:'it', ita:'it', german:'de', germany:'de', ger:'de', deutsch:'de', french:'fr', france:'fr', fre:'fr',
  romanian:'ro', romunian:'ro', rom:'ro', turkish:'tr', tur:'tr', czech:'cs', cz:'cs', bulgarian:'bg', bul:'bg', hungarian:'hu', hungerian:'hu', hun:'hu', magyar:'hu', georgian:'ka', ge:'ka', geo:'ka', kat:'ka', 'ქართული':'ka',
  armenian:'hy', am:'hy', arm:'hy', serbian:'sr', greek:'el', gr:'el', dutch:'nl', slovak:'sk', croatian:'hr', lithuanian:'lt', latvian:'lv', estonian:'et', ee:'et', finnish:'fi', swedish:'sv', se:'sv',
  danish:'da', dk:'da', norwegian:'no', kazakh:'kk', kz:'kk', azerbaijani:'az', uzbek:'uz', hebrew:'he', arabic:'ar', belarusian:'be', by:'be', japanese:'ja', chinese:'zh' };
const ctaLangKey = (raw) => { const s = String(raw || '').trim().toLowerCase(); if (!s) return 'ru'; if (CTA_LN[s]) return CTA_LN[s];
  if (/^[a-z]{2}$/.test(s)) return s; for (const k of Object.keys(CTA_LN)) if (k.length >= 5 && s.startsWith(k.slice(0, 5))) return CTA_LN[k]; return s.slice(0, 2); };
const ctaScript = (k) => ['ru','uk','bg','be','kk','sr','mk','ky','tg','mn'].includes(k) ? 'cyr' : k === 'ka' ? 'geo' : k === 'hy' ? 'arm' : k === 'el' ? 'grk'
  : k === 'ar' ? 'ara' : k === 'he' ? 'heb' : ['ja','zh','ko'].includes(k) ? 'cjk' : 'lat';
const CTA_RX = { cyr: /[\u0400-\u04FF]/g, geo: /[\u10A0-\u10FF\u1C90-\u1CBF]/g, arm: /[\u0530-\u058F]/g, grk: /[\u0370-\u03FF]/g, ara: /[\u0600-\u06FF]/g, heb: /[\u0590-\u05FF]/g,
  cjk: /[\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]/g, lat: /[A-Za-z\u00C0-\u024F]/g };
const ctaMix = (t, scr) => { t = String(t || ''); let total = 0, good = 0; for (const k of Object.keys(CTA_RX)) { const n = (t.match(CTA_RX[k]) || []).length; total += n; if (k === scr) good = n; } return total ? 100 * (total - good) / total : 0; };
"""

def selector_block(fam):
    return r"""// ==== КОНЦОВКИ ПО 4 МЕТОДАМ (fix_kw3, 02.12; описание: /home/user/ops/modular/CTA_METHODS.md) ====
// Доли методов M1..M4 (в процентах) — менять здесь. CTA_METHOD_FORCE: 0 = случайно по долям; 1..4 = всегда этот метод.
const CTA_METHOD_WEIGHTS = [25, 25, 25, 25];
const CTA_METHOD_FORCE = 0;
const CTA_M3_KW_SHARE = 0.2;     // в методе 3 слово есть только в примере 1 документа (1 из 5) -> 20%; остальные — вопрос без слова
const CTA_FAMILY = '__FAM__';    // 'A' — хвост поста + хвост комментария; 'FB' — только хвост поста
const CTA_SEEDS = __SEEDS__;
const CTA_KW_LIST = __KWLIST__;
__LANGJS__
let ctaRawLang = '';
try { ctaRawLang = $('Edit Fields4').first().json.lang; } catch (e) {}
if (!ctaRawLang) ctaRawLang = $json.lang || $json.language || 'ru';
const CTA_LANG = ctaLangKey(ctaRawLang), CTA_SCRIPT = ctaScript(CTA_LANG);
const CTA_CASED = ['lat', 'cyr', 'grk', 'arm'].includes(CTA_SCRIPT);   // у грузинского, арабского, иврита, CJK регистра нет
const CTA_Q_NATIVE = { ru:'«»', uk:'«»', be:'«»', kk:'«»', es:'«»', fr:'«»', it:'«»', pt:'«»', el:'«»', hy:'«»', ar:'«»', no:'«»',
  de:'„“', cs:'„“', bg:'„“', sk:'„“', lt:'„“', ka:'„“', et:'„“', hr:'„“', sr:'„“', pl:'„”', hu:'„”', ro:'„”', lv:'„”',
  en:'“”', tr:'“”', nl:'“”', az:'“”', uz:'“”', zh:'“”', he:'“”', sv:'””', fi:'””', da:'»«', ja:'「」' };
const cRnd = (a) => a[Math.floor(Math.random() * a.length)];
const CTA_METHOD_NAMES = {
  1: 'M1 «ключевое слово + просьба следующей части»: просим написать слово, если читатель готов к следующей части; продолжение/полное окончание уже ниже',
  2: 'M2 «ключевое слово + анонс полной истории»: объявляем, что СЛЕДУЮЩАЯ ЧАСТЬ и ПОЛНЫЙ ФИНАЛ уже ниже, и просим написать слово',
  3: 'M3 «отклик и интерес читателей»: спрашиваем мнение, понравилась ли история, хотят ли ещё такие',
  4: 'M4 «поддержка и благодарность сообществу»: благодарим за реакции, комментарии и поддержку; финал ниже; без ключевого слова'
};
let CTA_METHOD = Number(CTA_METHOD_FORCE) || 0;
if (!(CTA_METHOD >= 1 && CTA_METHOD <= 4)) {
  const tot = CTA_METHOD_WEIGHTS.reduce((a, b) => a + b, 0);
  let x = Math.random() * tot; CTA_METHOD = 4;
  for (let i = 0; i < 4; i++) { if (x < CTA_METHOD_WEIGHTS[i]) { CTA_METHOD = i + 1; break; } x -= CTA_METHOD_WEIGHTS[i]; }
}
const CTA_KW_NEED = CTA_METHOD <= 2 || (CTA_METHOD === 3 && Math.random() < CTA_M3_KW_SHARE);
const cPool = CTA_SEEDS[CTA_METHOD === 3 ? (CTA_KW_NEED ? '3kw' : '3q') : String(CTA_METHOD)];
// Ключевое слово: КОД берёт случайно из 50 слов документа, без повтора подряд (память — static data workflow, работает в боевых запусках)
let CTA_KW_EN = '';
if (CTA_KW_NEED) {
  let last = ''; let sd = null;
  try { sd = $getWorkflowStaticData('global'); last = sd.cta_last_kw || ''; } catch (e) {}
  const pool = CTA_KW_LIST.filter(w => w !== last);
  CTA_KW_EN = cRnd(pool.length ? pool : CTA_KW_LIST);
  try { if (sd) sd.cta_last_kw = CTA_KW_EN; } catch (e) {}
}
const CTA_KW_SRC = CTA_KW_NEED ? 'list:' + CTA_KW_EN : 'none';
const CTA_KW_CASE = CTA_CASED ? cRnd(['upper', 'upper', 'capital', 'lower']) : 'none';
const qNative = CTA_Q_NATIVE[CTA_LANG] || (CTA_SCRIPT === 'cyr' ? '«»' : '“”');
const CTA_KW_QUOTES = CTA_SCRIPT === 'lat' || CTA_SCRIPT === 'cyr' || CTA_SCRIPT === 'grk' ? cRnd([qNative, qNative, "''", 'none']) : cRnd([qNative, qNative, 'none']);
const cRange = (post) => cRnd(post ? [[15, 30], [25, 45], [40, 60]] : [[10, 25], [20, 40], [35, 60]]);
const cEmo = () => Math.floor(Math.random() * 5);          // 0..4
const cSep = (emo) => { const s = cRnd(['none', 'none', '—', '|', '👇', '⬇️']); return (emo === 0 && /👇|⬇️/.test(s)) ? '—' : s; };
const CTA_W1 = cRange(true), CTA_W2 = cRange(false), CTA_E1 = cEmo(), CTA_E2 = cEmo();
const CTA_S1 = cSep(CTA_E1), CTA_S2 = cSep(CTA_E2);
const CASE_TXT = { upper: 'ЗАГЛАВНЫМИ буквами (как YES)', capital: 'с заглавной первой буквой (как Yes)', lower: 'строчными буквами (как yes)',
  none: 'обычным написанием (в письменности этого языка нет заглавных букв — регистр не применяй)' };
const Q_TXT = (q) => q === 'none' ? 'без кавычек' : ('в кавычках ' + q[0] + '…' + q[1]);
const SEP_TXT = (s) => s === 'none' ? 'без разделителя' : ('один раз используй разделитель «' + s + '» между фразами' + (/👇|⬇️/.test(s) ? ' (он входит в число эмодзи)' : ''));
const kwLine = !CTA_KW_NEED
  ? 'КЛЮЧЕВОЕ СЛОВО: НЕ НУЖНО. В этой концовке не проси написать какое-либо конкретное слово.'
  : ('КЛЮЧЕВОЕ СЛОВО (английский оригинал): ' + CTA_KW_EN + '. ОБЯЗАТЕЛЬНО. Переведи его на язык вывода естественным коротким эквивалентом — одно слово или короткая фраза, как написал бы носитель в комментарии (для английского оставь как есть); письменностью языка вывода, без латиницы и транслита в нелатинских языках. Не заменяй его другим словом и не придумывай своё по сюжету.'
    + ' Напиши его ' + CASE_TXT[CTA_KW_CASE] + ', ' + Q_TXT(CTA_KW_QUOTES) + '.'
    + (CTA_FAMILY === 'A' ? ' Слово, регистр и кавычки ОДИНАКОВЫЕ в cta_part1 и cta_part2.' : ''));
const tailLine = (nm, w, e, s) => nm + ': ' + w[0] + '–' + w[1] + ' слов языка вывода; эмодзи ровно ' + e + (e ? ' (из ❤️ 👇 ⬇️ 💬 👉 🙏 🔥 ✨ 😢)' : ' — ни одного эмодзи') + '; ' + SEP_TXT(s) + '.';
const CTA_BRIEF = ['ЯЗЫК КОНЦОВОК: язык вывода (код ' + CTA_LANG + '), только его письменность.',
  'МЕТОД ' + CTA_METHOD + ': ' + CTA_METHOD_NAMES[CTA_METHOD] + (CTA_METHOD === 3 ? (CTA_KW_NEED ? ' (вариант со словом)' : ' (вариант-вопрос без слова)') : ''),
  kwLine,
  tailLine(CTA_FAMILY === 'A' ? 'cta_part1 (хвост поста)' : 'cta (хвост поста)', CTA_W1, CTA_E1, CTA_S1)]
  .concat(CTA_FAMILY === 'A' ? [tailLine('cta_part2 (хвост комментария)', CTA_W2, CTA_E2, CTA_S2)] : []).join('\n');
const CTA_OUT = {
  cta_mode: 'keyword', cta_method: CTA_METHOD, cta_kw_need: CTA_KW_NEED, cta_kw_en: CTA_KW_EN, cta_kw_source: CTA_KW_SRC, cta_lang_key: CTA_LANG, cta_script: CTA_SCRIPT,
  cta_kw_case: CTA_KW_CASE, cta_kw_quotes: CTA_KW_QUOTES, cta_words1: CTA_W1.join('-'), cta_words2: CTA_W2.join('-'),
  cta_emoji1: CTA_E1, cta_emoji2: CTA_E2, cta_sep1: CTA_S1, cta_sep2: CTA_S2, cta_brief: CTA_BRIEF,
  cta_seed_category: 'method' + CTA_METHOD, cta_seed_text: cRnd(cPool.post), cta2_seed_text: cRnd(cPool.comm)
};
""".replace('__FAM__',fam).replace('__SEEDS__',json.dumps(SEEDS,ensure_ascii=False)).replace('__KWLIST__',json.dumps(KW_LIST)).replace('__LANGJS__',LANG_JS)

RULES=("- Четыре метода концовки: M1 — ключевое слово + просьба о следующей части (напишите слово, если готовы; продолжение/окончание уже ниже); M2 — ключевое слово + анонс, что СЛЕДУЮЩАЯ ЧАСТЬ и ПОЛНЫЙ ФИНАЛ уже ниже; M3 — отклик читателей: ваше мнение, понравилась ли история, хотите ли ещё такие (со словом или вопросом); M4 — благодарность сообществу за реакции, комментарии и поддержку, финал ниже, без ключевого слова. Пиши строго в выбранном МЕТОДЕ.\n"
 "- Сид — английский пример из документа заказчика, только ориентир по структуре и интонации. НЕ переводи его дословно: сразу пиши естественный текст на ЯЗЫКЕ ВЫВОДА, как написал бы носитель; своё вступление и своё закрытие фразы; не используй одну и ту же типовую фразу в разных историях. ЗАГЛАВНЫЕ фразы сида можно передать заглавными, если в письменности языка есть регистр.\n"
 "- Язык: концовка целиком на языке вывода и его письменностью; ни одного английского слова (кроме разрешённых названий вроде Facebook), без транслита.\n"
 "- Контекст обязателен: каждая концовка ссылается на ЭТУ историю (ситуация, предмет, поступок, вопрос, герой по роли), а не шаблонная. «[STORY DETAIL]» в сиде замени такой деталью, без раскрытия развязки.\n"
 "- Ключевое слово (только если оно ОБЯЗАТЕЛЬНО): его выбрал код из списка документа — только ПЕРЕВЕДИ его коротким естественным эквивалентом на язык вывода (одно слово или короткая фраза); не заменяй другим и не придумывай своё. «[KEYWORD]» в сиде замени этим переводом в заданном регистре и кавычках (кавычки сида не переносить).\n"
 "- Если ключевое слово НЕ НУЖНО — не проси написать никакое конкретное слово (в M3 можно задать вопрос и попросить поделиться мнением).\n"
 "- ЗАПРЕЩЕНО: писать, что Facebook требует лайков, реакций или комментариев, чтобы показать историю или финал; обещать или намекать, что продолжение/финал откроются только после лайка, реакции или комментария («поставьте лайк — и узнаете финал», «чтобы прочитать финал, напишите…», «напишите слово, и я пришлю»). Продолжение и финал доступны всем: слово/мнение — просьба, а не условие. Лайк не проси.\n"
 "- Длина, количество эмодзи и разделитель — строго по параметрам (слова считаются вместе с ключевым словом; эмодзи сида не переноси, если их больше заданного). Без ссылок, без слов «редакция» и «автор».\n")
BLOCK_A=("=== КОНЦОВКИ: МЕТОД ПРИЗЫВА (выбран кодом; общий для cta_part1 и cta_part2) ===\n"
 "ПАРАМЕТРЫ (соблюдай точно):\n{{ $('Select CTA Variant1').first().json.cta_brief }}\n\n"
 "СИД ХВОСТА ПОСТА cta_part1 (английский пример, только ориентир): {{ $('Select CTA Variant1').first().json.cta_seed_text }}\n"
 "СИД ХВОСТА КОММЕНТАРИЯ cta_part2 (английский пример, только ориентир): {{ $('Select CTA Variant1').first().json.cta2_seed_text }}\n\n"
 "Правила:\n"+RULES+
 "- cta_part1 стоит в конце поста после обрыва части 1: обязательно скажи, что продолжение уже в первом комментарии (можно добавить совет нажать «Показать все комментарии» на языке вывода); 1–4 короткие строки через \\n.\n"
 "- cta_part2 стоит в конце комментария перед финальной частью по ссылке: скажи, что финал/окончание ниже (по ссылке), саму ссылку не пиши; одной строкой, без переносов.\n"
 "- cta_part1 и cta_part2 — РАЗНЫЕ тексты, но ОДИН И ТОТ ЖЕ метод и (если нужно) ОДНО И ТО ЖЕ ключевое слово (тот же перевод) буква в букву.\n\n")
SELF_A="9. Концовки: cta_part1 и cta_part2 на языке вывода, в заданном МЕТОДЕ, привязаны к сюжету, длина и эмодзи по параметрам, ключевое слово (если нужно) — перевод слова от кода, одинаковое в обоих, нет обещаний «финал только после лайка/комментария» и нет «Facebook требует»?\n"
BLOCK_FB=("=== CTA (поле cta: блок в конце поста; МЕТОД ПРИЗЫВА выбран кодом) ===\n"
 "ПАРАМЕТРЫ (соблюдай точно):\n{{ $('Select CTA Variant1').first().json.cta_brief }}\n\n"
 "СИД (английский пример, только ориентир): {{ $('Select CTA Variant1').first().json.cta_seed_text }}\n\n"
 "Правила:\n"+RULES+
 "- Блок стоит в самом конце поста после обрыва: обязательно скажи, что окончание истории уже в первом комментарии (можно добавить совет нажать «Показать все комментарии» на языке вывода); 1–4 короткие строки через перенос.\n")
SELF_FB="7. Блок cta: на языке вывода, в заданном МЕТОДЕ, привязан к сюжету, длина и эмодзи по параметрам, ключевое слово (если нужно) — перевод слова от кода в заданном регистре и кавычках, нет обещаний «финал только после лайка/комментария» и нет «Facebook требует»?\n"

# --- запасные шаблоны (Code in JavaScript2 / FB Measure) ---
NEUTRAL=r"""// fix_kw3: язык нормализуется; для языка без пака — только 👇 (никакого текста на чужом языке); M3/M4 — запасной без слова;
// хвост с чужой письменностью (>1% букв) заменяется запасным; 👇 добавляется с учётом бюджета эмодзи метода.
__LANGJS__const NEUTRAL_FB = {
  ru: { p1: '❤️ Спасибо, что дочитали до этого места.\nПродолжение уже в первом комментарии.', p2: '❤️ Спасибо, что были с нами! Финал истории — по ссылке ниже' },
  en: { p1: '❤️ Thank you for reading this far.\nThe rest of the story is in the first comment.', p2: '❤️ Thank you for staying with us! The ending is at the link below' },
  pl: { p1: '❤️ Dziękujemy, że czytasz aż do tego miejsca.\nDalszy ciąg jest w pierwszym komentarzu.', p2: '❤️ Dziękujemy, że jesteś z nami! Zakończenie historii pod linkiem poniżej' },
  uk: { p1: '❤️ Дякуємо, що дочитали до цього місця.\nПродовження вже в першому коментарі.', p2: '❤️ Дякуємо, що були з нами! Фінал історії — за посиланням нижче' },
  es: { p1: '❤️ Gracias por leer hasta aquí.\nLa continuación está en el primer comentario.', p2: '❤️ ¡Gracias por acompañarnos! El final está en el enlace de abajo' }
};
const CTA_PK = ctaLangKey(__RAW__), CTA_SCR = ctaScript(CTA_PK);
const pack = T[CTA_PK] || { p1: [() => '👇'], p2: '👇' };     // нет пака для языка — только эмодзи, без чужого языка
let CTA_M = 0, CTA_EMO = {};
try { const c = $('Select CTA Variant1').first().json; CTA_M = Number(c.cta_method) || 0; CTA_EMO = { p1: c.cta_emoji1, p2: c.cta_emoji2 }; } catch (e) {}
if (CTA_M >= 3 && T[CTA_PK]) { const nf = NEUTRAL_FB[CTA_PK]; pack.p1 = [() => nf.p1]; pack.p2 = nf.p2; }
const EMO_RE = /\p{Extended_Pictographic}/gu;
"""
OLD_ARROW="const ensureArrow = (t) => {\n  if (t.includes('👇')) return t;\n"
NEW_ARROW=("const ensureArrow = (t, budget) => {\n  if (/👇|⬇|👉|🔽/.test(t)) return t;\n"
 "  if (budget === 0 || (t.match(EMO_RE) || []).length >= 4) return t;   // fix_kw3: эмодзи 0–4 по параметрам метода\n")

def patch_selector(js,fam):
    assert 'CTA_METHOD_WEIGHTS' not in js and js.count("// Language variable")==1 and js.count("    target_language: targetLanguage")==1
    assert 'const KEYWORD_SHARE = 1.0;' in js
    js=js.replace("// Language variable",selector_block(fam)+"// Language variable",1)
    js=js.replace("    target_language: targetLanguage","    ...CTA_OUT,\n    target_language: targetLanguage",1)
    return js
def patch_fallback(js,fam):
    anchor="const pack = T[langKey] || T.en;\n" if fam=='A' else "const pack = T[L.lang_key] || T.en;\n"
    raw='lang' if fam=='A' else 'L.lang_key'
    assert js.count(anchor)==1 and js.count(OLD_ARROW)==1 and 'NEUTRAL_FB' not in js and '«Да»' not in js
    js=js.replace(anchor,NEUTRAL.replace('__LANGJS__',LANG_JS).replace('__RAW__',raw),1).replace(OLD_ARROW,NEW_ARROW,1)
    if fam=='A':
        o1="if (isEmpty(cta1)) { cta1 = pick(pack.p1)(name); ctaSource = 'fallback'; }"; assert js.count(o1)==1
        js=js.replace(o1,"// fix_kw3: хвост не той письменностью -> как пустой (будет запасной на языке статьи)\nconst CTA_MIX1 = ctaMix(cta1, CTA_SCR), CTA_MIX2 = ctaMix(cta2, CTA_SCR);\nif (CTA_MIX1 > 1) cta1 = '';\nif (CTA_MIX2 > 1) cta2 = '';\nconst fb1 = isEmpty(cta1), fb2 = isEmpty(cta2);\n"+o1,1)
        o2="cta1 = ensureArrow(cta1);\ncta2 = ensureArrow(cta2);"; assert js.count(o2)==1
        js=js.replace(o2,"cta1 = ensureArrow(cta1, fb1 ? undefined : CTA_EMO.p1);\ncta2 = ensureArrow(cta2, fb2 ? undefined : CTA_EMO.p2);",1)
        o3="cta_source: ctaSource, cta_lang: langKey }"; assert js.count(o3)==1
        js=js.replace(o3,"cta_source: ctaSource, cta_lang: langKey, cta_mix: [Math.round(CTA_MIX1 * 10) / 10, Math.round(CTA_MIX2 * 10) / 10] }",1)
    else:
        o="let cta = clean(story.cta);\nlet ctaSource = 'model';\n"; assert js.count(o)==1
        js=js.replace(o,o+"const CTA_MIX1 = ctaMix(cta, CTA_SCR);\nif (CTA_MIX1 > 1) { cta = ''; ctaSource = 'script_fix'; }   // fix_kw3: не та письменность -> запасной\n",1)
        o2="if (isEmpty(cta)) { cta = pick(pack.p1)(''); ctaSource = 'fallback'; }"; assert js.count(o2)==1
        js=js.replace(o2,"if (isEmpty(cta)) { cta = pick(pack.p1)(''); if (ctaSource === 'model') ctaSource = 'fallback'; }",1)
        o3="cta = ensureArrow(cta).replace("; assert js.count(o3)==1
        js=js.replace(o3,"cta = ensureArrow(cta, ctaSource === 'model' ? CTA_EMO.p1 : undefined).replace(",1)
    return js
REA=re.compile(r"=== CTA_PART1 \(используется сид, его надо переписать, а не копировать\) ===\n.*?(?==== САМОПРОВЕРКА ПЕРЕД ОТВЕТОМ ===)",re.S)
REF=re.compile(r"=== CTA \(поле cta: блок в конце поста; используется сид, его надо переписать, а не копировать\) ===\n.*?(?=В поле post этот блок НЕ пиши\.)",re.S)
def patch(nd,fam):
    nd['Select CTA Variant1']['parameters']['jsCode']=patch_selector(nd['Select CTA Variant1']['parameters']['jsCode'],fam)
    fbnode='Code in JavaScript2' if fam=='A' else 'FB Measure'
    nd[fbnode]['parameters']['jsCode']=patch_fallback(nd[fbnode]['parameters']['jsCode'],fam)
    if fam=='A':
        rs=[a for a in nd['Render Story Prompt']['parameters']['assignments']['assignments'] if a['name']=='system_prompt'][0]; v=rs['value']
        assert len(REA.findall(v))==1 and 'РЕЖИМ ПРИЗЫВА' in v
        v=REA.sub(lambda m:BLOCK_A,v,count=1)
        o="\n\n=== ФОРМАТ ВЫВОДА ==="; assert v.count(o)==1 and v.count("8. Блок перехода:")==1
        v=v.replace(o,"\n"+SELF_A.rstrip('\n')+o,1)
        rs['value']=v
    else:
        vals=nd['FB Story Writer']['parameters']['responses']['values']; sysm=[x for x in vals if x.get('role')=='system'][0]; v=sysm['content']
        assert len(REF.findall(v))==1
        v=REF.sub(lambda m:BLOCK_FB,v,count=1)
        o="\n\n=== ФОРМАТ ОТВЕТА ==="; assert v.count(o)==1 and v.count("6. Финал:")==1
        v=v.replace(o,"\n"+SELF_FB.rstrip('\n')+o,1)
        sysm['content']=v
def check_nodes(nd,fam):
    need=['Select CTA Variant1','Code in JavaScript2','Render Story Prompt'] if fam=='A' else ['Select CTA Variant1','FB Measure','FB Story Writer']
    return all(k in nd for k in need)
if __name__=='__main__':
    apply=len(sys.argv)>1 and sys.argv[1]=='apply'
    for fam,ids in (('A',FAM_A),):          # FB не применяется (код для FB оставлен, но не вызывается)
        for wid in ids:
            w=req('GET','/api/v1/workflows/'+wid); nd={n['name']:n for n in w['nodes']}
            try: assert check_nodes(nd,fam); patch(copy.deepcopy(nd),fam); ok=True
            except AssertionError as e: ok=False; print('   assert',e)
            print(fam,wid,'|',w['name'][:44],'| updatedAt',w['updatedAt'][:19],'| можно',ok)
            if not (ok and apply): continue
            assert wid in ALLOWED and wid not in EXCLUDED and len(ALLOWED)==10,'id не из списка 10 — СТОП'
            json.dump(w,open(f'/home/user/ops/backups/{wid}_{int(time.time())}_prekw3.json','w'),ensure_ascii=False)
            patch(nd,fam)
            cur=req('GET','/api/v1/workflows/'+wid); assert cur['updatedAt']==w['updatedAt'],'изменился во время работы'
            req('PUT','/api/v1/workflows/'+wid,{'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':{k:v for k,v in w['settings'].items() if k in ST}})
            req('POST',f'/api/v1/workflows/{wid}/activate')
            v=req('GET','/api/v1/workflows/'+wid); vn={n['name']:n for n in v['nodes']}; sj=vn['Select CTA Variant1']['parameters']['jsCode']
            print('   проверка: active',v['active'],'| CTA_METHOD_WEIGHTS','CTA_METHOD_WEIGHTS = [25, 25, 25, 25]' in sj,'| FORCE=0','CTA_METHOD_FORCE = 0;' in sj,'| узлов',len(v['nodes']),'было',len(w['nodes']))
