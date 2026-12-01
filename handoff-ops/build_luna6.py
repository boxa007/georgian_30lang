# New linkage: copy of b9crSDPva1ILFdk2 with gpt-6-luna writer (plan field) + logic editor; original untouched.
import sys,json,copy,uuid,time,re
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
from n8n import req
import lunax, fable56 as F, round2, luna6_prompts as LP
from disc_nodes import NAMES
SRC='b9crSDPva1ILFdk2'; IDF='/home/user/ops/luna6_id.txt'
ST=('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')
LABEL={k:v for k,v in NAMES.items()}
NATIVE={'Russian':'русский','Georgian':'грузинский (ქართული ენა, Georgian) — только грузинским алфавитом (მხედრული)','Hungarian':'венгерский (magyar nyelv, Hungarian)','Armenian':'армянский (հայերեն, Armenian) — только армянским алфавитом','Greek':'греческий (ελληνικά, Greek) — только греческим алфавитом','Ukrainian':'украинский (українська мова)','Kazakh':'казахский (қазақ тілі)','Belarusian':'белорусский (беларуская мова)','Bulgarian':'болгарский (български език)','Serbian':'сербский (српски језик)'}
LABEL={k:NATIVE.get(v,v) for k,v in LABEL.items()}
SCRIPT_JS=r"""
const CYR_L = ['russian','ru','ukrainian','uk','ua','bulgarian','bg','belarusian','be','by','kazakh','kk','kz','serbian','sr'];
const scriptOf = (raw) => { raw = String(raw||'').toLowerCase(); if (CYR_L.includes(raw)) return 'cyr'; if (['georgian','ka','ge'].includes(raw)) return 'geo'; if (['armenian','hy','am'].includes(raw)) return 'arm'; if (['greek','el','gr'].includes(raw)) return 'grk'; return 'lat'; };
const RX = { cyr: /[Ѐ-ӿ]/g, geo: /[Ⴀ-ჿ]/g, arm: /[԰-֏]/g, grk: /[Ͱ-Ͽ]/g, lat: /[A-Za-zÀ-ɏ]/g };
const mixPct = (raw, t) => { t = String(t||''); const want = scriptOf(raw); let total = 0, good = 0;
  for (const k of Object.keys(RX)) { const n = (t.match(RX[k]) || []).length; total += n; if (k === want) good = n; }
  return total ? 100 * (total - good) / total : 0; };
const PARTS = ['part1','part2','part3','part4'];
const storyText = (d) => ['headline', ...PARTS].map(k => String(d[k] || '')).join(' ');
"""
def plan_split(model):
    return SCRIPT_JS+r"""
// splits the writer's JSON: the hidden plan goes aside, the story JSON goes on unchanged; measures foreign letters
const s = $input.first().json;
const raw = $('Edit Fields4').first().json.lang;
let d; try { d = JSON.parse(s.message.content); } catch (e) { throw new Error('STORY_JSON_PARSE: ' + e.message); }
const plan = String(d.plan || ''); delete d.plan;
return [{ json: { ...s, message: { ...s.message, content: JSON.stringify(d) }, _plan: plan, _mix: Math.round(mixPct(raw, storyText(d)) * 100) / 100, _model: '%s' } }];
""" % model
def logic_input():
    ed=LP.CUT_EDITOR_V15
    return "const PARTS = ['part1','part2','part3','part4'];\nconst EDITOR = "+json.dumps(ed,ensure_ascii=False)+";\nconst LABEL = "+json.dumps(LABEL,ensure_ascii=False)+";\nconst SCHEMA = "+json.dumps(LP.CUT_SCHEMA,ensure_ascii=False)+";\nconst RU_SLOP = new RegExp("+json.dumps(LP.RU_SLOP,ensure_ascii=False)+", 'gi');\nconst FOREIGN = "+json.dumps(LP.FOREIGN_RU,ensure_ascii=False)+";\nconst REPEAT = new RegExp("+json.dumps(LP.REPEAT_MOVES,ensure_ascii=False)+", 'gi');\n"+r"""
// builds the logic-editor request (same model as the writer that produced the draft)
const s = $input.first().json; const rp = $('Render Story Prompt').first().json;
// code flags for the editor: banned phrases anywhere, moral/summary in the last paragraph, too many clock times
const STOP = [/на этот раз/i, /впервые за (много|долгие|все)/i, /впервые (замолчал|не наш[её]л)/i, /прошло несколько (месяцев|недель)/i, /втор(ой|ого) шанс/i, /начн[её]м (всё )?сначала/i, /больше не (буду|стану) спасать/i];
const PSY = /(личн\S* пространств|доверие|понимани|формулировк|проявить|границ\S*|внутри (у меня )?(что-то|всё) сжал|я почувствовал\S*,? как)/gi;
const MORAL = [/я (поняла|понял|понимала|понимал),? что/i, /важнее всего/i, /теперь (я знала|я знал|всё было)/i, /главное[ —,]/i, /свобод[аеуы]|новая жизнь|новой жизни/i];
const flags = [];
const dd = JSON.parse(s.message.content);
for (const p of ['part1','part2','part3','part4']) { const t = String(dd[p] || ''); for (const r of STOP) { const m = t.match(r); if (m) flags.push(p + ': запрещённая фраза «' + m[0] + '» — перепиши место без неё'); }
  if ((t.match(/\b\d{1,2}:\d{2}\b/g) || []).length > 2) flags.push(p + ': слишком много часов и минут — замени на живое время («под утро», «к обеду»)'); }
for (const p of ['part1','part2','part3','part4']) { const m = (String(dd[p] || '').match(PSY) || []); if (m.length > 1) flags.push(p + ': психологический канцелярит (' + [...new Set(m.map(x => x.toLowerCase()))].join(', ') + ') — перепиши через действие'); }
const paras = String(dd.part4 || '').split(/\n+/).filter(x => x.trim()); const last = paras.slice(-2).join(' ');
// water: the same 6-word sequence 3+ times across the story; long chains of «не стал/не стала…»; summary list in the ending
const all = PARTS.map(p => String(dd[p] || '')).join('\n').toLowerCase().replace(/[«»"“”„.,!?;:…—–()-]/g, ' ');
const words = all.split(/\s+/).filter(Boolean); const seen = {}; const rep = new Set();
for (let i = 0; i + 6 <= words.length; i++) { const g = words.slice(i, i + 6).join(' '); seen[g] = (seen[g] || 0) + 1; if (seen[g] === 3) rep.add(g); }
const reps = [...rep].slice(0, 5); if (reps.length) flags.push('повторы по всему тексту (одна мысль/реплика 3+ раза): «' + reps.join('», «') + '» — оставь один раз, остальное удали или замени действием');
for (const p of PARTS) { const n = (String(dd[p] || '').match(/(^|[\s,.])не (стал|стала|стали|просил|просила|пытался|пыталась|двинулся|двинулась|подталкивала|обещал|обещала|бросился|бросилась)(?=[\s,.!?…—]|$)/gi) || []).length;
  if (n > 3) flags.push(p + ': ' + n + ' отрицаний «не стал / не попросил…» — оставь максимум одну цепочку, остальное покажи действием'); }
const tail = paras.slice(-6).join(' ');
if (/не стало счастливым|не превратил|узнала, что|признал свой|теперь (каждый|все)/i.test(tail)) flags.push('part4, финал: пересказ итогов «кто что узнал/потерял» — замени сценой и репликой');
for (const r of MORAL) { const m = last.match(r); if (m) { flags.push('part4, последние абзацы: мораль/подведение итогов («' + m[0] + '») — замени последнюю строку образом или репликой из этой истории'); break; } }
{ const allR = PARTS.map(p => String(dd[p] || '')).join(' '); const m = allR.match(REPEAT) || []; const cnt = {}; for (const x of m) { const k = x.toLowerCase(); cnt[k] = (cnt[k] || 0) + 1; }
  const over = Object.keys(cnt); if (over.length) flags.push('повторяющиеся ходы-штампы: ' + over.map(k => '«' + k + '»×' + cnt[k]).join(', ') + ' — оставь не больше одного раза на историю, остальное замени наблюдением рассказчика из паспорта голоса'); }
for (const p of ['part1','part2','part3']) { const ll = String(dd[p] || '').trim().split(/\n+/).pop() || ''; if (/\?\s*[»"]?\s*$/.test(ll)) flags.push(p + ': часть кончается вопросом («' + ll.slice(-80) + '») — замени последнюю строку новым фактом, находкой или поступком'); }
if (['russian','ru'].includes(String($('Edit Fields4').first().json.lang || '').toLowerCase())) { const allT = PARTS.map(p => String(dd[p] || '')).join(' '); const found = FOREIGN.filter(n => new RegExp('(^|[^А-Яа-яЁё])' + n + '([^А-Яа-яЁё]|$)').test(allT)); if (found.length) flags.push('иностранные имена в русской истории: ' + found.join(', ') + ' — замени во всех местах на русские (одно имя — одна замена, везде одинаково)'); }
for (const p of PARTS) { const t = String(dd[p] || ''); const sl = t.match(RU_SLOP) || []; if (sl.length) flags.push(p + ': штампы ИИ «' + [...new Set(sl)].slice(0, 5).join('», «') + '» — перепиши через конкретное действие/деталь');
  const sim = (t.match(/(^|\s)(словно|как будто|будто бы)(?=\s)/gi) || []).length; if (sim > 2) flags.push(p + ': ' + sim + ' сравнений «словно/как будто» — оставь не больше двух');
  const anti = (t.match(/(^|[\s,.])не (просто |только )?[а-яё]+, а /gi) || []).length; if (anti > 1) flags.push(p + ': ' + anti + ' антитез «не X, а Y» — оставь максимум одну'); }
const raw = String($('Edit Fields4').first().json.lang || ''); const label = LABEL[raw.toLowerCase()] || raw;
const body = { model: 'gpt-6-luna', max_output_tokens: 12000, store: false,  // style/quote editor: stronger model (01.12)
  input: [ { role: 'system', content: EDITOR + '\nЯзык истории: ' + label + '. Все замены — строго на этом языке.' },
           { role: 'user', content: 'ИСХОДНИК:\n' + rp.user_prompt + '\n\nПЛАН:\n' + (s._plan || '') + '\n\nФЛАГИ АВТОПРОВЕРКИ (исправь каждый):\n' + (flags.length ? flags.join('\n') : 'нет') + '\n\nИСТОРИЯ (JSON):\n' + s.message.content } ],
  text: { format: { type: 'json_schema', name: 'story_cuts', strict: true, schema: SCHEMA } } };
return [{ json: { ...s, body, _flags: flags } }];
"""
APPLY=SCRIPT_JS+"const FACT_EDITOR = "+json.dumps(LP.FACT_EDITOR_V13,ensure_ascii=False)+";\nconst CSCH = "+json.dumps(LP.CUT_SCHEMA,ensure_ascii=False)+";\nconst PICK_SYS = "+json.dumps(__import__('pick_judge').PICK_SYS,ensure_ascii=False)+";\nconst PSCH = "+json.dumps(__import__('pick_judge').SCH,ensure_ascii=False)+";\n"+r"""
// adversarial edit: apply quoted cuts/rewrites by code; protected: last line of parts 1-3 and of the story; then ask a judge whether the edit is better
const r = $input.first().json; const li = $('Logic Input').first().json; const raw = $('Edit Fields4').first().json.lang;
const draft = JSON.parse(li.message.content); const ed = JSON.parse(li.message.content); let applied = 0, skipped = 0, cuts = []; const pairs = [];
try { const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); cuts = JSON.parse(part.text).cuts || []; } catch (e) { cuts = []; }
const lastLine = (t) => { const ps = String(t).split(/\n+/).filter(x => x.trim()); return ps.length ? ps[ps.length - 1] : ''; };
const prot = PARTS.map(p => lastLine(draft[p]));
for (const c of cuts) {
  const q = String(c.quote || '').trim(); if (q.length < 15) { skipped++; continue; }
  const rep = c.action === 'CUT' ? '' : String(c.rewrite || '').trim();
  if (c.action === 'REWRITE' && !rep) { skipped++; continue; }
  if (rep && mixPct(raw, rep) > 1) { skipped++; continue; }
  if (prot.some(l => l && l.includes(q))) { skipped++; continue; }
  const p = PARTS.find(k => String(ed[k]).split(q).length === 2); if (!p) { skipped++; continue; }
  ed[p] = String(ed[p]).replace(q, rep).replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n').replace(/\n +/g, '\n'); applied++; pairs.push({ p, q, rep });
}
const MINC = { part1: 2600, part2: 2400, part3: 2600, part4: 3800 };
for (const p of PARTS) if (String(ed[p]).length < Math.min(MINC[p], 0.8 * String(draft[p]).length)) ed[p] = draft[p];
const st = (d) => ['headline', ...PARTS].map(k => '=== ' + k + ' ===\n' + d[k]).join('\n\n');
const changed = applied > 0 && JSON.stringify(ed) !== JSON.stringify(draft);
const rp = $('Render Story Prompt').first().json;
const fbody = { model: 'gpt-6-luna', max_output_tokens: 12000, reasoning: { effort: 'low' }, store: false, input: [ { role: 'system', content: FACT_EDITOR }, { role: 'user', content: 'ИСХОДНИК:\n' + rp.user_prompt + '\n\nПЛАН:\n' + (li._plan || '') + '\n\nИСТОРИЯ (JSON):\n' + JSON.stringify(ed) } ], text: { format: { type: 'json_schema', name: 'story_facts', strict: true, schema: CSCH } } };
return [{ json: { draft, edited: ed, changed, fbody, applied, skipped, pairs, writer_model: li._model, writer_mix: li._mix } }];
"""
def build():
    w=req('GET','/api/v1/workflows/'+SRC)
    json.dump(w,open(f'/home/user/ops/backups/{SRC}_{int(time.time())}_preluna6copy.json','w'),ensure_ascii=False)
    w=copy.deepcopy(w); nd={n['name']:n for n in w['nodes']}; C=w['connections']
    # webhooks: new paths
    for n in w['nodes']:
        if n['type'].endswith('webhook'):
            p=n['parameters']['path']; n['parameters']['path']=p[:-3]+'-luna6-br' if p.endswith('-br') else p+'-luna6'; n['webhookId']=str(uuid.uuid4())
    # prompt: language label + priority rules + plan field + length hint
    rs=nd['Render Story Prompt']['parameters']['assignments']['assignments']
    sp=[a for a in rs if a['name']=='system_prompt'][0]
    LEXPR="{{ ("+json.dumps(LABEL,ensure_ascii=False)+")[String($('Edit Fields4').first().json.lang).toLowerCase()] || $('Edit Fields4').first().json.lang }}"
    assert sp['value'].count("{{ $('Edit Fields4').first().json.lang }}")==2
    sp['value']=sp['value'].replace("{{ $('Edit Fields4').first().json.lang }}",LEXPR)
    add=LP.ADD_V20
    assert '{{' not in add and '}}' not in add
    sp['value']=sp['value']+add
    # writer: 6-luna + plan as first field
    sw=nd['Story Writer 3 Parts2']; jb=sw['parameters']['jsonBody']
    jb2=jb.replace('"max_output_tokens": 16000','"max_output_tokens": 32000').replace('"model": "gpt-5.6-luna"','"model": "gpt-6-luna"').replace('"properties": {"headline"','"properties": {"plan": {"type": "string"}, "headline"').replace('"required": ["headline"','"required": ["plan", "headline"')
    assert '"max_output_tokens": 32000' in jb2 and jb2.count('gpt-6-luna')==1 and '"plan": {"type": "string"}' in jb2 and '"required": ["plan"' in jb2
    if __import__('os').environ.get('WLOW'): jb2=jb2.replace('"max_output_tokens": 32000','"max_output_tokens": 32000, "reasoning": {"effort": "low"}'); assert 'effort' in jb2
    sw['parameters']['jsonBody']=jb2
    x,y=nd['Shape Story Output']['position']
    def code(name,js,dx,dy,err=True):
        n={'id':str(uuid.uuid4()),'name':name,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x+dx,y+dy],'parameters':{'jsCode':js}}
        if err: n['onError']='continueErrorOutput'
        return n
    fb=copy.deepcopy(sw); fb['id']=str(uuid.uuid4()); fb['name']='Story Writer Fallback 5.6'; fb['position']=[x+440,y+260]
    fb['parameters']['jsonBody']=jb.replace('$json.system_prompt',"$('Render Story Prompt').first().json.system_prompt").replace('$json.user_prompt',"$('Render Story Prompt').first().json.user_prompt").replace('"properties": {"headline"','"properties": {"plan": {"type": "string"}, "headline"').replace('"required": ["headline"','"required": ["plan", "headline"')
    assert "$('Render Story Prompt').first().json.system_prompt" in fb['parameters']['jsonBody'] and 'gpt-5.6-luna' in fb['parameters']['jsonBody']
    shfb=copy.deepcopy(nd['Shape Story Output']); shfb['id']=str(uuid.uuid4()); shfb['name']='Shape Fallback'; shfb['position']=[x+660,y+260]
    ps=code('Plan Split',plan_split('gpt-6-luna'),220,0)
    psfb=code('Plan Split Fallback',plan_split('gpt-5.6-luna'),880,260)
    iff={'id':str(uuid.uuid4()),'name':'Language OK?','type':'n8n-nodes-base.if','typeVersion':2,'position':[x+440,y],
         'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':str(uuid.uuid4()),'leftValue':'={{ Number($json._mix) }}','rightValue':1,'operator':{'type':'number','operation':'lte'}}],'combinator':'and'},'options':{}}}
    li=code('Logic Input',logic_input(),1100,0)
    ed={'id':str(uuid.uuid4()),'name':'Logic Editor','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+1320,y],'credentials':sw['credentials'],
        'retryOnFail':True,'maxTries':2,'waitBetweenTries':5000,'onError':'continueRegularOutput',
        'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':600000}}}
    ap=code('Editor Apply',APPLY,1540,0)
    kj={'id':str(uuid.uuid4()),'name':'Keep Judge','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+1760,y-120],'credentials':sw['credentials'],
        'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput',
        'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':300000}}}
    kif={'id':str(uuid.uuid4()),'name':'Edit changed?','type':'n8n-nodes-base.if','typeVersion':2,'position':[x+1650,y],
         'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':str(uuid.uuid4()),'leftValue':'={{ $json.changed }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'options':{}}}
    fe={'id':str(uuid.uuid4()),'name':'Fact Editor','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+1650,y+160],'credentials':sw['credentials'],
        'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput',
        'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.fbody) }}','options':{'timeout':300000}}}
    fa=code('Fact Apply',SCRIPT_JS+"const PICK_SYS = "+json.dumps(__import__('pick_judge').PICK_SYS,ensure_ascii=False)+";\nconst PSCH = "+json.dumps(__import__('pick_judge').SCH,ensure_ascii=False)+";\n"+r"""
// facts-only pass: apply quoted fixes to the edited story, then build the keep-judge request (draft vs edited+facts)
const ea = $('Editor Apply').first().json; const raw = $('Edit Fields4').first().json.lang; const r = $input.first().json;
const draft = ea.draft; const ed = JSON.parse(JSON.stringify(ea.edited)); let fixed = 0, cuts = [];
try { const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); cuts = JSON.parse(part.text).cuts || []; } catch (e) { cuts = []; }
const lastLine = (t) => { const ps = String(t).split(/\n+/).filter(x => x.trim()); return ps.length ? ps[ps.length - 1] : ''; };
const prot = PARTS.map(p => lastLine(ed[p]));
for (const c of cuts) { const q = String(c.quote || '').trim(); if (q.length < 15) continue; if (c.action !== 'REWRITE') continue; const rep = String(c.rewrite || '').trim();
  if (!rep) continue; if (rep && mixPct(raw, rep) > 1) continue; if (prot.some(l => l && l.includes(q))) continue;
  const p = PARTS.find(k => String(ed[k]).split(q).length === 2); if (!p) continue;
  ed[p] = String(ed[p]).replace(q, rep).replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n').replace(/\n +/g, '\n'); fixed++; }
for (const p of PARTS) if (String(ed[p]).length < 0.8 * String(draft[p]).length) ed[p] = draft[p];
const st = (d) => ['headline', ...PARTS].map(k => '=== ' + k + ' ===\n' + d[k]).join('\n\n');
const changed = JSON.stringify(ed) !== JSON.stringify(draft);
const body = changed ? { model: 'gpt-6-luna', max_output_tokens: 4000, store: false, input: [ { role: 'system', content: PICK_SYS }, { role: 'user', content: '=== ЧЕРНОВИК A ===\n' + st(draft) + '\n\n=== ЧЕРНОВИК B ===\n' + st(ed) } ], text: { format: { type: 'json_schema', name: 'pick', strict: true, schema: PSCH } } } : null;
return [{ json: { draft, edited: ed, changed, body, applied: ea.applied, skipped: ea.skipped, fixed, writer_model: ea.writer_model, writer_mix: ea.writer_mix } }];
""",1760,160)
    ka=code('Keep Apply',r"""
// autonovel rule: keep the edit only if the judge says it is better; otherwise the writer's draft
const ea = $('Fact Apply').first().json; let w = 'A', why = '';
if (ea.changed) { try { const r = $input.first().json; const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); const j = JSON.parse(part.text); w = j.winner === 'B' ? 'B' : 'A'; } catch (e) { w = 'A'; why = 'judge failed'; } }
const out = w === 'B' ? ea.edited : ea.draft;
return [{ json: { message: { role: 'assistant', content: JSON.stringify(out) }, finish_reason: 'stop', writer_model: ea.writer_model, writer_mix: ea.writer_mix, editor: (ea.changed ? ('edits ' + ea.applied + '/' + (ea.applied + ea.skipped) + ', facts ' + ea.fixed + ', kept ' + (w === 'B' ? 'edited' : 'draft')) : 'no edits') + (why ? ' ' + why : '') } }];
""",1980,0)
    # shift Validate onward? positions only cosmetic
    import pick_judge as PJ
    wb=copy.deepcopy(sw); wb['id']=str(uuid.uuid4()); wb['name']='Story Writer B'; wb['position']=[x+220,y-260]
    wb.pop('onError',None); wb['onError']='continueRegularOutput'; wb['retryOnFail']=True; wb['maxTries']=2
    wb['parameters']['jsonBody']=jb2.replace('$json.system_prompt',"$('Render Story Prompt').first().json.system_prompt").replace('$json.user_prompt',"$('Render Story Prompt').first().json.user_prompt")
    assert "$('Render Story Prompt').first().json.system_prompt" in wb['parameters']['jsonBody']
    pick_in=code('Pick Input',SCRIPT_JS+"const PICK_SYS = "+json.dumps(PJ.PICK_SYS,ensure_ascii=False)+";\nconst SCH = "+json.dumps(PJ.SCH,ensure_ascii=False)+";\n"+r"""
// second draft B: parse like Shape+Plan Split; if broken -> keep A only, else build the picker request
const A = $('Plan Split').first().json; const r = $input.first().json; const raw = $('Edit Fields4').first().json.lang;
let B = null;
try {
  const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text');
  if (r.status === 'completed' && part) { const d = JSON.parse(part.text); const plan = String(d.plan || ''); delete d.plan;
    const mix = mixPct(raw, storyText(d)); if (mix <= 1 && PARTS.every(p => String(d[p] || '').length > 1200)) B = { ...A, message: { ...A.message, content: JSON.stringify(d) }, _plan: plan, _mix: Math.round(mix * 100) / 100 }; }
} catch (e) { B = null; }
const st = (c) => { const d = JSON.parse(c.message.content); return ['headline', ...PARTS].map(k => '=== ' + k + ' ===\n' + d[k]).join('\n\n'); };
const body = B ? { model: 'gpt-6-luna', max_output_tokens: 4000, store: false, input: [ { role: 'system', content: PICK_SYS }, { role: 'user', content: '=== ЧЕРНОВИК A ===\n' + st(A) + '\n\n=== ЧЕРНОВИК B ===\n' + st(B) } ], text: { format: { type: 'json_schema', name: 'pick', strict: true, schema: SCH } } } : null;
return [{ json: { A, B, body, hasB: !!B } }];
""",440,-260)
    needp={'id':str(uuid.uuid4()),'name':'Two drafts?','type':'n8n-nodes-base.if','typeVersion':2,'position':[x+660,y-260],
         'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':str(uuid.uuid4()),'leftValue':'={{ $json.hasB }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'options':{}}}
    pj={'id':str(uuid.uuid4()),'name':'Pick Judge','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+880,y-360],'credentials':sw['credentials'],
        'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput',
        'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':300000}}}
    pa=code('Pick Apply',r"""
// winner of A/B goes on; no second draft or judge failure -> A
const pi = $('Pick Input').first().json; let w = 'A', why = '';
if (pi.hasB) { try { const r = $input.first().json; const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); const j = JSON.parse(part.text); w = j.winner === 'B' ? 'B' : 'A'; why = String(j['defects_' + (w === 'A' ? 'B' : 'A')] || '').slice(0, 300); } catch (e) { w = 'A'; why = 'judge failed'; } }
const out = w === 'B' ? pi.B : pi.A;
return [{ json: { ...out, _pick: (pi.hasB ? w : 'A-only'), _pick_why: why } }];
""",1100,-260)

    # --- v11: two drafts IN PARALLEL (one HTTP node, 2 items, batch 2) -> facts check on both in parallel -> pick fewer serious errors -> style edit by quotes -> final
    HOOK_SYS="Ты редактор вирусного паблика историй в Facebook. Даны два варианта начала одной истории: заголовок и пост (часть 1). Какой сильнее заставит читателя дочитать пост и открыть продолжение в комментариях? Важнее всего: конкретная шокирующая сцена с первой строки, живой голос, интрига без разгадки, сильный обрыв в конце поста. Логические ошибки начала тоже учитывай. Коротко объясни и выбери."
    dup=code('Two Items',"const j = $input.first().json; return [{ json: j }];",x-220,y-200,err=False)
    sw['onError']='continueRegularOutput'; sw['retryOnFail']=True; sw['maxTries']=2; sw['waitBetweenTries']=5000
    sw['parameters'].setdefault('options',{})['batching']={'batch':{'batchSize':2,'batchInterval':0}}
    td=code('Two Drafts',SCRIPT_JS+"const HOOK_SYS = "+json.dumps(HOOK_SYS,ensure_ascii=False)+";\nconst FACT_EDITOR = "+json.dumps(LP.FACT_EDITOR_V20,ensure_ascii=False)+";\nconst CSCH = "+json.dumps(LP.CUT_SCHEMA,ensure_ascii=False)+";\n"+r"""
// parse both drafts (plan aside), drop broken ones (cut off, short parts, foreign letters); build a facts-check request per draft
const raw = $('Edit Fields4').first().json.lang; const rp = $('Render Story Prompt').first().json; const out = [];
for (const it of $input.all()) { const r = it.json;
  try { const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text');
    if (r.status !== 'completed' || !part) continue; const d = JSON.parse(part.text); const plan = String(d.plan || ''); delete d.plan;
    if (!PARTS.every(p => String(d[p] || '').length > 1200)) continue; const mix = mixPct(raw, storyText(d)); if (mix > 1) continue;
    const fbody = { model: 'gpt-6-luna', max_output_tokens: 12000, reasoning: { effort: 'low' }, store: false, input: [ { role: 'system', content: FACT_EDITOR }, { role: 'user', content: 'ИСХОДНИК:\n' + rp.user_prompt + '\n\nПЛАН:\n' + plan + '\n\nИСТОРИЯ (JSON):\n' + JSON.stringify(d) } ], text: { format: { type: 'json_schema', name: 'story_facts', strict: true, schema: CSCH } } };
    out.push({ json: { valid: true, draft: d, plan, mix: Math.round(mix * 100) / 100, fbody } }); } catch (e) {} }
if (out.length === 2) {
  const hook = (d) => '=== headline ===\n' + d.headline + '\n\n=== part1 ===\n' + d.part1;
  const hbody = { model: 'gpt-6-luna', max_output_tokens: 3000, store: false, input: [ { role: 'system', content: HOOK_SYS }, { role: 'user', content: '=== НАЧАЛО A ===\n' + hook(out[0].json.draft) + '\n\n=== НАЧАЛО B ===\n' + hook(out[1].json.draft) } ], text: { format: { type: 'json_schema', name: 'hook', strict: true, schema: { type: 'object', properties: { why: { type: 'string' }, winner: { type: 'string', enum: ['A', 'B'] } }, required: ['why', 'winner'], additionalProperties: false } } } };
  out.push({ json: { valid: true, kind: 'hook', fbody: hbody } }); }
return out.length ? out : [{ json: { valid: false } }];
""",x+220,y-200,err=False)
    anyd={'id':str(uuid.uuid4()),'name':'Any draft?','type':'n8n-nodes-base.if','typeVersion':2,'position':[x+440,y-200],
         'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':str(uuid.uuid4()),'leftValue':'={{ $json.valid }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'options':{}}}
    fp={'id':str(uuid.uuid4()),'name':'Facts Pre','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+660,y-200],'credentials':sw['credentials'],
        'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput',
        'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.fbody) }}','options':{'timeout':300000,'batching':{'batch':{'batchSize':3,'batchInterval':0}}}}}
    cd=code('Choose Draft',SCRIPT_JS+r"""
// pick the draft with fewer serious factual errors (who-is-where, unpaid hook, wrong speaker weigh more), then apply its fact fixes by quotes
const all = $('Two Drafts').all().map(i => i.json); const resAll = $input.all().map(i => i.json); const raw = $('Edit Fields4').first().json.lang;
const drafts = all.filter(d => d.kind !== 'hook'); const res = resAll.filter((r, i) => all[i] && all[i].kind !== 'hook');
let hookWin = null; const hi = all.findIndex(d => d.kind === 'hook');
if (hi >= 0) { try { const r = resAll[hi]; const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); hookWin = JSON.parse(part.text).winner === 'B' ? 1 : 0; } catch (e) { hookWin = null; } }
const W = { 'ГДЕ': 3, 'КРЮЧОК': 3, 'РЕПЛИКА': 2, 'ЗНАНИЕ': 2, 'ФАКТ': 2, 'ПРЕДМЕТ': 1, 'СУММА': 1, 'ФРАЗА': 1, 'ПОВТОР': 3, 'УШЁЛ': 3, 'КОНЕЦ': 2, 'ВРЕМЯ': 3, 'ИМЯ': 3, 'ТЕЛЕФОН': 3, 'ДЕНЬГИ': 2 };
const GROSS = ['ГДЕ', 'УШЁЛ', 'ПОВТОР', 'ВРЕМЯ', 'ИМЯ', 'ПРЕДМЕТ', 'ЗНАНИЕ'];
const grossN = (cs) => cs.filter(c => GROSS.includes(String(c.type || '').toUpperCase())).length;
let best = null; const scores = [];
drafts.forEach((d, i) => { let cuts = []; try { const r = res[i]; const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); cuts = JSON.parse(part.text).cuts || []; } catch (e) { cuts = []; }
  const sc = cuts.reduce((a, c) => a + (W[String(c.type || '').toUpperCase()] || 1), 0); scores.push(sc); if (!best || sc < best.sc) best = { d, cuts, sc, i }; });
if (drafts.length === 2 && hookWin !== null && Math.abs(scores[0] - scores[1]) <= 1) { const i = hookWin; best = { d: drafts[i], cuts: (() => { try { const r = res[i]; const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); return JSON.parse(part.text).cuts || []; } catch (e) { return []; } })(), sc: scores[i], i, byHook: true }; }
const ed = JSON.parse(JSON.stringify(best.d.draft)); let fixed = 0;
const lastLine = (t) => { const ps = String(t).split(/\n+/).filter(x => x.trim()); return ps.length ? ps[ps.length - 1] : ''; };
const prot = PARTS.map(p => lastLine(ed[p]));
for (const c of best.cuts) { const q = String(c.quote || '').trim(); if (q.length < 15) continue; if (c.action !== 'REWRITE') continue; const rep = String(c.rewrite || '').trim();
  if (!rep) continue; if (rep && mixPct(raw, rep) > 1) continue; if (prot.some(l => l && l.includes(q))) continue;
  const p = PARTS.find(k => String(ed[k]).split(q).length === 2); if (!p) continue;
  ed[p] = String(ed[p]).replace(q, rep).replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n').replace(/\n +/g, '\n'); fixed++; }
for (const p of PARTS) if (String(ed[p]).length < 0.85 * String(best.d.draft[p]).length) ed[p] = best.d.draft[p];
return [{ json: { message: { role: 'assistant', content: JSON.stringify(ed) }, _plan: best.d.plan, _mix: best.d.mix, _model: 'gpt-6-luna', _pick: best.i + (best.byHook ? ' (по началу)' : ''), _hook: hookWin, _fact_scores: scores, _gross: grossN(best.cuts), _facts_fixed: fixed } }];
""",x+880,y-200,err=True)
    ff={'id':str(uuid.uuid4()),'name':'Final Facts','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x+1650,y-120],'credentials':sw['credentials'],
        'retryOnFail':True,'maxTries':2,'waitBetweenTries':3000,'onError':'continueRegularOutput',
        'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.fbody) }}','options':{'timeout':300000}}}
    fin=code('Final Apply',r"""
// style edit result (already guarded for length/alphabet in Editor Apply) goes on
const ea = $('Editor Apply').first().json; const ch = $('Choose Draft').first().json; const raw = $('Edit Fields4').first().json.lang;
// final facts check after style edit: an issue inside an edited spot -> roll that edit back; otherwise apply the quoted fix
let story0 = JSON.parse(JSON.stringify(ea.edited || ea.draft)); let rolled = 0, fixedF = 0, fcuts = [];
try { const r = $input.first().json; const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); fcuts = JSON.parse(part.text).cuts || []; } catch (e) { fcuts = []; }
const CYR = /[А-Яа-яЁё]/; const isRu = ['russian','ru'].includes(String(raw || '').toLowerCase());
for (const c of fcuts) { const q = String(c.quote || '').trim(); if (q.length < 12) continue;
  const pr = (ea.pairs || []).find(x => x.rep && (x.rep.includes(q) || q.includes(x.rep.slice(0, Math.min(40, x.rep.length)))));
  if (pr && String(story0[pr.p]).includes(pr.rep)) { story0[pr.p] = String(story0[pr.p]).replace(pr.rep, pr.q); rolled++; continue; }
  const rep = c.action === 'CUT' ? '' : String(c.rewrite || '').trim(); if (c.action === 'REWRITE' && !rep) continue;
  const p = ['part1','part2','part3','part4'].find(k => String(story0[k]).split(q).length === 2); if (!p) continue;
  const lines = String(story0[p]).split(/\n+/).filter(x => x.trim()); if (lines.length && lines[lines.length - 1].includes(q) && p !== 'part4') continue;
  story0[p] = String(story0[p]).replace(q, rep); fixedF++; }
// seam linter after quote cuts: double dashes, empty replies, empty/1-char paragraphs, dangling punctuation
const story = story0; let seams = 0;
const fix = (t) => { const before = t;
  t = t.replace(/(^|\n)[ \t]*[—–-][ \t]*[—–-][ \t]*/g, '$1— ');
  t = t.split('\n').filter(l => !/^\s*[—–-]?\s*[.,!?…]*\s*$/.test(l) || l.trim() === '').join('\n');
  t = (() => { let u = t.replace(/»»/g, '»').replace(/\.»,/g, '.»'); const o = (u.match(/«/g) || []).length, c = (u.match(/»/g) || []).length; if (c > o) u = u.replace(/([.!?…])»(\s*)$/, '$1$2'); return u; })().replace(/([?!])\.(?!\.)/g, '$1').replace(/[ \t]+([,.!?…])/g, '$1').replace(/([,.!?…])\1{1,}(?!\.)/g, '$1').replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
  if (t !== before) seams++; return t; };
for (const p of ['part1','part2','part3','part4']) story[p] = fix(String(story[p] || ''));
return [{ json: { message: { role: 'assistant', content: JSON.stringify(story) }, seams_fixed: seams, finish_reason: 'stop', writer_model: 'gpt-6-luna', pick: ch._pick, fact_scores: ch._fact_scores, facts_fixed: ch._facts_fixed, editor: 'edits ' + ea.applied + '/' + (ea.applied + ea.skipped) + ', final facts: rolled ' + rolled + ', fixed ' + fixedF } }];
""",1760,0,err=True)
    w['nodes']+= [ps,iff,fb,shfb,psfb,li,ed,ap,wb,pick_in,needp,pj,pa,kj,kif,ka,fe,fa,dup,td,anyd,fp,cd,fin,ff]

    # --- v17: порог по счёту ошибок -> второй черновик только если нужно; без стилистической правки и финальной LLM-проверки
    THRESH=3
    need={'id':str(uuid.uuid4()),'name':'Need 2nd?','type':'n8n-nodes-base.if','typeVersion':2,'position':[x+1100,y-200],
         'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':str(uuid.uuid4()),'leftValue':'={{ Number($json._gross) }}','rightValue':THRESH,'operator':{'type':'number','operation':'gte'}}],'combinator':'and'},'options':{}}}
    wb2=copy.deepcopy(sw); wb2['id']=str(uuid.uuid4()); wb2['name']='Writer B2'; wb2['position']=[x+1320,y-200]
    wb2['parameters']['jsonBody']=jb2.replace('$json.system_prompt',"$('Render Story Prompt').first().json.system_prompt").replace('$json.user_prompt',"$('Render Story Prompt').first().json.user_prompt")
    assert "$('Render Story Prompt')" in wb2['parameters']['jsonBody']
    wb2['parameters'].get('options',{}).pop('batching',None)
    db=copy.deepcopy(td); db['id']=str(uuid.uuid4()); db['name']='Draft B'; db['position']=[x+1540,y-200]
    vb=copy.deepcopy(anyd); vb['id']=str(uuid.uuid4()); vb['name']='Valid B?'; vb['position']=[x+1760,y-200]
    fpb=copy.deepcopy(fp); fpb['id']=str(uuid.uuid4()); fpb['name']='Facts B'; fpb['position']=[x+1980,y-200]
    cf=code('Choose Final',SCRIPT_JS+r"""
const W = { 'ГДЕ': 3, 'КРЮЧОК': 3, 'РЕПЛИКА': 2, 'ЗНАНИЕ': 2, 'ФАКТ': 2, 'ПРЕДМЕТ': 1, 'СУММА': 1, 'ФРАЗА': 1, 'ПОВТОР': 3, 'УШЁЛ': 3, 'КОНЕЦ': 2, 'ВРЕМЯ': 3, 'ИМЯ': 3, 'ТЕЛЕФОН': 3, 'ДЕНЬГИ': 2 };
const GROSS = ['ГДЕ', 'УШЁЛ', 'ПОВТОР', 'ВРЕМЯ', 'ИМЯ', 'ПРЕДМЕТ', 'ЗНАНИЕ'];
const grossN = (cs) => cs.filter(c => GROSS.includes(String(c.type || '').toUpperCase())).length;
const A = $('Choose Draft').first().json; const B = $('Draft B').first().json; const raw = $('Edit Fields4').first().json.lang;
const scoreA = Number(A._gross || 0); let cuts = null;
try { const r = $input.first().json; const msg = (r.output || []).find(o => o && o.type === 'message'); const part = msg && (msg.content || []).find(c => c && c.type === 'output_text'); cuts = JSON.parse(part.text).cuts || []; } catch (e) { cuts = null; }
if (cuts === null) return [{ json: { ...A, _pick: 'A (B без проверки)', _fact_scores: [scoreA, null] } }];
const scoreB = grossN(cuts);
if (!(scoreB <= scoreA - 2)) return [{ json: { ...A, _pick: 'A', _fact_scores: [scoreA, scoreB] } }];
const ed = JSON.parse(JSON.stringify(B.draft)); let fixed = 0;
const lastLine = (t) => { const ps = String(t).split(/\n+/).filter(x => x.trim()); return ps.length ? ps[ps.length - 1] : ''; };
const prot = PARTS.map(p => lastLine(ed[p]));
for (const c of cuts) { const q = String(c.quote || '').trim(); if (q.length < 15 || c.action !== 'REWRITE') continue; const rep = String(c.rewrite || '').trim();
  if (!rep || mixPct(raw, rep) > 1) continue; if (prot.some(l => l && l.includes(q))) continue;
  const p = PARTS.find(k => String(ed[k]).split(q).length === 2); if (!p) continue;
  ed[p] = String(ed[p]).replace(q, rep).replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n').replace(/\n +/g, '\n'); fixed++; }
for (const p of PARTS) if (String(ed[p]).length < 0.85 * String(B.draft[p]).length) ed[p] = B.draft[p];
return [{ json: { message: { role: 'assistant', content: JSON.stringify(ed) }, _plan: B.plan, _mix: B.mix, _model: 'gpt-6-luna', _pick: 'B', _fact_scores: [scoreA, scoreB], _facts_fixed: fixed } }];
""",x+2200,y-200,err=True)
    sl=code('Seam Lint',r"""
let j = $input.first().json; if (!j.message) j = $('Choose Draft').first().json;
let story; try { story = JSON.parse(j.message.content); } catch (e) { return [{ json: j }]; }
let seams = 0;
const fix = (t) => { const before = t;
  t = t.replace(/(^|\n)[ \t]*[—–-][ \t]*[—–-][ \t]*/g, '$1— ');
  t = t.split('\n').filter(l => !/^\s*[—–-]?\s*[.,!?…]*\s*$/.test(l) || l.trim() === '').join('\n');
  t = (() => { let u = t.replace(/»»/g, '»').replace(/\.»,/g, '.»'); const o = (u.match(/«/g) || []).length, c = (u.match(/»/g) || []).length; if (c > o) u = u.replace(/([.!?…])»(\s*)$/, '$1$2'); return u; })().replace(/([?!])\.(?!\.)/g, '$1').replace(/[ \t]+([,.!?…])/g, '$1').replace(/([,.!?…])\1{1,}(?!\.)/g, '$1').replace(/ {2,}/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
  if (t !== before) seams++; return t; };
const clean = (t) => String(t).replace(/(^|[\s«(—-])cta(?=[\s.,:;!?»)—-]|$)/gi, '$1').replace(/—\.(?=\S)/g, '— ').replace(/ {2,}/g, ' ').replace(/ +\n/g, '\n');
for (const p of ['part1','part2','part3','part4']) story[p] = fix(clean(story[p] || ''));
// observe-only flags: phone-talk phrase without any phone/message mention in the same part; illness as secret
const flags = []; for (const p of ['part1','part2','part3','part4']) { const t = String(story[p]); if (/(закончила|закончил|завершила) разговор|положила трубку|повесила трубку|ответ пришёл/i.test(t) && !/звон|телефон|трубк|сообщени|написал|позвони|смс/i.test(t)) flags.push(p + ':разговор без звонка'); if (/онколог|опухол|рак[аеу]? |диагноз/i.test(t)) flags.push(p + ':болезнь'); if (/(\d{3}\s?\d{3}\s?\d{3})|миллион/i.test(t)) flags.push(p + ':крупная сумма'); if (/кольц/i.test(t) && /коробоч/i.test(t) && /(на\s+(его|её|ее)?\s*(руке|пальце))/i.test(t)) flags.push(p + ':кольцо?'); }
return [{ json: { message: { role: 'assistant', content: JSON.stringify(story) }, seams_fixed: seams, finish_reason: 'stop', writer_model: j._model || 'gpt-6-luna', pick: j._pick, fact_scores: j._fact_scores, facts_fixed: j._facts_fixed, lint_flags: flags, editor: 'v20' } }];
""",2420,-100,err=True)
    w['nodes']+=[need,wb2,db,vb,fpb,cf,sl]
    D=lambda n:{'node':n,'type':'main','index':0}
    fail=C['Shape Story Output']['main'][1]
    C['Shape Story Output']={'main':[[D('Plan Split')],[D('Story Writer Fallback 5.6')]]}  # cut-off/empty 6-luna answer -> 5.6
    C['Render Story Prompt']={'main':[[D('Two Items')]]}
    C['Two Items']={'main':[[D('Story Writer 3 Parts2')]]}
    C['Story Writer 3 Parts2']={'main':[[D('Two Drafts')]]}
    C['Two Drafts']={'main':[[D('Any draft?')]]}
    C['Any draft?']={'main':[[D('Facts Pre')],[D('Story Writer Fallback 5.6')]]}
    C['Facts Pre']={'main':[[D('Choose Draft')]]}
    C['Choose Draft']={'main':[[D('Language OK?')],fail]}
    C['Plan Split']={'main':[[D('Language OK?')],fail]}  # (v11: не используется) best-of-2 (Story Writer B → Pick) отключён 01.12: цепочка > 5 мин → 502; узлы оставлены
    C['Story Writer B']={'main':[[D('Pick Input')]]}
    C['Pick Input']={'main':[[D('Two drafts?')],fail]}
    C['Two drafts?']={'main':[[D('Pick Judge')],[D('Pick Apply')]]}
    C['Pick Judge']={'main':[[D('Pick Apply')]]}
    C['Pick Apply']={'main':[[D('Language OK?')],fail]}
    C['Language OK?']={'main':[[D('Need 2nd?')],[D('Story Writer Fallback 5.6')]]}
    C['Need 2nd?']={'main':[[D('Writer B2')],[D('Seam Lint')]]}
    C['Writer B2']={'main':[[D('Draft B')]]}
    C['Draft B']={'main':[[D('Valid B?')]]}
    C['Valid B?']={'main':[[D('Facts B')],[D('Seam Lint')]]}
    C['Facts B']={'main':[[D('Choose Final')]]}
    C['Choose Final']={'main':[[D('Seam Lint')],fail]}
    C['Seam Lint']={'main':[[D('Validate Story2')],fail]}
    C['Story Writer Fallback 5.6']={'main':[[D('Shape Fallback')],fail]}
    C['Shape Fallback']={'main':[[D('Plan Split Fallback')],fail]}
    C['Plan Split Fallback']={'main':[[D('Seam Lint')],fail]}
    C['Logic Input']={'main':[[D('Logic Editor')],fail]}
    C['Logic Editor']={'main':[[D('Editor Apply')]]}
    C['Editor Apply']={'main':[[D('Final Facts')],fail]}
    C['Final Facts']={'main':[[D('Final Apply')]]}
    C['Final Apply']={'main':[[D('Validate Story2')],fail]}
    C['Fact Editor']={'main':[[D('Fact Apply')]]}
    C['Fact Apply']={'main':[[D('Edit changed?')],fail]}
    C['Edit changed?']={'main':[[D('Keep Judge')],[D('Keep Apply')]]}
    C['Keep Judge']={'main':[[D('Keep Apply')]]}
    C['Keep Apply']={'main':[[D('Validate Story2')],fail]}
    for n in w['nodes']:
        if n['type'].endswith('.code') and 'jsCode' in n['parameters']:
            open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
            import subprocess; r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,(n['name'],r.stderr)
    name='ИСТОРИИ 6-luna + план + редактор логики · '+w['name']
    body={'name':name[:128],'nodes':w['nodes'],'connections':C,'settings':{k:v for k,v in w['settings'].items() if k in ST}}
    import os
    if os.path.exists(IDF):
        wid=open(IDF).read().strip(); cur=req('GET','/api/v1/workflows/'+wid)
        json.dump(cur,open(f'/home/user/ops/backups/{wid}_{int(time.time())}_preupdate.json','w'),ensure_ascii=False)
        print('updatedAt before PUT',cur['updatedAt'])
        req('PUT','/api/v1/workflows/'+wid,body)
    else:
        wid=req('POST','/api/v1/workflows',body)['id']; open(IDF,'w').write(wid)
    req('POST',f'/api/v1/workflows/{wid}/activate')
    return wid
if __name__=='__main__':
    wid=build(); w=req('GET','/api/v1/workflows/'+wid)
    print(wid,w['active'],w['name']); print([n['parameters']['path'] for n in w['nodes'] if n['type'].endswith('webhook')])
