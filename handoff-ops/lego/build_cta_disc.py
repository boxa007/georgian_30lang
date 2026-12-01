import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
D=json.load(open('/home/user/ops/lego/disc_consts.json'))
J=lambda x: json.dumps(x,ensure_ascii=False)
CL=lambda f: "String(%s||'').replace(/\\r\\n?/g,'\\n').replace(/[ \\t]+\\n/g,'\\n').replace(/\\n{3,}/g,'\\n\\n').trim()"%f

JUDGE=D['JUDGE_FUNCS']+"""
const lang = $('Prompt').first().json.language;
const heart = $('Prompt').first().json.heart;
const prev = $runIndex > 0 ? ($('Judge').first().json.cands || []) : [];
const cands = prev.concat([judge($input.first().json, lang, heart)]);
return [{ json: { cands, any_ok: cands.some(c => c.ok), attempts: cands.length } }];
"""
FIT="""
const j = $json;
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
const block = j.block, p2 = j.part2_label, p3 = j.p3;
const part2Comment = fitBreaks(j.part2_src, MAX_BREAKS - 6 - j.block_breaks);
const commentRaw = p2 + '\\n\\n' + part2Comment + '\\n\\n' + (block ? block + '\\n\\n' : '') + p3;
const protectedLines = [p2, p3].concat(block ? block.split('\\n').map(s => s.trim()).filter(Boolean) : []);
const commentText = countBreaks(commentRaw) <= MAX_BREAKS ? commentRaw : fitBreaks(commentRaw, MAX_BREAKS, protectedLines);
return [{ json: { ...j, comment_text: commentText } }];
"""

