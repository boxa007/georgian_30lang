
/* ==== FB Comment CTA API v2 — shared helpers (same copy in every Code node) ==== */
const q = (s) => (s === null || s === undefined) ? 'NULL' : "'" + String(s).replace(/\u0000/g, '').replace(/'/g, "''") + "'";
const keyOf = (u) => String(u || '').trim().toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '').replace(/[?#].*$/, '').replace(/\/+$/, '');
const LANGS = { ru:'Russian', uk:'Ukrainian', en:'English', de:'German', fr:'French', es:'Spanish', pt:'Portuguese', ro:'Romanian', hu:'Hungarian', cs:'Czech', pl:'Polish', it:'Italian', bg:'Bulgarian', tr:'Turkish', sk:'Slovak', nl:'Dutch',
  ka:'Georgian', et:'Estonian', fi:'Finnish', lv:'Latvian', lt:'Lithuanian', da:'Danish', sv:'Swedish', no:'Norwegian', el:'Greek', hr:'Croatian', sl:'Slovenian' };
/* Baserow «lang» values (incl. misspellings seen in the tables) and common aliases -> ISO 639-1 */
const LNAME = { russian:'ru', ukrainian:'uk', english:'en', germany:'de', german:'de', france:'fr', french:'fr', spanish:'es', portuguese:'pt', romunian:'ro', romanian:'ro', hungerian:'hu', hungarian:'hu',
  czech:'cs', polish:'pl', italian:'it', bulgarian:'bg', turkish:'tr', slovak:'sk', dutch:'nl', georgian:'ka', estonian:'et', finnish:'fi', latvian:'lv', lithuanian:'lt', danish:'da', swedish:'sv',
  norwegian:'no', greek:'el', croatian:'hr', slovenian:'sl', ua:'uk', ge:'ka', geo:'ka', gr:'el', cz:'cs', dk:'da', se:'sv', nb:'no', nn:'no' };
function normLang(x) {
  const s = String(x || '').trim().toLowerCase(); if (!s) return '';
  if (LANGS[s]) return s; if (LNAME[s]) return LNAME[s];
  const m = s.match(/^([a-z]{2})(?:[-_][a-z0-9]+)?$/); if (m) return LANGS[m[1]] ? m[1] : (LNAME[m[1]] || '');
  return '';
}
const CYR = { ru:1, uk:1, bg:1 }, GEO = { ka:1 }, GRK = { el:1 };
/* Mixed-alphabet guard (as in Kuts Lab): text must be in the script of its language, no letters of other scripts. */
function scriptOk(lang, s) {
  const t = String(s || '').replace(/facebook/gi, '');
  const n = (re) => (t.match(re) || []).length;
  const cyr = n(/[Ѐ-ӿ]/g), geo = n(/[Ⴀ-ჿᲐ-Ჿⴀ-⴯]/g), grk = n(/[Ͱ-Ͽ]/g), lat = n(/[A-Za-zÀ-ɏ]/g);
  let main, other;
  if (CYR[lang]) { main = cyr; other = geo + grk + lat; }
  else if (GEO[lang]) { main = geo; other = cyr + grk + lat; }
  else if (GRK[lang]) { main = grk; other = cyr + geo + lat; }
  else { main = lat; other = cyr + geo + grk; }
  if (!main || other > 0) return false;
  if (lang === 'uk' && /[ыэъё]/i.test(t)) return false;
  if (lang === 'ru' && /[іїєґ]/i.test(t)) return false;
  return true;
}
/* Interface labels: English meaning + max length. Generated once per language/mode, stored in cta_ui. */
const UI_KEYS = {
  comments: { from:['A note from the editors',40], q:['Which opinion is closer to yours?',60], hint:['You can copy these options 👇',60], or:['Or write your own opinion on Facebook. We really want to know what you think!',150],
    nocomm:['Go to Facebook, like the post and leave your comment — your opinion really matters to us!',170], disc:['Discussion on Facebook',40], btn:['Share your opinion',34],
    foot:['A few seconds for you, a huge help for us! 💗',100], copied:['Copied! Paste it into a Facebook comment',70], copy:['Copy',20], cmts:['comments',24],
    title:['💗 (generic heading, not about a particular story) Dear readers, we really need your support!',90], body:['(generic, 1-2 sentences) Thank you for reading the story to the end! Please share your opinion in the comments on Facebook — it helps our small editorial team keep publishing free stories.',320] },
  page: { from:['A note from the editors',40], disc:['Our page on Facebook',40], btn:['Open our Facebook page',40], hint:['Press «Like» on the page — it takes just a second',100],
    foot:['A few seconds for you, a huge help for us! 💗',100],
    title:['💗 (generic heading, not about a particular story) Stay with us on Facebook!',90], body:['(generic, 1-2 sentences) Thank you for reading the story to the end! Like our Facebook page so you do not miss new stories — it helps our small editorial team a lot.',320] },
};
const EN_UI = { comments: {}, page: {} }; for (const m of ['comments', 'page']) for (const k in UI_KEYS[m]) EN_UI[m][k] = UI_KEYS[m][k][0].replace(/^💗 \([^)]*\) /, '💗 ').replace(/^\([^)]*\) /, '');
function uiOk(lang, mode, ui) {
  if (!ui || typeof ui !== 'object') return null;
  const out = {};
  for (const k in UI_KEYS[mode]) {
    const v = String(ui[k] || '').replace(/\s+/g, ' ').trim();
    if (!v || v.length > UI_KEYS[mode][k][1] || /https?:|www\.|<|>/i.test(v) || !scriptOk(lang, v)) return null;
    out[k] = v;
  }
  return out;
}
function textsOk(lang, t) {
  if (!t) return null;
  const title = String(t.title || '').replace(/\s+/g, ' ').trim(), body = String(t.body || '').replace(/\s+/g, ' ').trim();
  if (title.length < 8 || title.length > 100 || body.length < 40 || body.length > 420) return null;
  if (/https?:|www\.|#\w|<|>/i.test(title + ' ' + body)) return null;
  if (!scriptOk(lang, title) || !scriptOk(lang, body)) return null;
  return { title: /^💗/.test(title) ? title : '💗 ' + title, body };
}
function cleanSet(lang, s) {
  if (!Array.isArray(s) || s.length < 3) return null;
  const c = s.slice(0, 3).map(x => String(x || '').replace(/^["«»\s]+|["«»\s]+$/g, '').replace(/https?:\/\/\S+/g, '').trim().slice(0, 240));
  if (c.some(x => x.length < 3)) return null;
  if (lang && c.some(x => !scriptOk(lang, x))) return null;
  return c;
}
function parseSets(r, lang) {
  let t = '';
  try { t = (r.output || []).filter(o => o.type === 'message').map(o => (o.content || []).map(c => c.text || '').join('')).join(''); } catch (e) {}
  let j = {}; try { j = JSON.parse(t); } catch (e) { const m = t.match(/\{[\s\S]*\}/); if (m) { try { j = JSON.parse(m[0]); } catch (e2) {} } }
  const seen = new Set(); const out = [];
  for (const s of (j.sets || [])) {
    const c = cleanSet(lang, s); if (!c) continue;
    if (c.some(x => seen.has(x.toLowerCase()))) continue;
    c.forEach(x => seen.add(x.toLowerCase())); out.push(c);
  }
  return out;
}
function parseJson(r) {
  let t = '';
  try { t = (r.output || []).filter(o => o.type === 'message').map(o => (o.content || []).map(c => c.text || '').join('')).join(''); } catch (e) {}
  try { return JSON.parse(t); } catch (e) { const m = t.match(/\{[\s\S]*\}/); if (m) { try { return JSON.parse(m[0]); } catch (e2) {} } }
  return null;
}
const COMMENT_RULES = 'In every set: comment 1 takes one side of the conflict (supports a character), comment 2 is calm and neutral/life-wise, comment 3 takes the opposite side or criticises a character. ' +
  'Each comment 5-20 words, natural spoken language of an ordinary adult reader, first person or addressing the hero by name, different wording and rhythm in every comment; vary openings, length and tone; no two comments alike across all sets. ' +
  'No emojis, no hashtags, no links, no quotes around the text, no mention of the website, editors, likes, subscribing or "comments". Do not invent facts that contradict the story. ';
/* v1 body (comment sets only) — unchanged prompt */
function aiBody(lang, title, story, n) {
  const sys = 'You write short Facebook comments that real readers could leave under a story. Output strictly JSON.';
  const user = 'Story title: ' + (title || '') + '\n\nStory (ending part):\n' + String(story || '').slice(0, 6000) +
    '\n\nWrite ' + n + ' sets of 3 comments in ' + (LANGS[lang] || 'Russian') + '. ' + COMMENT_RULES +
    'Return JSON: {"sets":[["c1","c2","c3"], ...]} with exactly ' + n + ' sets.';
  return { model: 'gpt-6-luna', reasoning: { effort: 'low' }, max_output_tokens: n > 3 ? 9000 : 1500, text: { format: { type: 'json_object' } }, input: [ { role: 'system', content: sys }, { role: 'user', content: user } ] };
}
/* v2 body: per-article title/body (+ first comment set, + interface labels when the language has none yet) in ONE call */
function aiBody2(o) {
  const L = o.lang && LANGS[o.lang] ? LANGS[o.lang] + ' (ISO code "' + o.lang + '")' : null;
  const parts = [];
  parts.push('Language: ' + (L ? L + '. Write everything in this language only; put "' + o.lang + '" into "lang".' : 'the language the story is written in. Put its ISO 639-1 code into "lang" and write everything in that language only.'));
  if (o.need_texts) {
    parts.push(o.mode === 'page'
      ? '"title" and "body": a short personal appeal from the editors shown right after this story. Ask readers to open our Facebook page and press Like (follow) so they do not miss new stories. Do NOT ask to comment. ' +
        '"title": 4-10 words, starts with "💗 ", warm. "body": 1-2 sentences, 18-45 words: thank them for reading to the end, refer to this story in a few words (a character or the dilemma, no spoilers of the ending), then the request to like the page; say it helps our small editorial team keep publishing free stories.'
      : '"title" and "body": a short personal appeal from the editors shown right after this story. Ask readers to write in the comments of our Facebook post whose side they are on in this story. ' +
        '"title": 4-10 words, starts with "💗 ", warm, may hint at the story\'s dilemma. "body": 1-2 sentences, 18-45 words: thank them for reading to the end, name the story\'s central conflict or a character in a few words (no spoilers of the ending), ask for their opinion in the Facebook comments; say it helps our small editorial team keep publishing free stories.');
    parts.push('Title and body must be unique to this story, natural for a native speaker, addressing readers in the polite plural form usual for a magazine editorial note (where the language has one), no links, no hashtags, no quotes around the text.');
  }
  if (o.need_set) parts.push('"sets": exactly 1 set of 3 reader comments: [["c1","c2","c3"]]. ' + COMMENT_RULES);
  if (o.need_ui) {
    const spec = Object.keys(UI_KEYS[o.mode]).map(k => '"' + k + '": "' + UI_KEYS[o.mode][k][0] + '" (max ' + UI_KEYS[o.mode][k][1] + ' chars)').join('; ');
    parts.push('"ui": interface labels of this block, translated naturally (not word for word) into the language, polite form, keep emojis where shown, keep the word Facebook in Latin letters: {' + spec + '}. The ui title/body are generic (not about this story).');
  }
  const keys = ['lang'].concat(o.need_texts ? ['title', 'body'] : [], o.need_set ? ['sets'] : [], o.need_ui ? ['ui'] : []);
  const sys = 'You are the editor of a popular online magazine of life stories. You write natively and naturally in the requested language. Output strictly JSON.';
  const user = 'Story title: ' + (o.title || '') + '\n\nStory (ending part):\n' + String(o.story || '').slice(-5000) + '\n\nTASK\n' + parts.join('\n') + '\nReturn one JSON object with keys: ' + keys.join(', ') + '.';
  return { model: 'gpt-6-luna', reasoning: { effort: 'low' }, max_output_tokens: 3000, text: { format: { type: 'json_object' } }, input: [ { role: 'system', content: sys }, { role: 'user', content: user } ] };
}
/* ==== end shared helpers ==== */
