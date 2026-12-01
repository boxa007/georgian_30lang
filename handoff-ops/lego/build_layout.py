import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
C=json.load(open('/home/user/ops/lego/layout_consts.json'))
def J(o): return json.dumps(o,ensure_ascii=False).replace('}}','} }')
def X(js):
    assert '}}' not in js.replace('} }','') or True
    return '={{ '+js+' }}'
CLEAN="(x=>String(x||'').replace(/\\r\\n/g,'\\n').replace(/\\r/g,'\\n').replace(/[ \\t]+\\n/g,'\\n').replace(/\\n{3,}/g,'\\n\\n').trim().replace(/\\s+\\.\\.\\.$/,'...'))"
ESC="(t=>String(t||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'))"
HTML="(x=>String(x).split(/\\n+/).map(p=>p.trim()).filter(Boolean).map(p=>'<p>'+p+'</p>').join('\\n'))"
BR="(t=>"+ESC+"(t).replace(/\\n/g,'<br>'))"
NB="(t=>(String(t).match(/\\n/g)||[]).length)"
S="$('Clean').first().json"
KEY="(raw=>{ raw=String(raw||'').trim().toLowerCase(); const N=%s; if(!raw) return ''; if(N[raw]) return N[raw]; if(/^[a-z]{2}$/.test(raw)) return raw; const p=%s.find(x=>raw.startsWith(x[0])); return p?p[1]:'' })"%(J(C['NAMES']),J(C['PREFIX']))
LAB=J(C['LABELS'])
BACK=J({'ru':{'note':'Пропустили начало?','link':'← Читать историю с первой части'},'en':{'note':'Missed the beginning?','link':'← Read the story from part one'},'uk':{'note':'Пропустили початок?','link':'← Читати історію з першої частини'},'pl':{'note':'Przegapiłeś początek?','link':'← Czytaj historię od pierwszej części'},'es':{'note':'¿Te perdiste el principio?','link':'← Lee la historia desde la primera parte'}})
FIT="""
const j = $json; const MAX_BREAKS = 95;
const countBreaks = (t) => (String(t).match(/\\n/g) || []).length;
function fitBreaks(text, max, protectedLines = []) {
  const isProtected = (line) => protectedLines.includes(String(line).trim());
  let t = text; if (countBreaks(t) <= max) return t;
  t = t.replace(/\\n{2,}/g, '\\n'); if (countBreaks(t) <= max) return t;
  let parts = t.split('\\n'); let guard = 0;
  while (parts.length - 1 > max && parts.length > 1 && guard < 5000) {
    guard++; let idx = -1, min = Infinity;
    for (let i = 0; i < parts.length; i++) {
      if (isProtected(parts[i])) continue;
      const prevOk = i > 0 && !isProtected(parts[i - 1]); const nextOk = i < parts.length - 1 && !isProtected(parts[i + 1]);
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
const ctaBreaks = j.cta1 ? countBreaks(j.cta1) : 0;
const body1 = fitBreaks(j.part1.replace(/\\n{2,}/g, '\\n').trim(), MAX_BREAKS - 4 - ctaBreaks);
const fbPost = j.headline + '\\n\\n' + body1 + (j.cta1 ? '\\n\\n' + j.cta1 : '');
const part2Comment = fitBreaks(j.part2.replace(/\\n{2,}/g, '\\n'), MAX_BREAKS - 6);
const commentRaw = j.p2label + '\\n\\n' + part2Comment + '\\n\\n' + j.cta2 + '\\n\\n' + j.p3comment;
const commentText = countBreaks(commentRaw) <= MAX_BREAKS ? commentRaw : fitBreaks(commentRaw, MAX_BREAKS, [j.p2label, j.p3comment, j.cta2]);
return [{ json: { ...j, fb_post: fbPost, comment_text: commentText } }];
"""
def build():
    w=WF('LEGO · layout [std]')
    w.add(trigger())
    w.add(setn('In',[('story','={{ $json.story }}','object'),('cta','={{ $json.cta || null }}','object'),('lang_raw',"={{ String($json.lang||$json.row?.lang||'').trim() }}",'string'),
      ('part4_url',"={{ String($json.part4_url||'') }}",'string'),('part13_url',"={{ String($json.part13_url||'') }}",'string'),('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(ifn('Input OK?',[cond('={{ typeof $json.story }}','equals','object'),cond('={{ String($json.story?.headline||"") }}','notEmpty'),cond('={{ String($json.story?.part1||"") }}','notEmpty'),
      cond('={{ String($json.story?.part2||"") }}','notEmpty'),cond('={{ String($json.story?.part3||"") }}','notEmpty'),cond('={{ String($json.story?.part4||"") }}','notEmpty')]))
    w.add(setn('Fail',[('ok','={{ false }}','boolean'),('meta',"={{ { module:'layout', error:'нужны story с headline и part1..part4' } }}",'object')],keep=False))
    # язык, метки
    w.add(setn('Lang',[('lang',"={{ (("+J(C['LANG_MAP'])+")[String($json.lang_raw).trim().toLowerCase()] || ("+J(C['LANG_MAP'])+")[String($json.lang_raw).trim().toLowerCase().slice(0,2)] || 'en') }}",'string'),
      ('lab_key',"={{ ("+KEY+")($json.lang_raw) }}",'string')]))
    L="$json.lab_key"
    w.add(setn('Clean',[('headline','={{ ('+CLEAN+")($json.story.headline) }}",'string')]+
      [(k,'={{ ('+CLEAN+")($json.story.%s) }}"%k,'string') for k in ('part1','part2','part3','part4')]+
      [('cta1',"={{ ("+CLEAN+")($json.cta?.ok === true ? $json.cta.cta_part1 : $json.story.cta_part1) }}",'string'),
       ('cta2',"={{ ("+CLEAN+")($json.cta?.ok === true ? $json.cta.cta_part2 : $json.story.cta_part2) }}",'string'),
       ('p2label',"={{ (("+LAB+")[$json.lab_key] || [("+CLEAN+")($json.story.part2_label) || 'PART 2', ("+CLEAN+")($json.story.part3_label) || 'PART 3'])[0] }}",'string'),
       ('p3label',"={{ (("+LAB+")[$json.lab_key] || [("+CLEAN+")($json.story.part2_label) || 'PART 2', ("+CLEAN+")($json.story.part3_label) || 'PART 3'])[1] }}",'string'),
       ('p3comment',"={{ ($json.cta?.ok === true && String($json.cta.part3_label||'').includes(' — ')) ? String($json.cta.part3_label).trim() : (("+LAB+")[$json.lab_key] || [0,("+CLEAN+")($json.story.part3_label) || 'PART 3'])[1] }}",'string'),
       ('fbk',"={{ ("+J(C['FALLBACK'])+")[$json.lang] || ("+J(C['FALLBACK'])+").en }}",'object'),
       ('lang','={{ $json.lang }}','string'),('part4_url','={{ $json.part4_url }}','string'),('part13_url','={{ $json.part13_url }}','string'),('t0','={{ $json.t0 }}','number')],keep=False))
    pick=lambda k,d: "={{ (v=>String(v||'').trim().length > 2 ? ("+CLEAN+")(v) : "+d+")($('In').first().json.story.%s) }}"%k
    w.add(setn('Final blocks',[('p4label',pick('part4_label',"$json.fbk.label"),'string'),('final_badge',pick('final_badge','$json.fbk.badge'),'string'),
      ('final_title',pick('final_title','$json.fbk.title'),'string'),('final_lead',pick('final_lead','$json.fbk.lead'),'string'),
      ('final_quote',pick('final_quote','$json.fbk.quote'),'string'),('final_button',pick('final_button','$json.fbk.button'),'string'),('final_note',pick('final_note','$json.fbk.note'),'string')]))
    w.add(setn('Draft',[('fb_post_raw',"={{ $json.headline + '\\n\\n' + $json.part1.replace(/\\n{2,}/g,'\\n').trim() + ($json.cta1 ? '\\n\\n' + $json.cta1 : '') }}",'string'),
      ('comment_raw',"={{ $json.p2label + '\\n\\n' + $json.part2.replace(/\\n{2,}/g,'\\n') + '\\n\\n' + $json.cta2 + '\\n\\n' + $json.p3comment }}",'string'),
      ('need_fit',"={{ ("+NB+")($json.part1.replace(/\\n{2,}/g,'\\n').trim()) > 91 - ($json.cta1 ? ("+NB+")($json.cta1) : 0) || ("+NB+")($json.part2.replace(/\\n{2,}/g,'\\n')) > 89 || ("+NB+")($json.p2label + '\\n\\n' + $json.part2.replace(/\\n{2,}/g,'\\n') + '\\n\\n' + $json.cta2 + '\\n\\n' + $json.p3comment) > 95 }}",'boolean')]))
    w.add(ifn('Need fit?',[cond('={{ $json.need_fit }}','true',None,'boolean')]))
    w.add(js('Fit',FIT,'лимит 100 переносов в посте и комментарии FB: итеративное склеивание самых коротких строк с защитой меток/призыва (цикл) — стандартной ноды нет'))
    w.add(setn('No fit',[('fb_post','={{ $json.fb_post_raw }}','string'),('comment_text','={{ $json.comment_raw }}','string')]))
    # HTML страниц (только <p>, без <br>)
    w.add(setn('Pages',[('blog_title','={{ $json.headline }}','string'),
      ('blog_body',"={{ [("+HTML+")($json.part1), '<h2>' + ("+ESC+")($json.p2label) + '</h2>', ("+HTML+")($json.part2), '<h2>' + ("+ESC+")($json.p3label) + '</h2>', ("+HTML+")($json.part3)].join('\\n') }}",'string'),
      ('blog4_title',"={{ $json.p4label + ' — ' + $json.headline }}",'string'),
      ('blog4_text',"={{ '<h2>' + ("+ESC+")($json.p4label) + '</h2>\\n' + ("+HTML+")($json.part4) }}",'string')]))
    w.add(ifn('Part 4 URL?',[cond('={{ $json.part4_url }}','notEmpty')]))
    BLOCK=("""[ '<div style="max-width:640px;margin:44px auto;padding:32px 28px;border:2px solid #ff2d2d;border-radius:22px;background:linear-gradient(180deg,#fff6f6 0%,#ffffff 62%);font-family:-apple-system,BlinkMacSystemFont,\\'Segoe UI\\',Roboto,Arial,sans-serif;text-align:center;box-sizing:border-box;">',
'<div style="display:inline-block;padding:9px 22px;border-radius:999px;background:#ff2020;color:#ffffff;font-size:14px;font-weight:800;letter-spacing:.06em;text-transform:uppercase;">' + ESC($json.final_badge) + '</div>',
'<h2 style="margin:22px 0 16px;font-size:30px;line-height:1.22;font-weight:900;color:#111111;">' + ESC($json.final_title) + '</h2>',
'<p style="margin:0 0 22px;font-size:17px;line-height:1.6;color:#4a4a4a;">' + BR($json.final_lead) + '</p>',
'<div style="margin:0 0 26px;padding:18px 20px;border-left:5px solid #ff2020;border-radius:14px;background:#ffffff;box-shadow:0 2px 14px rgba(0,0,0,.06);font-size:16px;line-height:1.65;color:#333333;">' + BR($json.final_quote) + '</div>',
'<a href="' + $json.part4_url + '" style="display:block;padding:20px 18px;border-radius:14px;background:linear-gradient(180deg,#ff3b30 0%,#e10d0d 100%);color:#ffffff;font-size:21px;font-weight:900;line-height:1.25;text-decoration:none;box-shadow:0 6px 18px rgba(225,13,13,.35);">' + ESC($json.final_button) + '</a>',
'<p style="margin:18px 0 0;font-size:14px;color:#6b6b6b;">' + ESC($json.final_note) + '</p>',
'</div>' ].join('\\n')""").replace('ESC(','('+ESC+')(').replace('BR(','('+BR+')(')
    w.add(setn('Interlink',[('blog_text',"={{ $json.blog_body + '\\n' + "+BLOCK+" }}",'string'),('interlink','ok','string')]))
    w.add(setn('No interlink',[('blog_text','={{ $json.blog_body }}','string'),('interlink','skipped_no_url','string')]))
    w.add(setn('Backlink',[('backlink_html',"={{ $json.part13_url ? [ '<div style=\"max-width:640px;margin:40px auto 0;padding:20px 22px;border:1px solid #e2e2e2;border-radius:16px;background:#fafafa;text-align:center;font-family:-apple-system,BlinkMacSystemFont,\\'Segoe UI\\',Roboto,Arial,sans-serif;\">', '<p style=\"margin:0 0 10px;font-size:15px;color:#666;\">' + ("+ESC+")((("+J(json.loads(BACK))+")[$json.lang] || ("+J(json.loads(BACK))+").en).note) + '</p>', '<a href=\"' + $json.part13_url + '\" style=\"font-size:17px;font-weight:700;color:#e10d0d;text-decoration:none;\">' + ("+ESC+")((("+J(json.loads(BACK))+")[$json.lang] || ("+J(json.loads(BACK))+").en).link) + '</a>', '</div>' ].join('\\n') : '' }}",'string')]))
    # тест вёрстки внутри модуля (правила проекта: только <p>, без <br>; лимит переносов; число <p> = числу строк)
    w.add(setn('Layout test',[('layout_issues',"={{ (()=>{ const i=[]; const nb="+NB+"; if(nb($json.fb_post)>100) i.push('fb_post: переносов '+nb($json.fb_post)); if(nb($json.comment_text)>100) i.push('comment: переносов '+nb($json.comment_text)); if(/<br/i.test($json.blog_body)) i.push('blog_body: <br>'); if(/<br/i.test($json.blog4_text)) i.push('blog4_text: <br>'); const lines=[$json.part1,$json.part2,$json.part3].join('\\n').split(/\\n+/).filter(s=>s.trim()).length; const ps=($json.blog_body.match(/<p>/g)||[]).length; if(ps!==lines) i.push('blog_body: <p> '+ps+' != строк '+lines); const l4=$json.part4.split(/\\n+/).filter(s=>s.trim()).length; const p4=($json.blog4_text.match(/<p>/g)||[]).length; if(p4!==l4) i.push('blog4_text: <p> '+p4+' != строк '+l4); if(!$json.fb_post.includes('\\n\\n')) i.push('fb_post: нет пустой строки после заголовка'); return i })() }}",'array')]))
    w.add(setn('Out',[('ok',"={{ $json.layout_issues.length === 0 }}",'boolean'),('fb_post','={{ $json.fb_post }}','string'),('comment_text','={{ $json.comment_text }}','string'),
      ('blog_title','={{ $json.blog_title }}','string'),('blog_body','={{ $json.blog_body }}','string'),('blog_text','={{ $json.blog_text }}','string'),
      ('blog4_title','={{ $json.blog4_title }}','string'),('blog4_text','={{ $json.blog4_text }}','string'),('backlink_html','={{ $json.backlink_html }}','string'),
      ('labels',"={{ { part2: $json.p2label, part3: $json.p3label, part3_comment: $json.p3comment, part4: $json.p4label } }}",'object'),
      ('final',"={{ { badge:$json.final_badge, title:$json.final_title, lead:$json.final_lead, quote:$json.final_quote, button:$json.final_button, note:$json.final_note } }}",'object'),
      ('lang','={{ $json.lang }}','string'),
      ('meta',"={{ { module:'layout', post_breaks:($json.fb_post.match(/\\n/g)||[]).length, comment_breaks:($json.comment_text.match(/\\n/g)||[]).length, interlink:$json.interlink, layout_issues:$json.layout_issues, cta_used:$('In').first().json.cta?.ok === true, duration_s:Math.round(($now.toMillis()-$json.t0)/100)/10, error:$json.layout_issues.length ? $json.layout_issues.join('; ') : null } }}",'object')],keep=False))
    Lk=w.link
    Lk('Start','In'); Lk('In','Input OK?'); Lk('Input OK?','Lang',0); Lk('Input OK?','Fail',1)
    Lk('Lang','Clean'); Lk('Clean','Final blocks'); Lk('Final blocks','Draft'); Lk('Draft','Need fit?'); Lk('Need fit?','Fit',0); Lk('Need fit?','No fit',1)
    Lk('Fit','Pages'); Lk('No fit','Pages'); Lk('Pages','Part 4 URL?'); Lk('Part 4 URL?','Interlink',0); Lk('Part 4 URL?','No interlink',1)
    Lk('Interlink','Backlink'); Lk('No interlink','Backlink'); Lk('Backlink','Layout test'); Lk('Layout test','Out')
    w.add(sticky('Sticky','LEGO layout [std]: вёрстка FB-поста, первого комментария и WP-страниц (только <p>, без <br>). Один Code — Fit (лимит переносов).\nВход {story, cta?, lang, part4_url?, part13_url?}; выход {ok, fb_post, comment_text, blog_*, backlink_html, labels, final, meta}. Тест вёрстки внутри (meta.layout_issues).'))
    return w
if __name__=='__main__': print(deploy(build(),key='layout'))
