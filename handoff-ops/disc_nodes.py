import json,copy
SYS=open('/home/user/ops/prompts/discussion_system_v9.txt').read()
NAMES={'ge':'Georgian','gr':'Greek','cz':'Czech','se':'Swedish','dk':'Danish','ee':'Estonian','am':'Armenian','by':'Belarusian','kz':'Kazakh','ru':'Russian','russian':'Russian','en':'English','english':'English','uk':'Ukrainian','ukrainian':'Ukrainian','ua':'Ukrainian','pl':'Polish','polish':'Polish','es':'Spanish','spanish':'Spanish','pt':'Portuguese','portuguese':'Portuguese','it':'Italian','italian':'Italian','de':'German','german':'German','germany':'German','fr':'French','french':'French','france':'French','ro':'Romanian','romanian':'Romanian','romunian':'Romanian','tr':'Turkish','turkish':'Turkish','cs':'Czech','czech':'Czech','bg':'Bulgarian','bulgarian':'Bulgarian','hu':'Hungarian','hungarian':'Hungarian','hungerian':'Hungarian','ka':'Georgian','georgian':'Georgian','hy':'Armenian','armenian':'Armenian','sr':'Serbian','serbian':'Serbian','el':'Greek','greek':'Greek','nl':'Dutch','dutch':'Dutch','sk':'Slovak','slovak':'Slovak','hr':'Croatian','croatian':'Croatian','lt':'Lithuanian','lv':'Latvian','et':'Estonian','fi':'Finnish','sv':'Swedish','da':'Danish','no':'Norwegian','kk':'Kazakh','az':'Azerbaijani','uz':'Uzbek','he':'Hebrew','ar':'Arabic','be':'Belarusian'}

INPUT_JS="""// Discussion Input: builds the OpenAI request for the «У каждого своя правда» block from parts 1 and 2.
const a = $('Assemble Base').first().json;
let raw = ''; try { raw = String($('Edit Fields4').first().json.lang || '').trim(); } catch (e) {}
const NAMES = %s;
const language = NAMES[raw.toLowerCase()] || raw || 'the language of the story';
const SYS = %s;
const pick = (arr) => { const tot = arr.reduce((t, x) => t + x[1], 0); let r = Math.random() * tot; for (const [txt, w] of arr) { if (r < w) return txt; r -= w; } return arr[0][0]; };
const INVITE = [['Нам интересно ваше мнение, пусть даже в двух словах.', 40], ['Нам важно ваше мнение — хоть в двух словах.', 14], ['Нам правда интересно, что думаете вы.', 14], ['Нам интересен ваш взгляд, пусть даже коротко.', 12], ['Очень хочется узнать ваше мнение, пусть и в паре слов.', 10], ['Ваше мнение нам небезразлично, пусть даже в двух словах.', 10]];
const HEART = [['❤️ Мы любим наших подписчиков! Вы у нас невероятно активные и неравнодушные. Ваши комментарии помогают другим взглянуть на ситуацию совершенно иначе.', 1], ['❤️ Вы — лучшие, и мы это знаем! Вы не проходите мимо и всегда горячо отзываетесь. Благодаря вашим комментариям другие замечают то, что раньше пропускали.', 1], ['❤️ Спасибо, что вы такие неравнодушные! Мы по-настоящему любим наших подписчиков. Благодаря вашим комментариям история открывается другим с новой стороны.', 1], ['❤️ Нам повезло с вами: вы активные, живые и небезразличные. Благодаря вашим комментариям даже знакомая ситуация вдруг выглядит по-другому.', 1], ['❤️ Любим вас за то, что вы не молчите и не остаётесь равнодушными. Ваши комментарии помогают другим понять то, о чём они и не думали.', 1], ['❤️ Вы у нас особенные: неравнодушные, искренние, настоящие. Ваши комментарии заставляют других посмотреть на историю по-новому.', 1], ['❤️ Наши подписчики — это самое ценное, что у нас есть. Вы всегда откликаетесь, и благодаря вашим комментариям другие видят больше.', 1], ['❤️ Приятно знать, что нас читают такие внимательные и неравнодушные люди. Ваши комментарии помогают взглянуть на ситуацию с другой стороны.', 1]];
const TAIL2 = 'Спасибо за поддержку нашей редакции! 👍👍👍\\n\\nПродолжение уже ждёт вас здесь 👇👇👇';
const HINTS = ['начни с благодарности подписчикам', 'начни с признания в любви к подписчикам', 'начни с комплимента их неравнодушию', 'начни с короткого восклицания', 'начни со слов про комментарии и мнения', 'построй из трёх очень коротких предложений', 'построй из двух предложений, второе длиннее', 'начни с обращения к ним напрямую, на «вы»', 'начни с мысли, что без них истории были бы не такими', 'начни со слов, что вы замечаете каждый комментарий'];
const invite = pick(INVITE), heart = pick(HEART), hint = HINTS[Math.floor(Math.random() * HINTS.length)];
const userMsg = 'Создай дискуссионный блок на основании следующей истории.\\n\\nЯзык результата: ' + language + '\\n\\nСид приглашения: ' + invite + '\\n\\nСид абзаца ❤️: ' + heart + '\\nПодсказка по построению абзаца ❤️: ' + hint + '\\n\\nШАБЛОН АБЗАЦЕВ 2 И 3:\\n' + TAIL2 + '\\n\\nЧАСТЬ 1:\\n' + a.part1 + '\\n\\nЧАСТЬ 2:\\n' + a.part2;
return [{ json: { language, heart, body: { model: 'gpt-5.6-luna', max_output_tokens: 4000, input: [ { role: 'system', content: SYS }, { role: 'user', content: userMsg } ] } } }];
""" % (json.dumps(NAMES,ensure_ascii=False), json.dumps(SYS,ensure_ascii=False))

