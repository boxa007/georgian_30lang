# LEGO · cta.fb_exp [std] — блок «Одни скажут / Другие возразят» для конца FB-комментария по ПОЛНОЙ истории (части 1–4).
# Промпт — в таблице Baserow 982 (строка Active, колонка prompt; плейсхолдеры {{LANG}} {{HEADLINE}} {{STORY}}); менеджер правит там.
import sys,json; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
SCHEMA={"type":"object","additionalProperties":False,"required":["block"],"properties":{"block":{"type":"string"}}}
IN=r"""
const j = $input.first().json || {}; const s = j.story || (j.body && j.body.story) || null; const lang = String(j.lang || (j.body && j.body.lang) || '').trim();
const cl = (x) => String(x || '').replace(/\r\n?/g, '\n').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
if (!s || !cl(s.part1) || !cl(s.part2) || !cl(s.part3) || !cl(s.part4) || !lang) return [{ json: { fail: 'fb_exp: нужны story с частями 1–4 и lang', t0: Date.now() } }];
const story = [1, 2, 3, 4].map((n) => '--- ЧАСТЬ ' + n + ' ---\n' + cl(s['part' + n])).join('\n\n');
return [{ json: { story_text: story, headline: cl(s.headline), lang, t0: Date.now() } }];
"""
BUILD=r"""
const inp = $('In').first().json; const res = $input.first().json || {}; const rows = Array.isArray(res.results) ? res.results : [];
const act = rows.filter((r) => r.Active === true || String(r.Active).toLowerCase() === 'true').filter((r) => String(r.prompt || '').trim().length > 200);
const row = act.find((r) => String(r.Name).trim() === 'fb_exp_discussion') || act[0];
if (!row) return [{ json: { fail: 'fb_exp: в таблице 982 нет активной строки с промптом', t0: inp.t0 } }];
const prompt = String(row.prompt).split('{{LANG}}').join(inp.lang).split('{{HEADLINE}}').join(inp.headline).split('{{STORY}}').join(inp.story_text);
return [{ json: { prompt, prompt_name: String(row.Name), t0: inp.t0 } }];
"""
OUT=r"""
const b = $('Build').first().json; const j = $input.first().json || {};
const fail = (m) => [{ json: { ok: false, cta_part1: '', cta_part2: '', meta: { module: 'cta.fb_exp', error: String(m).slice(0, 300) } } }];
if (j.error) return fail('OpenAI: ' + String((j.error && j.error.message) || j.error));
if (j.status && j.status !== 'completed') return fail('ответ OpenAI не завершён: ' + j.status + ' ' + ((j.incomplete_details && j.incomplete_details.reason) || ''));
const mo = (j.output || []).find((x) => x && x.type === 'message'); const mc = mo && (mo.content || []).find((x) => x && x.type === 'output_text');
if (!mc || !mc.text) return fail('пустой ответ модели');
let o; try { o = typeof mc.text === 'string' ? JSON.parse(mc.text) : mc.text; } catch (e) { return fail('не JSON: ' + e.message); }
let t = String(o.block || '').replace(/\r\n?/g, '\n').replace(/\*\*/g, '').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trim();
const ps = t.split(/\n{2,}/).filter((x) => x.trim());
if (ps.length < 3 || t.length < 250 || t.length > 2200) return fail('блок вне нормы: абзацев ' + ps.length + ', знаков ' + t.length);
if (/продолжени|читайте дальше|следующей част|continuation|to be continued/i.test(t)) return fail('в блоке есть «продолжение» — история закончена');
const u = j.usage || {};
return [{ json: { ok: true, cta_part1: '', cta_part2: t, meta: { module: 'cta.fb_exp', model: 'gpt-6-luna', prompt_row: b.prompt_name, duration_s: Math.round((Date.now() - b.t0) / 100) / 10, usage: { in: Number(u.input_tokens || 0), out: Number(u.output_tokens || 0) }, error: null } } }];
"""
def build():
    w=WF('LEGO · cta.fb_exp [std]',timeout=600)
    w.add(trigger())
    w.add(js('In',IN,'сбор полной истории (части 1–4) в один текст для промпта — стандартной нодой не сделать'))
    w.add(ifn('Input OK?',[cond('={{ $json.fail }}','empty')]))
    JS_LOG.append(('Read Prompt (HTTP)','Baserow открывается только токеном базы (REST); стандартная Baserow-нода входит в другую рабочую область'))
    w.add({'name':'Read Prompt','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'retryOnFail':True,'maxTries':3,'waitBetweenTries':3000,'onError':'continueErrorOutput',
      'parameters':{'method':'GET','url':'https://kuts.air2.top:8443/api/database/rows/table/982/?user_field_names=true&size=50','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':30000}},
      'credentials':{'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}})
    w.add(js('Build',BUILD,'подстановка истории и языка в промпт из таблицы 982',err='continueErrorOutput'))
    w.add(ifn('Prompt OK?',[cond('={{ $json.fail }}','empty')]))
    w.add(openai('LLM','gpt-6-luna','Выполни задачу строго по инструкции пользователя. Верни только JSON.','={{ $json.prompt }}',SCHEMA,'fb_exp_block',12000,'medium',err='continueErrorOutput',tries=2,timeout=300000))
    w.add(js('Out',OUT,'проверка блока (абзацы, длина, нет «продолжения») и сборка ответа',err='continueErrorOutput'))
    w.add(setn('Fail',[('ok','={{ false }}','boolean'),('cta_part1','','string'),('cta_part2','','string'),('meta',"={{ { module:'cta.fb_exp', error: String($json.fail || $json.error?.message || $json.error || 'сбой fb_exp').slice(0,300) } }}",'object')],keep=False))
    L=w.link
    L('Start','In'); L('In','Input OK?'); L('Input OK?','Read Prompt',0); L('Input OK?','Fail',1)
    L('Read Prompt','Build',0); L('Read Prompt','Fail',1); L('Build','Prompt OK?',0); L('Build','Fail',1)
    L('Prompt OK?','LLM',0); L('Prompt OK?','Fail',1); L('LLM','Out',0); L('LLM','Fail',1); L('Out','Fail',1)
    return w
if __name__=='__main__':
    w=build(); print('deploy ->',deploy(w,key='cta.fb_exp'))
