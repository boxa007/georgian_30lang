# Kuts Lab generator: takes comments queued by «Сгенерировать», writes replies into fbr_replies. Runs every minute and on demand; re-runs itself while the queue is not empty.
from common import *
SYS=open('/home/user/ops/fbr/prompt_v2.txt').read()
BUILD="const SYS = "+json.dumps(SYS,ensure_ascii=False)+";\n"+r"""
const rows = $input.all().map(i => i.json).filter(r => r.comment_id);
if (!rows.length) return [];
// half of the replies end with a question about the story, half are a warm thank-you (shuffled over the whole claim; a single comment gets a coin flip)
const modes = rows.map((_, i) => i % 2 === 0 ? 'question' : 'thanks');
for (let i = modes.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [modes[i], modes[j]] = [modes[j], modes[i]]; }
if (rows.length === 1) modes[0] = Math.random() < 0.5 ? 'question' : 'thanks';
rows.forEach((r, i) => { r.mode = modes[i]; });
const byPost = {}; for (const r of rows) (byPost[r.post_id] = byPost[r.post_id] || []).push(r);
const NOTE = 'Если у комментария есть поле context — это предыдущие сообщения этой ветки по порядку (from="page" — наши ответы от имени страницы). Тогда ответь на последнее сообщение читателя (text) как продолжение диалога, не повторяя уже сказанное.';
const out = [];
for (const post in byPost) {
  const list = byPost[post];
  for (let i = 0; i < list.length; i += 12) {
    const chunk = list.slice(i, i + 12);
    const comments = chunk.map(r => { const c = { id: String(r.comment_id), author: String(r.author || ''), text: String(r.text || ''), mode: r.mode }; if (r.context && r.context.length) c.context = r.context; return c; });
    out.push({ json: { chunk: chunk.map(r => ({ id: r.comment_id, page: r.page_id, post: r.post_id, author: r.author, text: r.text, again: !!r.again })),
      body: { model: 'gpt-5.6-luna', reasoning: { effort: 'low' }, max_output_tokens: 8000, text: { format: { type: 'json_object' } },
        input: [ { role: 'system', content: SYS }, { role: 'user', content: JSON.stringify({ note: NOTE, postText: String(list[0].post_text || '').slice(0, 6000), comments }) } ] } } });
  }
}
return out;
"""
SAVE=Q+r"""
const chunks = $('Build').all().map(i => i.json); const res = $input.all().map(i => i.json);
const vals = [], done = [], failed = [], mix = [];
// a reply that mixes alphabets (e.g. «nuestra редакción», «редакციის») is never saved: first time it goes back to the queue, the second time it is an error
const CYR = ['ru','uk','be','bg','sr','mk','kk','ky','mn','tg'];
const mixed = (t, lang) => /[A-Za-z\u00C0-\u024F\u10A0-\u10FF][А-Яа-яЁё]|[А-Яа-яЁё][A-Za-z\u00C0-\u024F\u10A0-\u10FF]/.test(t)
  || (lang && !CYR.includes(lang.slice(0, 2).toLowerCase()) && /[А-Яа-яЁё]{2,}/.test(t))
  || (lang && CYR.includes(lang.slice(0, 2).toLowerCase()) && /[\u10A0-\u10FF]/.test(t));
res.forEach((r, k) => {
  const ch = chunks[k]; if (!ch) return;
  let replies = null;
  try { const t = (r.output || []).filter(o => o.type === 'message').map(o => (o.content || []).map(c => c.text || '').join('')).join(''); replies = JSON.parse(t).replies; } catch (e) {}
  const by = {}; for (const c of ch.chunk) by[c.id] = c;
  const got = {};
  if (Array.isArray(replies)) for (const x of replies) {
    const c = x && by[x.id]; if (!c || got[x.id] || !(x.reply || x.spam)) continue;
    const noName = String(c.author || '').split(/\s+/).filter(w => w.length > 1).reduce((t, w) => t.split(w).join(' '), String(x.reply || ''));
    if (!x.spam && mixed(noName, String(x.lang || ''))) { mix.push(c); continue; }
    got[x.id] = 1;
    vals.push({ again: !!c.again, s: `(${q(c.id)},${q(c.page)},${q(c.post)},${q(c.author)},${q(c.text)},${q(x.spam ? '' : x.reply)},now(),${q(x.translation_ru || '')},${!!x.spam},${!!x.attention},${q(x.note || '')},${q(x.lang || '')})` });
    done.push(q(c.id));
  }
  const why = r.error ? ('Генератор не ответил: ' + String(r.error.message || r.error).slice(0, 150)) : 'Генератор не вернул ответ на этот комментарий';
  for (const c of ch.chunk) if (!got[c.id]) failed.push(`(${q(c.id)},${q(why)})`);
});
const sql = [];
const up = (again) => `insert into fbr_replies(comment_id,page_id,post_id,author,comment,reply,generated_at,translation,spam,attention,note,lang)
 values ${vals.filter(v => v.again === again).map(v => v.s).join(',')}
 on conflict (comment_id) do update set ${again ? 'reply=excluded.reply, edited=false' : 'reply=case when fbr_replies.edited then fbr_replies.reply else excluded.reply end'},
 translation=excluded.translation, spam=excluded.spam, attention=excluded.attention, note=excluded.note, lang=excluded.lang, generated_at=now(), error=null`;
if (vals.some(v => !v.again)) sql.push(up(false));
if (vals.some(v => v.again)) sql.push(up(true));
if (done.length) sql.push(`update fbr_comments set gen_state='done', gen_error=null, gen_again=false where comment_id in (${done.join(',')})`);
if (failed.length) sql.push(`update fbr_comments c set gen_state='error', gen_error=f.why from (values ${failed.join(',')}) f(id,why) where c.comment_id=f.id`);
const ids = (a) => a.map(c => q(c.id)).join(',');
if (mix.length) {
  sql.push(`update fbr_comments set gen_state='error', gen_error='Ответ смешал языки — сгенерируйте заново' where comment_id in (${ids(mix)}) and gen_error is not distinct from 'MIX1'`);
  sql.push(`update fbr_comments set gen_state='queued', gen_queued_at=now(), gen_error='MIX1' where comment_id in (${ids(mix)}) and gen_error is distinct from 'MIX1' and gen_state<>'error'`);
}
sql.push(`select count(*)::int as left from fbr_comments where gen_state='queued'`);
return [{ json: { sql: sql.join(';\n') } }];
"""
def build():
    me=wid('gen')
    nodes=[cron('Every minute',0,0,1), subtrig('Run now',0,200),
     pgn('Claim',220,100,query="select * from fbr_claim_gen(96)",executeOnce=True),
     code('Build',BUILD,440,100),
     {'name':'AI','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[660,100],'credentials':OAI,'onError':'continueRegularOutput','retryOnFail':True,'maxTries':2,'waitBetweenTries':2000,
      'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}',
                    'options':{'timeout':120000,'batching':{'batch':{'batchSize':8,'batchInterval':100}}}}},
     code('Save prep',SAVE,880,100), pgn('Save',1100,100),
     iff('More queued?',1320,100,'={{ Number($json.left) > 0 }}')]
    conns={'Every minute':{'main':[[C('Claim')]]},'Run now':{'main':[[C('Claim')]]},'Claim':{'main':[[C('Build')]]},'Build':{'main':[[C('AI')]]},'AI':{'main':[[C('Save prep')]]},'Save prep':{'main':[[C('Save')]]},'Save':{'main':[[C('More queued?')]]}}
    if me:
        nodes.append(execwf('Run again',1540,60,me)); conns['More queued?']={'main':[[C('Run again')],[]]}
    st={'executionOrder':'v1','saveDataSuccessExecution':'none','saveDataErrorExecution':'all','saveManualExecutions':False,'executionTimeout':280}
    return deploy('gen','Kuts Lab — генератор ответов (очередь)',nodes,conns,st,activate=('--on' in sys.argv))
if __name__=='__main__':
    print(build()); print(build())