def build():
    w=WF('LEGO · cta.discussion [std]')
    w.add(trigger())
    w.add(setn('In',[('story','={{ $json.story }}','object'),('lang_raw',"={{ String($json.lang||'').trim() }}",'string'),('mode',"={{ String($json.mode||'discussion').trim().toLowerCase() }}",'string'),
      ('headline','={{ '+CL('$json.story?.headline')+' }}','string'),
      ('part1','={{ '+CL('$json.story?.part1')+' }}','string'),('part2','={{ '+CL('$json.story?.part2')+' }}','string'),
      ('part2_label',"={{ "+CL('$json.story?.part2_label')+" || 'PART 2' }}",'string'),('part3_label',"={{ "+CL('$json.story?.part3_label')+" || 'PART 3' }}",'string'),
      ('cta1','={{ '+CL('$json.story?.cta_part1')+".replace(/\\n{2,}/g,'\\n') }}",'string'),
      ('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(ifn('Input OK?',[cond("={{ typeof $json.story }}",'equals','object'),cond('={{ $json.lang_raw }}','notEmpty'),cond('={{ $json.mode }}','equals','discussion'),cond('={{ $json.part1 }}','notEmpty'),cond('={{ $json.part2 }}','notEmpty')]))
    w.add(setn('Msg input',[('fail_msg','нужны story (part1/part2), lang и mode=discussion','string')]))
    w.add(setn('Post text',[('language','={{ ('+J(D['NAMES'])+")[$json.lang_raw.toLowerCase()] || $json.lang_raw || 'the language of the story' }}",'string'),
      ('text',"={{ $json.headline + '\\n\\n' + $json.part1.replace(/\\n{2,}/g,'\\n') + ($json.cta1 ? '\\n\\n' + $json.cta1 : '') }}",'string')]))
    w.add(ifn('Like-bait at end?',[cond("={{ $json.text.split('\\n\\n').length }}",'gt',1,'number'),cond("={{ $json.text.split('\\n\\n').pop() }}",'regex','/'+D['BAIT']+'/i')]))
    w.add(setn('Replace bait',[('text',"={{ $json.text.split('\\n\\n').slice(0,-1).concat(("+J(D['FALL'])+")[$json.language] || "+J(D['FALL']['English'])+").join('\\n\\n') }}",'string'),('post_cta_replaced','={{ true }}','boolean')]))
    w.add(setn('Keep post',[('post_cta_replaced','={{ false }}','boolean')]))
    inv=D['INVITE']; cum=0; expr='(r=>'
    for t,wt in inv[:-1]:
        cum+=wt; expr+='r<%d?%s:'%(cum,J(t))
    expr+=J(inv[-1][0])+')(Math.random()*%d)'%sum(x[1] for x in inv)
    w.add(setn('Seeds',[('invite','={{ '+expr+' }}','string'),('heart','={{ '+J(D['HEART'])+'[Math.floor(Math.random()*%d)] }}'%len(D['HEART']),'string'),
      ('hint','={{ '+J(D['HINTS'])+'[Math.floor(Math.random()*%d)] }}'%len(D['HINTS']),'string')]))
    w.add(setn('Prompt',[('user_prompt',"=Создай дискуссионный блок на основании следующей истории.\n\nЯзык результата: {{ $json.language }}\n\nСид приглашения: {{ $json.invite }}\n\nСид абзаца ❤️: {{ $json.heart }}\nПодсказка по построению абзаца ❤️: {{ $json.hint }}\n\nШАБЛОН АБЗАЦЕВ 2 И 3:\n"+D['TAIL2']+"\n\nЧАСТЬ 1:\n{{ $json.part1 }}\n\nЧАСТЬ 2:\n{{ $json.part2 }}",'string')]))
    w.add(openai('Discussion AI','gpt-5.6-luna',D['SYS'],"={{ $json.user_prompt }}",schema=None,max_tokens=4000,tries=2,timeout=120000))
    w.add(js('Judge',JUDGE,'проверка блока: ~14 критериев (длина, абзацы, вопрос, слово «комментарии» для 33 языков, чужие письменности) и сбор причин — это алгоритм над текстом, а не условия'))
    w.add(ifn('Done?',[cond('={{ $json.any_ok }}','true',None,'boolean'),cond('={{ $json.attempts }}','gte',2,'number')],'or'))
    C="$('Prompt').first().json"
    w.add(setn('Pick',[('pick',"={{ $json.cands.find(c=>c.ok) || [...$json.cands].reverse().find(c=>c.soft) || null }}",'object'),
      ('status',"={{ $json.cands.some(c=>c.ok) ? 'ok' : ($json.cands.some(c=>c.soft) ? 'soft' : 'fallback') }}",'string'),
      ('attempts','={{ $json.attempts }}','number'),
      ('reasons',"={{ $json.cands.map(c=>c.reasons.join(',')) }}",'array'),
      ('tokens',"={{ $json.cands.reduce((s,c)=>s+c.tokens,0) }}",'number')],keep=False))
    # хвосты TAILS по словарю (код, не модель)
    TA=J(D['TAILS'])
    w.add(setn('Tails',[('block',"={{ (($json.pick?.text) || '').replace(/^([\\s\\S]*?)(❤(?:(?!\\n\\n)[\\s\\S])*)[\\s\\S]*$/, (m,a,b)=> ("+TA+")["+C+".language] && a.length>0 ? a + b.trim() + '\\n\\n' + ("+TA+")["+C+".language][0] + '\\n\\n' + ("+TA+")["+C+".language][1] : m) }}",'string'),
      ('tails_set',"={{ !!(($json.pick?.text) && ("+TA+")["+C+".language]) }}",'boolean')]))
    w.add(setn('Compose',[('block_breaks',"={{ ($json.block.match(/\\n/g)||[]).length }}",'number'),
      ('part2_src',"={{ "+C+".part2.replace(/\\n{2,}/g,'\\n').trim() }}",'string'),
      ('part2_label','={{ '+C+'.part2_label }}','string'),
      ('p3',"={{ $json.block ? "+C+".part3_label + ' — ' + (("+J(D['FINAL'])+")["+C+".language] || 'FINAL') : "+C+".part3_label }}",'string')]))
    w.add(setn('Raw comment',[('comment_raw',"={{ $json.part2_label + '\\n\\n' + $json.part2_src + '\\n\\n' + ($json.block ? $json.block + '\\n\\n' : '') + $json.p3 }}",'string')]))
    w.add(ifn('Need fit?',[cond("={{ ($json.part2_src.match(/\\n/g)||[]).length }}",'gt',"={{ 89 - $json.block_breaks }}",'number'),
      cond("={{ ($json.comment_raw.match(/\\n/g)||[]).length }}",'gt',95,'number')],'or'))
    w.add(js('Fit breaks',FIT,'лимит 100 переносов в комментарии FB: итеративное склеивание самых коротких строк (цикл с защитой строк блока) — стандартной ноды нет'))
    w.add(setn('No fit',[('comment_text','={{ $json.comment_raw }}','string')]))
    w.add(setn('Disc Out',[('ok','={{ true }}','boolean'),('mode','discussion','string'),('lang','={{ '+C+'.language }}','string'),
      ('cta_part1',"={{ "+C+".post_cta_replaced ? "+C+".text.split('\\n\\n').pop() : String("+C+".story.cta_part1||'').trim() }}",'string'),
      ('cta_part2','={{ $json.block }}','string'),('comment_tail','={{ $json.block }}','string'),
      ('part3_label',"={{ $json.block ? $json.comment_text.split('\\n').pop().trim() : String("+C+".story.part3_label||'').trim() }}",'string'),
      ('meta',"={{ { module:'cta.discussion', status:$('Pick').first().json.status, degraded:$('Pick').first().json.status==='fallback', attempts:$('Pick').first().json.attempts, reasons:$('Pick').first().json.reasons, tokens:$('Pick').first().json.tokens, tails_set:$('Tails').first().json.tails_set, post_cta_replaced:"+C+".post_cta_replaced, comment_breaks:($json.comment_text.match(/\\n/g)||[]).length, model:'gpt-5.6-luna', duration_s:Math.round(($now.toMillis()-"+C+".t0)/100)/10, warning:($('Pick').first().json.status==='fallback'?'ИИ не дал блок за 2 попытки: комментарий без призыва':($('Pick').first().json.status==='soft'?'блок принят мягко':null)), error:null } }}",'object')],keep=False))
    w.add(setn('CTA Fail',[('ok','={{ false }}','boolean'),('mode','discussion','string'),('cta_part1','','string'),('cta_part2','','string'),('comment_tail','','string'),('part3_label','','string'),
      ('meta',"={{ { module:'cta.discussion', error:String($json.fail_msg || $json.error?.message || $json.error || 'ошибка сборки блока').slice(0,500) } }}",'object')],keep=False))
    L=w.link
    L('Start','In'); L('In','Input OK?'); L('Input OK?','Post text',0); L('Input OK?','Msg input',1); L('Msg input','CTA Fail')
    L('Post text','Like-bait at end?'); L('Like-bait at end?','Replace bait',0); L('Like-bait at end?','Keep post',1)
    L('Replace bait','Seeds'); L('Keep post','Seeds'); L('Seeds','Prompt'); L('Prompt','Discussion AI')
    L('Discussion AI','Judge',0); L('Discussion AI','Judge',0)  # ошибка ИИ тоже идёт в Judge как пустой кандидат
    w.conn['Discussion AI']['main']=[[{'node':'Judge','type':'main','index':0}],[{'node':'Judge','type':'main','index':0}]]
    L('Judge','Done?'); L('Done?','Pick',0); L('Done?','Discussion AI',1)
    L('Pick','Tails'); L('Tails','Compose'); L('Compose','Raw comment'); L('Raw comment','Need fit?')
    L('Need fit?','Fit breaks',0); L('Need fit?','No fit',1); L('Fit breaks','Disc Out'); L('No fit','Disc Out')
    w.add(sticky('Sticky','LEGO cta.discussion [std]. Code только 2: Judge (проверка блока) и Fit breaks (лимит переносов). Остальное — Set/IF/OpenAI.\nВход {story, lang, mode:"discussion"}; выход как у cta.da.'))
    return w
if __name__=='__main__':
    print(deploy(build(),key='cta.discussion'))