CHECK_FN="""const CJK = /[\\u3040-\\u30ff\\u3400-\\u4dbf\\u4e00-\\u9fff\\uac00-\\ud7af]+/g;
function textOf(r) { try { return (r.output || []).filter(o => o.type === 'message').map(o => (o.content || []).map(c => c.text || '').join('')).join('\\n'); } catch (e) { return ''; } }
function tidy(t, lang) {
  let x = String(t || '').replace(/\\r\\n?/g, '\\n');
  x = x.replace(/^```[a-z]*\\n?/i, '').replace(/```$/,'').trim();
  let contaminated = false;
  if (!/^(chinese|japanese|korean)/i.test(lang || '')) { CJK.lastIndex = 0; if (CJK.test(x)) { contaminated = true; CJK.lastIndex = 0; x = x.replace(CJK, ''); } }
  x = x.replace(/[ \\t]+\\n/g, '\\n').replace(/[ \\t]{2,}/g, ' ');
  const hi = x.indexOf('❤');
  if (hi > 0 && x[hi - 1] !== '\\n') x = x.slice(0, hi).replace(/[ \\t]+$/, '') + '\\n\\n' + x.slice(hi);
  x = x.replace(/\\n{3,}/g, '\\n\\n').trim();
  return { text: x, contaminated };
}
function judge(r, lang, seed) {
  const t = tidy(textOf(r), lang);
  const words = t.text.split(/\\s+/).filter(Boolean).length;
  const paras = t.text.split(/\\n\\n/).filter(s => s.trim()).length;
  const reasons = [];
  if (!t.text) reasons.push('empty');
  if (t.text && t.text.startsWith('🔥')) reasons.push('has_header');
  if (t.text && t.text.indexOf('❤') < 0) reasons.push('no_heart');
  if (t.text && (words < 70 || words > 210)) reasons.push('words=' + words);
  if (t.text && paras < 6) reasons.push('paras=' + paras);
  { const ps = t.text.split(/\\n\\n/).filter(x => x.trim()); const hi = ps.findIndex(x => x.indexOf('❤') >= 0); const before = hi > 0 ? ps[hi - 1] : ''; if (t.text && !/[?؟¿;՞]/.test(before)) reasons.push('no_question'); }
  { const hp = (t.text.split(/\\n\\n/).find(x => x.indexOf('❤') >= 0) || ''); const nz = (x) => String(x).toLowerCase().replace(/[^\\p{L}]/gu, ''); if (seed && hp && nz(hp) === nz(seed)) reasons.push('heart_copy'); }
  { const CW = {Russian:/комментар/i, Ukrainian:/коментар/i, English:/comment/i, Spanish:/comentari/i, Portuguese:/coment[áa]ri/i, German:/kommentar/i, French:/commentaire/i, Italian:/comment/i, Czech:/koment/i, Slovak:/koment/i, Romanian:/comentari/i, Polish:/komentar/i, Bulgarian:/коментар/i, Turkish:/yorum/i, Georgian:/კომენტარ/, Hungarian:/komment|hozzászól/i, Dutch:/reactie|comment/i, Croatian:/komentar/i, Serbian:/коментар|komentar/i, Greek:/σχόλι/i, Armenian:/մեկնաբան/i, Lithuanian:/komentar/i, Latvian:/komentār/i, Estonian:/kommentaar/i, Finnish:/komment/i, Swedish:/kommentar/i, Danish:/kommentar/i, Norwegian:/kommentar/i, Kazakh:/пікір|коммент/i, Azerbaijani:/şərh/i, Uzbek:/izoh|sharh|fikr/i, Hebrew:/תגוב/, Arabic:/تعليق|تعليقات/, Belarusian:/каментар/i}; const hp2 = (t.text.split(/\\n\\n/).find(x => x.indexOf('❤') >= 0) || ''); if (hp2 && CW[lang] && !CW[lang].test(hp2)) reasons.push('no_comment_word'); }
  if (/https?:\\/\\/|www\\./i.test(t.text)) reasons.push('url');
  if (t.contaminated) reasons.push('foreign_script');
  if (t.text && !/^(russian|ukrainian|bulgarian|serbian|macedonian|belarusian|kazakh)/i.test(lang || '') && /[\\u0400-\\u04FF]/.test(t.text)) reasons.push('cyrillic');
  const soft = !!t.text && !t.text.startsWith('🔥') && t.text.indexOf('❤') > 0 && words >= 55 && words <= 240 && paras >= 5 && !/https?:\\/\\/|www\\./i.test(t.text);
  return { text: t.text, ok: reasons.length === 0, soft, reasons, words, tokens: (r.usage && r.usage.total_tokens) || 0 };
}
"""

