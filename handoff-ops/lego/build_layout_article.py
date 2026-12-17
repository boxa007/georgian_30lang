# LEGO · layout.article [std] — формат «Статья (Грузия)»: стандартная вёрстка + нарезка страниц на фрагменты ~1000 знаков с плашкой «продолжение» и дословным английским переводом (порт Article Prompt/Pages из v1; модель gpt-6-luna).
import sys,json; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
STD_LAYOUT='29e1QuYMD0YvR5pb'
SYS=r"""Ты переводчик. Готовишь дословный перевод двух страниц истории на английский для сайта.

ОСНОВНОЙ ЯЗЫК: __LANG__

Тебе даны заголовок и две страницы. Каждая страница разбита на пронумерованные абзацы [1], [2], [3]… Оригинал не переписывай и не пересказывай: только переводи.

=== ПЕРЕВОД ===
Для каждой страницы верни paragraphs — список ВСЕХ абзацев страницы по порядку. Для каждого абзаца: n — его номер из оригинала, en — ДОСЛОВНЫЙ перевод этого абзаца на английский.
- Один элемент списка = ровно один абзац оригинала с тем же номером. Номера идут подряд от 1 до последнего, без пропусков и без повторов.
- В en переводи только этот абзац. Не переноси в него текст соседних абзацев.
- Переводи каждое предложение. Ничего не пропускай, не добавляй, не сокращай, не пересказывай и не смягчай.
- Сохраняй имена, числа, детали и реплики. Реплики оформляй по английской типографике, в кавычках.

=== ЗАГОЛОВОК ===
headline_en — дословный перевод заголовка на английский.

=== ПЛАШКА «ПРОДОЛЖЕНИЕ» ===
continue_line1 и continue_line2 — две короткие строки на ОСНОВНОМ ЯЗЫКЕ: первая со смыслом «Продолжение статьи», вторая со смыслом «читайте ниже». По 2–4 слова, без эмодзи, без кавычек, без точки в конце."""
page={"type":"object","additionalProperties":False,"required":["paragraphs"],"properties":{"paragraphs":{"type":"array","items":{"type":"object","additionalProperties":False,"required":["n","en"],"properties":{"n":{"type":"integer"},"en":{"type":"string"}}}}}}
SCHEMA={"type":"object","additionalProperties":False,"required":["headline_en","continue_line1","continue_line2","page_main","page_final"],"properties":{"headline_en":{"type":"string"},"continue_line1":{"type":"string"},"continue_line2":{"type":"string"},"page_main":page,"page_final":page}}
PREP=r"""
const std = $input.first().json || {}; const inp = $('Start').first().json || {}; const s = inp.story || (inp.body && inp.body.story) || {}; const lang = String(inp.lang || (inp.body && inp.body.lang) || '').trim();
if (std.ok !== true) return [{ json: { pass: std, run: '' } }];
const paras = (t) => String(t || '').split(/\n{2,}|\n/).map(x => x.trim()).filter(Boolean);
const pageMain = [].concat(paras(s.part1), paras(s.part2), paras(s.part3)); const pageFinal = paras(s.part4);
if (pageMain.length < 2 || pageFinal.length < 2) return [{ json: { pass: Object.assign({}, std, { ok: false, error: 'ARTICLE_SPLIT: мало абзацев для нарезки: main=' + pageMain.length + ' final=' + pageFinal.length }), run: '' } }];
const numbered = (arr) => arr.map((p, i) => '[' + (i + 1) + '] ' + p).join('\n\n');
const sys = __SYS__.split('__LANG__').join(lang);
const user = 'ЗАГОЛОВОК:\n' + (s.headline || std.headline || '') + '\n\n=== СТРАНИЦА page_main (абзацев: ' + pageMain.length + ') ===\n' + numbered(pageMain) + '\n\n=== СТРАНИЦА page_final (абзацев: ' + pageFinal.length + ') ===\n' + numbered(pageFinal);
return [{ json: { run: 'да', std, sys, user, page_main: pageMain, page_final: pageFinal } }];
"""
PAGES=r"""
const req = $('Prep').first().json; const std = req.std || {};
const fail = (m) => [{ json: Object.assign({}, std, { ok: false, error: 'ARTICLE_SPLIT: ' + m, article_error: m }) }];
try {
const j = $input.first().json || {};
if (j.error) return fail('OpenAI: ' + String((j.error && j.error.message) || j.error).slice(0, 200));
if (j.status && j.status !== 'completed') return fail('ответ не завершён: ' + j.status + ' ' + ((j.incomplete_details && j.incomplete_details.reason) || ''));
const mo = (j.output || []).find(x => x && x.type === 'message'); const mc = mo && (mo.content || []).find(x => x && x.type === 'output_text');
if (!mc || !mc.text) return fail('пустой ответ модели');
const out = typeof mc.text === 'string' ? JSON.parse(mc.text) : mc.text;
const esc = (t) => String(t || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const need = (v, name) => { const s = String(v || '').trim(); if (!s) throw new Error('пустое поле ' + name); return s; };
function cut(paras, page, name) {
  const items = (page && page.paragraphs) || []; if (items.length !== paras.length) throw new Error(name + ': переведено абзацев ' + items.length + ' из ' + paras.length);
  items.forEach((it, i) => { if (Number(it.n) !== i + 1) throw new Error(name + ' абзац №' + it.n + ' на месте №' + (i + 1) + ' — номера идут не подряд'); });
  const en = items.map((it, i) => need(it.en, name + '.n' + (i + 1)));
  paras.forEach((p, i) => { const r = en[i].length / Math.max(1, p.length); if (p.length > 80 && (r < 0.33 || r > 3)) throw new Error(name + '.n' + (i + 1) + ' перевод неполный: ' + en[i].length + ' знаков на ' + p.length); });
  // границы фрагментов: ~1000 знаков (700–1400), по возможности на крючке (вопрос, многоточие, двоеточие, реплика)
  const hook = (t) => /[?…:]$|\.\.\.$|[?!][»"”]?$/.test(String(t).trim());
  const frags = []; let start = 0;
  while (start < paras.length) {
    let len = 0, end = start, best = -1, bestScore = -1e9;
    for (let i = start; i < paras.length; i++) { len += paras[i].length + 1; end = i + 1; const rest = paras.slice(i + 1).join(' ').length;
      if (len >= 700 && len <= 1400 && (rest >= 500 || i === paras.length - 1)) { const sc = -Math.abs(len - 1000) / 10 + (hook(paras[i]) ? 40 : 0); if (sc > bestScore) { bestScore = sc; best = i + 1; } }
      if (len > 1400) break; }
    if (best < 0) best = (len > 1400 || end >= paras.length) ? end : end;
    if (paras.slice(best).join(' ').length > 0 && paras.slice(best).join(' ').length < 500) best = paras.length;
    const src = paras.slice(start, best); const e = en.slice(start, best);
    frags.push({ src, en: e, from: start + 1, to: best, src_len: src.join(' ').length, en_len: e.join(' ').length }); start = best;
  }
  return { frags };
}
const main = cut(req.page_main, out.page_main, 'page_main'); const fin = cut(req.page_final, out.page_final, 'page_final');
const headlineEn = need(out.headline_en, 'headline_en'), line1 = need(out.continue_line1, 'continue_line1'), line2 = need(out.continue_line2, 'continue_line2');
const RED = '#e8141b';
const arc = (side) => { const r = side === 'right'; const edge = r ? 'right' : 'left';
  return '<span aria-hidden="true" style="position:absolute;' + edge + ':2px;top:22px;width:11%;max-width:66px;height:80px;box-sizing:border-box;border-top:9px solid ' + RED + ';border-' + (r ? 'left' : 'right') + ':9px solid ' + RED + ';border-radius:' + (r ? '100% 0 0 0' : '0 100% 0 0') + ';"></span>'
    + '<span aria-hidden="true" style="position:absolute;' + edge + ':calc(2px + min(11%, 66px) - 20px);top:98px;width:0;height:0;border-left:16px solid transparent;border-right:16px solid transparent;border-top:24px solid ' + RED + ';"></span>'; };
const nextBlock = '<div class="nextjs1" style="container-type:inline-size;position:relative;max-width:720px;margin:28px auto 22px;padding:4px 13% 0;min-height:126px;box-sizing:border-box;text-align:center;"><div style="font-size:24px;font-size:clamp(17px,8.6cqw,38px);line-height:1.2;font-weight:800;color:#ff2b2b;">' + '<span style="display:block;">' + esc(line1) + '</span><span style="display:block;">' + esc(line2) + '</span></div>' + arc('left') + arc('right') + '</div>';
const pHtml = (t) => String(t || '').split(/\n+/).map(x => x.trim()).filter(Boolean).map(x => '<p>' + esc(x) + '</p>').join('\n');
const EN_P = 'font-size:12px;line-height:1.6;color:#555555;';
const enHtml = (list) => list.map(s => String(s || '').split(/\n+/).map(x => x.trim()).filter(Boolean).map(x => '<p style="' + EN_P + '">' + esc(x) + '</p>').join('\n')).join('\n');
const build = (c) => c.frags.map((f) => '<div class="imgjs1">\n' + f.src.map(pHtml).join('\n') + '\n</div>\n' + nextBlock + '\n<div class="enjs1">\n' + enHtml(f.en) + '\n</div>').join('\n');
const stat = (c) => c.frags.map(f => f.from + '-' + f.to + ':' + f.src_len + '/' + f.en_len).join(' ') + ' фрагментов=' + c.frags.length;
const res = Object.assign({}, std, { headline_en: headlineEn, blog_title: headlineEn, blog_body: build(main), blog_text: build(main), blog4_title: 'Part 4 — ' + headlineEn, blog4_text: build(fin), split_main: stat(main), split_final: stat(fin), ok: true });
return [{ json: res }];
} catch (e) { return fail(String(e && e.message || e).slice(0, 300)); }
"""
def build():
    w=WF('LEGO · layout.article [std]',timeout=1500)
    w.add(trigger())
    w.add(execwf('Std layout',STD_LAYOUT))
    w.add(js('Prep',PREP.replace('__SYS__',json.dumps(SYS,ensure_ascii=False)),'нумерация абзацев и сбор запроса на нарезку/перевод — стандартной нодой не сделать'))
    w.add(ifn('Run?',[cond('={{ $json.run }}','notEmpty')]))
    w.add(openai('Split','gpt-6-luna','={{ $json.sys }}','={{ $json.user }}',SCHEMA,'article_split',60000,'low',err='continueRegularOutput',tries=2,timeout=900000))
    w.add(js('Pages',PAGES,'проверка нарезки/перевода и сборка HTML фрагментов с плашкой «продолжение» — стандартной нодой не сделать'))
    w.add(js('Pass',"return [{ json: $input.first().json.pass }];",'возврат результата стандартной вёрстки без нарезки'))
    w.link('Start','Std layout'); w.link('Std layout','Prep'); w.link('Prep','Run?')
    w.link('Run?','Split',0); w.link('Run?','Pass',1); w.link('Split','Pages')
    return w
if __name__=='__main__':
    w=build(); print('deploy ->',deploy(w,key='layout.article'))
