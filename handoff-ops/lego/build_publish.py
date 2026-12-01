import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
ids=json.load(open('/home/user/ops/lego/std_ids.json'))
BR_CRED={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
def http(name,method,url,body_expr,auth='br',err='continueErrorOutput'):
    p={'method':method,'url':url,'sendBody':True,'specifyBody':'json','jsonBody':body_expr,'options':{'timeout':60000}}
    d={'name':name,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'onError':err,'parameters':p}
    if auth=='br':
        p.update({'authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth'}); d['credentials']=BR_CRED
    else:
        p.update({'sendHeaders':True,'headerParameters':{'parameters':[{'name':'Content-Type','value':'application/json'},{'name':'Authorization','value':"={{ $('In').first().json.site.Token }}"}]}})
    return d
BRURL="=https://kuts.air2.top:8443/api/database/rows/table/{{ $('In').first().json.table_id }}/{{ $('In').first().json.row_id }}/?user_field_names=true"
WPURL="={{ $('In').first().json.site.Name + '/wp-json/wp/v2/posts' }}"
IMG="($('In').first().json.image ? '<img src=\"' + $('In').first().json.image + '\">\\n' : '')"
CAT="($('In').first().json.site.cat_id ? { categories: [Number($('In').first().json.site.cat_id)] } : {})"
def build():
    w=WF('LEGO · publish [std]',1200)
    w.add(trigger())
    w.add(setn('In',[('dry_run','={{ $json.dry_run !== false }}','boolean'),('table_id',"={{ String($json.table_id||'') }}",'string'),('row_id',"={{ String($json.row_id||'') }}",'string'),
      ('site',"={{ $json.site || {} }}",'object'),('image',"={{ String($json.image||'') }}",'string'),('story','={{ $json.story }}','object'),('cta','={{ $json.cta || null }}','object'),
      ('lang',"={{ String($json.lang||'') }}",'string'),('story_json',"={{ $json.story_json ? (typeof $json.story_json === 'string' ? $json.story_json : JSON.stringify($json.story_json)) : JSON.stringify($json.story || {}) }}",'string'),
      ('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(ifn('Input OK?',[cond('={{ typeof $json.story }}','equals','object'),cond('={{ $json.table_id }}','notEmpty'),cond('={{ $json.row_id }}','notEmpty'),
      cond("={{ $json.dry_run || (String($json.site.Name||'') !== '' && String($json.site.Token||'') !== '') }}",'true',None,'boolean')]))
    w.add(setn('Fail input',[('ok','={{ false }}','boolean'),('published','={{ false }}','boolean'),('meta',"={{ { module:'publish', error:'нужны story, table_id, row_id и (не dry_run) site.Name + site.Token' } }}",'object')],keep=False))
    w.add(execwf('LAYOUT A',ids['layout'],err='continueRegularOutput'))
    w.add(setn('Layout A',[('layout','={{ $json }}','object')],keep=False))
    w.add(ifn('Layout OK?',[cond('={{ $json.layout.ok }}','true',None,'boolean')]))
    L="$('Layout A').first().json.layout"
    w.add(setn('Fail layout',[('ok','={{ false }}','boolean'),('published','={{ false }}','boolean'),('meta',"={{ { module:'publish', error:'LAYOUT: ' + String($json.layout?.meta?.error || 'вёрстка не прошла') } }}",'object')],keep=False))
    w.add(setn('Save payload',[('br_save',"={{ { 'fb-text': "+L+".fb_post, 'comment-text': "+L+".comment_text, blog_title: "+L+".blog_title, 'blog-text-p1-3': "+L+".blog_body, 'blog-text-p4': "+L+".blog4_text, story_json: $('In').first().json.story_json, status: 'wpready' } }}",'object')],keep=False))
    w.add(ifn('Dry 1?',[cond("={{ $('In').first().json.dry_run }}",'true',None,'boolean')]))
    w.add(http('BR Save Texts','PATCH',BRURL,"={{ JSON.stringify($('Save payload').first().json.br_save) }}"))
    w.add(setn('Part4 payload',[('wp_body',"={{ Object.assign({ title: "+L+".blog4_title, content: "+IMG+" + "+L+".blog4_text, status: 'publish' }, "+CAT+") }}",'object')],keep=False))
    w.add(ifn('Dry 2?',[cond("={{ $('In').first().json.dry_run }}",'true',None,'boolean')]))
    w.add(http('WP Post Part 4','POST',WPURL,"={{ JSON.stringify($('Part4 payload').first().json.wp_body) }}",auth='wp'))
    w.add(setn('Fake part 4',[('link','https://dry-run.invalid/part-4','string'),('id',"={{ 0 }}",'number'),('content',"={{ { raw: $('Part4 payload').first().json.wp_body.content } }}",'object')],keep=False))
    w.add(setn('Part4 done',[('part4_url','={{ $json.link }}','string'),('part4_id','={{ $json.id }}','number'),('part4_content',"={{ $json.content?.raw || $json.content?.rendered || '' }}",'string')],keep=False))
    w.add(setn('B input',[('story',"={{ $('In').first().json.story }}",'object'),('cta',"={{ $('In').first().json.cta }}",'object'),('lang',"={{ $('In').first().json.lang }}",'string'),('part4_url',"={{ $json.part4_url }}",'string')],keep=False))
    w.add(execwf('LAYOUT B',ids['layout'],err='continueRegularOutput'))
    w.add(setn('Layout B',[('layout_b','={{ $json }}','object')],keep=False))
    w.add(ifn('Page 1-3 ready?',[cond("={{ String($json.layout_b.blog_text||'').trim() }}",'notEmpty'),cond('={{ $json.layout_b.ok }}','true',None,'boolean')]))
    w.add(setn('Page13 payload',[('wp_body',"={{ Object.assign({ title: "+L+".blog_title, content: "+IMG+" + $json.layout_b.blog_text, status: 'publish' }, "+CAT+") }}",'object')],keep=False))
    w.add(ifn('Dry 3?',[cond("={{ $('In').first().json.dry_run }}",'true',None,'boolean')]))
    w.add(http('WP Post Page 1-3','POST',WPURL,"={{ JSON.stringify($('Page13 payload').first().json.wp_body) }}",auth='wp'))
    w.add(setn('Fake page 1-3',[('link','https://dry-run.invalid/page-1-3','string'),('id',"={{ 0 }}",'number')],keep=False))
    w.add(setn('Page13 done',[('part13_url','={{ $json.link }}','string'),('part13_id','={{ $json.id }}','number')],keep=False))
    w.add(setn('C input',[('story',"={{ $('In').first().json.story }}",'object'),('cta',"={{ $('In').first().json.cta }}",'object'),('lang',"={{ $('In').first().json.lang }}",'string'),
      ('part4_url',"={{ $('Part4 done').first().json.part4_url }}",'string'),('part13_url',"={{ $json.part13_url }}",'string')],keep=False))
    w.add(execwf('LAYOUT C',ids['layout'],err='continueRegularOutput'))
    w.add(setn('Layout C',[('backlink_html',"={{ String($json.backlink_html||'') }}",'string')],keep=False))
    w.add(setn('Update payload',[('wp_body',"={{ { content: ($('Part4 done').first().json.part4_content.includes($('Page13 done').first().json.part13_url) ? $('Part4 done').first().json.part4_content : $('Part4 done').first().json.part4_content + '\\n' + $json.backlink_html) } }}",'object')],keep=False))
    w.add(ifn('Dry 4?',[cond("={{ $('In').first().json.dry_run }}",'true',None,'boolean')]))
    w.add(http('WP Update Part 4','POST',"={{ $('In').first().json.site.Name + '/wp-json/wp/v2/posts/' + $('Part4 done').first().json.part4_id }}","={{ JSON.stringify($('Update payload').first().json.wp_body) }}",auth='wp',err='continueRegularOutput'))
    w.add(setn('Done payload',[('br_done',"={{ { status: 'DONE', blog_url: $('Page13 done').first().json.part13_url, 'blog_url-1-3': $('Page13 done').first().json.part13_url, 'blog_url-4': $('Part4 done').first().json.part4_url, 'fb-text': "+L+".fb_post, 'comment-text': "+L+".comment_text + '\\n\\n' + $('Page13 done').first().json.part13_url, 'blog-text-p1-3': $('Layout B').first().json.layout_b.blog_text, 'blog-text-p4': "+L+".blog4_text } }}",'object')],keep=False))
    w.add(ifn('Dry 5?',[cond("={{ $('In').first().json.dry_run }}",'true',None,'boolean')]))
    w.add(http('BR Row DONE','PATCH',BRURL,"={{ JSON.stringify($('Done payload').first().json.br_done) }}"))
    w.add(setn('Result',[('ok','={{ true }}','boolean'),('published',"={{ !$('In').first().json.dry_run }}",'boolean'),('dry_run',"={{ $('In').first().json.dry_run }}",'boolean'),
      ('part4_url',"={{ $('Part4 done').first().json.part4_url }}",'string'),('part13_url',"={{ $('Page13 done').first().json.part13_url }}",'string'),
      ('planned',"={{ { br_save: $('Save payload').first().json.br_save, wp_part4: $('Part4 payload').first().json.wp_body, wp_page13: $('Page13 payload').first().json.wp_body, wp_update4: $('Update payload').first().json.wp_body, br_done: $('Done payload').first().json.br_done } }}",'object'),
      ('meta',"={{ { module:'publish', duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, error:null } }}",'object')],keep=False))
    # ошибки публикации: как Decide Fail Status — до WP дошло? FAILED (дубли), иначе wpready (повтор)
    w.add(setn('Fail publish',[('ok','={{ false }}','boolean'),('published',"={{ $('WP Post Part 4').isExecuted && !!$('WP Post Part 4').first().json.id }}",'boolean'),
      ('fail_status',"={{ ($('WP Post Part 4').isExecuted && !!$('WP Post Part 4').first().json.id) ? 'FAILED' : 'wpready' }}",'string'),
      ('fail_reason',"={{ (($('WP Post Part 4').isExecuted && !!$('WP Post Part 4').first().json.id) ? 'FAILED: ' : 'RETRY: ') + String($json.error?.message || $json.error || $json.layout_b?.meta?.error || 'ошибка публикации').slice(0,180) }}",'string')],keep=False))
    w.add(ifn('Dry fail?',[cond("={{ $('In').first().json.dry_run }}",'true',None,'boolean')]))
    w.add(http('BR Mark Failed','PATCH',BRURL,"={{ JSON.stringify({ error: $json.fail_reason, status: $json.fail_status }) }}",err='continueRegularOutput'))
    w.add(setn('Fail out',[('ok','={{ false }}','boolean'),('published',"={{ $('Fail publish').first().json.published }}",'boolean'),
      ('meta',"={{ { module:'publish', status:$('Fail publish').first().json.fail_status, error:$('Fail publish').first().json.fail_reason } }}",'object')],keep=False))
    k=w.link
    k('Start','In'); k('In','Input OK?'); k('Input OK?','LAYOUT A',0); k('Input OK?','Fail input',1)
    k('LAYOUT A','Layout A'); k('Layout A','Layout OK?'); k('Layout OK?','Save payload',0); k('Layout OK?','Fail layout',1)
    k('Save payload','Dry 1?'); k('Dry 1?','Part4 payload',0); k('Dry 1?','BR Save Texts',1); k('BR Save Texts','Part4 payload',0); k('BR Save Texts','Fail publish',1)
    k('Part4 payload','Dry 2?'); k('Dry 2?','Fake part 4',0); k('Dry 2?','WP Post Part 4',1); k('Fake part 4','Part4 done'); k('WP Post Part 4','Part4 done',0); k('WP Post Part 4','Fail publish',1)
    k('Part4 done','B input'); k('B input','LAYOUT B'); k('LAYOUT B','Layout B'); k('Layout B','Page 1-3 ready?'); k('Page 1-3 ready?','Page13 payload',0); k('Page 1-3 ready?','Fail publish',1)
    k('Page13 payload','Dry 3?'); k('Dry 3?','Fake page 1-3',0); k('Dry 3?','WP Post Page 1-3',1); k('Fake page 1-3','Page13 done'); k('WP Post Page 1-3','Page13 done',0); k('WP Post Page 1-3','Fail publish',1)
    k('Page13 done','C input'); k('C input','LAYOUT C'); k('LAYOUT C','Layout C'); k('Layout C','Update payload'); k('Update payload','Dry 4?'); k('Dry 4?','Done payload',0); k('Dry 4?','WP Update Part 4',1); k('WP Update Part 4','Done payload')
    k('Done payload','Dry 5?'); k('Dry 5?','Result',0); k('Dry 5?','BR Row DONE',1); k('BR Row DONE','Result',0); k('BR Row DONE','Fail publish',1)
    k('Fail publish','Dry fail?'); k('Dry fail?','Fail out',0); k('Dry fail?','BR Mark Failed',1); k('BR Mark Failed','Fail out')
    w.add(sticky('Sticky','LEGO publish [std]. РЕЖИМ ПО УМОЛЧАНИЮ dry_run=true: наружу ничего не пишется (WP/Baserow), только строятся и возвращаются запросы (planned).\nЖивая публикация — только при dry_run:false явно. Вход {story, cta, lang, table_id, row_id, site{Name,Token,cat_id}, image, dry_run}.\nHTTP только для WP (сайт и токен — в данных строки) и Baserow (в n8n есть лишь токен базы; Baserow-нода с имеющейся учёткой — другая рабочая область). Code нет.'))
    return w
if __name__=='__main__': print(deploy(build(),key='publish'))