CHECK_JS="// Discussion Check: validates the first answer (format, length, no links, no stray foreign script).\n"+CHECK_FN+"""
const lang = $('Discussion Input').first().json.language;
const j = judge($input.first().json, lang, $('Discussion Input').first().json.heart);
return [{ json: { ok: j.ok, reasons: j.reasons, words: j.words } }];
"""

MERGE_JS="""// Assemble Outputs2 (discussion version): takes the base assembly and puts the «У каждого своя правда» block
// at the end of part 2 instead of the old call-to-action. If the AI fails twice, the comment goes out WITHOUT any call to action.
"""+CHECK_FN+"""
const a = $('Assemble Base').first().json;
const lang = $('Discussion Input').first().json.language;
const MAX_BREAKS = 95;
const countBreaks = (t) => (String(t).match(/\\n/g) || []).length;
function fitBreaks(text, max, protectedLines = []) {
  const isProtected = (line) => protectedLines.includes(String(line).trim());
  let t = text;
  if (countBreaks(t) <= max) return t;
  t = t.replace(/\\n{2,}/g, '\\n');
  if (countBreaks(t) <= max) return t;
  let parts = t.split('\\n');
  let guard = 0;
  while (parts.length - 1 > max && parts.length > 1 && guard < 5000) {
    guard++;
    let idx = -1, min = Infinity;
    for (let i = 0; i < parts.length; i++) {
      if (isProtected(parts[i])) continue;
      const prevOk = i > 0 && !isProtected(parts[i - 1]);
      const nextOk = i < parts.length - 1 && !isProtected(parts[i + 1]);
      if (!prevOk && !nextOk) continue;
      if (parts[i].length < min) { min = parts[i].length; idx = i; }
    }
    if (idx === -1) break;
    const prevOk = idx > 0 && !isProtected(parts[idx - 1]);
    if (prevOk) { parts[idx - 1] = (parts[idx - 1] + ' ' + parts[idx]).trim(); parts.splice(idx, 1); }
    else { parts[idx + 1] = (parts[idx] + ' ' + parts[idx + 1]).trim(); parts.splice(idx, 1); }
  }
  if (parts.length - 1 > max) { const head = parts.slice(0, max); const tail = parts.slice(max).join(' ').trim(); parts = head.concat([tail]); }
  return parts.join('\\n');
}
const BAIT = /(лайк|поставьте|напишите|поставте|напишіть|\\blike\\b|\\bcomment\\b|aimez|écrivez|curt(?:a|am|ir)|escreva|me gusta|escribe|dejte|napište|gefällt|schreib|lubi|polub|napisz|metti|scrivi|apreciez|scrie|ლაიქ|დაწერ|lájk|írd be|írja|γράψτε|σχολιάστε|napíšte|schrijf|vind ik leuk|напишете|харесайте|lajkaj|napiši|напиши|рахмет деп|beğen|yazın|patik|parašykite|rakstiet|kirjuta|kirjoita|skriv|beğen|yoz|כתבו|לייק|اكتب|أعجبني|лайкніце|напішыце)/i;
const FALL = {"Russian": "Продолжение — в первом комментарии 👇", "English": "The story continues in the first comment 👇", "Spanish": "La historia continúa en el primer comentario 👇", "Portuguese": "A história continua no primeiro comentário 👇", "Polish": "Ciąg dalszy w pierwszym komentarzu 👇", "Ukrainian": "Продовження — у першому коментарі 👇", "German": "Die Geschichte geht im ersten Kommentar weiter 👇", "French": "La suite est dans le premier commentaire 👇", "Italian": "Il seguito è nel primo commento 👇", "Czech": "Pokračování je v prvním komentáři 👇", "Slovak": "Pokračovanie je v prvom komentári 👇", "Romanian": "Continuarea e în primul comentariu 👇", "Bulgarian": "Продължението е в първия коментар 👇", "Turkish": "Hikâyenin devamı ilk yorumda 👇", "Hungarian": "A folytatás az első hozzászólásban 👇", "Dutch": "Het vervolg staat in de eerste reactie 👇", "Croatian": "Nastavak je u prvom komentaru 👇", "Serbian": "Наставак је у првом коментару 👇", "Georgian": "გაგრძელება პირველ კომენტარშია 👇", "Armenian": "Շարունակությունը առաջին մեկնաբանության մեջ է 👇", "Greek": "Η συνέχεια στο πρώτο σχόλιο 👇", "Lithuanian": "Tęsinys – pirmame komentare 👇", "Latvian": "Turpinājums – pirmajā komentārā 👇", "Estonian": "Järg on esimeses kommentaaris 👇", "Finnish": "Jatko on ensimmäisessä kommentissa 👇", "Swedish": "Fortsättningen finns i första kommentaren 👇", "Danish": "Fortsættelsen er i første kommentar 👇", "Norwegian": "Fortsettelsen er i første kommentar 👇", "Kazakh": "Жалғасы — бірінші пікірде 👇", "Azerbaijani": "Davamı ilk şərhdədir 👇", "Uzbek": "Davomi birinchi izohda 👇", "Hebrew": "ההמשך בתגובה הראשונה 👇", "Arabic": "التكملة في أول تعليق 👇", "Belarusian": "Працяг — у першым каментары 👇"};
let postText = String(a.text || ''); let postCtaReplaced = false;
{ const chunks = postText.split('\\n\\n'); const last = chunks[chunks.length - 1] || '';
  if (chunks.length > 1 && BAIT.test(last)) { chunks[chunks.length - 1] = FALL[lang] || FALL.English; postText = chunks.join('\\n\\n'); postCtaReplaced = true; } }
const cands = [];
try { cands.push(judge($('Discussion AI').first().json, lang, $('Discussion Input').first().json.heart)); } catch (e) {}
let second = false; try { second = $('Discussion AI 2').isExecuted; } catch (e) {}
if (second) { try { cands.push(judge($('Discussion AI 2').first().json, lang, $('Discussion Input').first().json.heart)); } catch (e) {} }
let pick = cands.find(c => c.ok); let status = 'ok';
if (!pick) { pick = cands.slice().reverse().find(c => c.soft); status = 'soft'; }
let block = pick ? pick.text : '';
// Two fixed closing paragraphs: always set by code in the language of the story (never left to the model).
const TAILS = {"Russian": ["Спасибо за поддержку нашей редакции! 👍👍👍", "Продолжение уже ждёт вас здесь 👇👇👇"], "Ukrainian": ["Дякуємо за підтримку нашої редакції! 👍👍👍", "Продовження вже чекає на вас тут 👇👇👇"], "English": ["Thank you for supporting our editorial team! 👍👍👍", "The continuation is already waiting for you here 👇👇👇"], "Polish": ["Dziękujemy za wsparcie naszej redakcji! 👍👍👍", "Ciąg dalszy już czeka na Was tutaj 👇👇👇"], "Spanish": ["¡Gracias por apoyar a nuestra redacción! 👍👍👍", "La continuación ya les espera aquí 👇👇👇"], "Portuguese": ["Obrigado por apoiar a nossa redação! 👍👍👍", "A continuação já está à sua espera aqui 👇👇👇"], "Italian": ["Grazie per il sostegno alla nostra redazione! 👍👍👍", "Il seguito vi aspetta già qui 👇👇👇"], "German": ["Danke für die Unterstützung unserer Redaktion! 👍👍👍", "Die Fortsetzung wartet schon hier auf Sie 👇👇👇"], "French": ["Merci de soutenir notre rédaction ! 👍👍👍", "La suite vous attend déjà ici 👇👇👇"], "Romanian": ["Vă mulțumim pentru sprijinul acordat redacției noastre! 👍👍👍", "Continuarea vă așteaptă deja aici 👇👇👇"], "Turkish": ["Editörlüğümüze verdiğiniz destek için teşekkürler! 👍👍👍", "Devamı sizi burada bekliyor 👇👇👇"], "Czech": ["Děkujeme za podporu naší redakce! 👍👍👍", "Pokračování už na vás čeká zde 👇👇👇"], "Slovak": ["Ďakujeme za podporu našej redakcie! 👍👍👍", "Pokračovanie na vás už čaká tu 👇👇👇"], "Bulgarian": ["Благодарим ви за подкрепата на нашата редакция! 👍👍👍", "Продължението вече ви очаква тук 👇👇👇"], "Hungarian": ["Köszönjük, hogy támogatják szerkesztőségünket! 👍👍👍", "A folytatás már itt várja Önöket 👇👇👇"], "Dutch": ["Bedankt voor jullie steun aan onze redactie! 👍👍👍", "Het vervolg wacht hier al op jullie 👇👇👇"], "Croatian": ["Hvala na podršci našem uredništvu! 👍👍👍", "Nastavak vas već čeka ovdje 👇👇👇"], "Serbian": ["Хвала на подршци нашој редакцији! 👍👍👍", "Наставак вас већ чека овде 👇👇👇"], "Georgian": ["ჩვენი რედაქციის მხარდაჭერისთვის გმადლობთ! 👍👍👍", "გაგრძელება უკვე აქ გელოდებათ 👇👇👇"], "Armenian": ["Շնորհակալություն մեր խմբագրությանն աջակցելու համար։ 👍👍👍", "Շարունակությունն արդեն սպասում է ձեզ այստեղ 👇👇👇"], "Greek": ["Ευχαριστούμε για τη στήριξη στη συντακτική μας ομάδα! 👍👍👍", "Η συνέχεια σας περιμένει ήδη εδώ 👇👇👇"], "Lithuanian": ["Ačiū, kad palaikote mūsų redakciją! 👍👍👍", "Tęsinys jau laukia jūsų čia 👇👇👇"], "Latvian": ["Paldies par atbalstu mūsu redakcijai! 👍👍👍", "Turpinājums jūs jau gaida šeit 👇👇👇"], "Estonian": ["Aitäh, et toetate meie toimetust! 👍👍👍", "Järg ootab teid juba siin 👇👇👇"], "Finnish": ["Kiitos, että tuette toimitustamme! 👍👍👍", "Jatko odottaa teitä jo täällä 👇👇👇"], "Swedish": ["Tack för att ni stöttar vår redaktion! 👍👍👍", "Fortsättningen väntar redan på er här 👇👇👇"], "Danish": ["Tak for jeres støtte til vores redaktion! 👍👍👍", "Fortsættelsen venter allerede på jer her 👇👇👇"], "Norwegian": ["Takk for at dere støtter redaksjonen vår! 👍👍👍", "Fortsettelsen venter allerede på dere her 👇👇👇"], "Kazakh": ["Редакциямызды қолдағаныңыз үшін рахмет! 👍👍👍", "Жалғасы сізді осында күтіп тұр 👇👇👇"], "Azerbaijani": ["Redaksiyamıza dəstəyinizə görə təşəkkür edirik! 👍👍👍", "Davamı artıq burada sizi gözləyir 👇👇👇"], "Uzbek": ["Tahririyatimizni qo‘llab-quvvatlaganingiz uchun rahmat! 👍👍👍", "Davomi sizni shu yerda kutmoqda 👇👇👇"], "Hebrew": ["תודה על התמיכה במערכת שלנו! 👍👍👍", "ההמשך כבר מחכה לכם כאן 👇👇👇"], "Arabic": ["شكرًا لدعمكم لفريق التحرير! 👍👍👍", "التكملة بانتظاركم هنا 👇👇👇"], "Belarusian": ["Дзякуй за падтрымку нашай рэдакцыі! 👍👍👍", "Працяг ужо чакае вас тут 👇👇👇"]};
if (block && TAILS[lang]) {
  const hi = block.indexOf('❤');
  if (hi > 0) { const rest = block.slice(hi); const pi = rest.indexOf('\\n\\n'); const heartPara = (pi > 0 ? rest.slice(0, pi) : rest).trim(); block = block.slice(0, hi) + heartPara + '\\n\\n' + TAILS[lang][0] + '\\n\\n' + TAILS[lang][1]; }
}
if (!pick) status = 'fallback';
const FINAL = {"Russian": "ФИНАЛ", "Ukrainian": "ФІНАЛ", "English": "FINAL", "Spanish": "FINAL", "Portuguese": "FINAL", "Polish": "FINAŁ", "German": "FINALE", "French": "FINALE", "Italian": "FINALE", "Romanian": "FINAL", "Turkish": "FİNAL", "Czech": "FINÁLE", "Bulgarian": "ФИНАЛ", "Georgian": "ფინალი", "Armenian": "ՖԻՆԱԼ", "Hungarian": "FINÁLÉ", "Serbian": "ФИНАЛЕ", "Slovak": "FINÁLE", "Croatian": "FINALE", "Dutch": "FINALE", "Greek": "ΦΙΝΑΛΕ", "Lithuanian": "FINALAS", "Latvian": "FINĀLS", "Estonian": "FINAAL", "Finnish": "FINAALI", "Swedish": "FINAL", "Danish": "FINALE", "Norwegian": "FINALE", "Kazakh": "ФИНАЛ", "Azerbaijani": "FİNAL", "Uzbek": "FINAL", "Hebrew": "הסיום", "Arabic": "الخاتمة", "Belarusian": "ФІНАЛ"};
const p2 = a.part2_label, p3base = a.part3_label;
const p3 = block ? (p3base + ' — ' + (FINAL[lang] || 'FINAL')) : p3base;
const part2Src = String(a.part2 || '').replace(/\\n{2,}/g, '\\n').trim();
const blockBreaks = block ? countBreaks(block) : 0;
const part2Comment = fitBreaks(part2Src, MAX_BREAKS - 6 - blockBreaks);
const commentRaw = p2 + '\\n\\n' + part2Comment + '\\n\\n' + (block ? block + '\\n\\n' : '') + p3;
const protectedLines = [p2, p3].concat(block ? block.split('\\n').map(s => s.trim()).filter(Boolean) : []);
const commentText = countBreaks(commentRaw) <= MAX_BREAKS ? commentRaw : fitBreaks(commentRaw, MAX_BREAKS, protectedLines);
return [{ json: { ...a, text: postText, post_cta_replaced: postCtaReplaced, comment_text: commentText, comment_breaks: countBreaks(commentText), discussion_block: block, discussion_status: status, discussion_attempts: cands.length, discussion_reasons: cands.map(c => c.reasons.join(',')), discussion_tokens: cands.reduce((s, c) => s + c.tokens, 0) }, pairedItem: { item: 0 } }];
"""

def build_nodes(x,y,cred):
    ai_params=lambda src:{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify(%s) }}'%src,'options':{'timeout':120000}}
    return [
     {'name':'Discussion Input','type':'n8n-nodes-base.code','typeVersion':2,'position':[x+260,y],'parameters':{'jsCode':INPUT_JS}},
     {'name':'Discussion AI','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+520,y],'parameters':ai_params('$json.body'),'credentials':{'openAiApi':cred},'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput'},
     {'name':'Discussion Check','type':'n8n-nodes-base.code','typeVersion':2,'position':[x+780,y],'parameters':{'jsCode':CHECK_JS}},
     {'name':'Retry Discussion?','type':'n8n-nodes-base.if','typeVersion':2.2,'position':[x+1040,y],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':'r1','leftValue':'={{ $json.ok }}','rightValue':False,'operator':{'type':'boolean','operation':'false','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}}},
     {'name':'Discussion AI 2','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+1300,y-120],'parameters':ai_params("$('Discussion Input').first().json.body"),'credentials':{'openAiApi':cred},'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput'},
     {'name':'Assemble Outputs2','type':'n8n-nodes-base.code','typeVersion':2,'position':[x+1560,y],'parameters':{'jsCode':MERGE_JS},'onError':'continueErrorOutput'},
    ]
CONN={'Discussion Input':{'main':[[{'node':'Discussion AI','type':'main','index':0}]]},
 'Discussion AI':{'main':[[{'node':'Discussion Check','type':'main','index':0}]]},
 'Discussion Check':{'main':[[{'node':'Retry Discussion?','type':'main','index':0}]]},
 'Retry Discussion?':{'main':[[{'node':'Discussion AI 2','type':'main','index':0}],[{'node':'Assemble Outputs2','type':'main','index':0}]]},
 'Discussion AI 2':{'main':[[{'node':'Assemble Outputs2','type':'main','index':0}]]}}
