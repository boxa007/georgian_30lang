import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
from build_publish import http, BR_CRED
ids=json.load(open('/home/user/ops/lego/std_ids.json'))
ROW="=https://kuts.air2.top:8443/api/database/rows/table/{{ $('In').first().json.table_id }}/{{ $('In').first().json.row_id }}/?user_field_names=true"
def build():
    w=WF('LEGO · worker [std]',1500)
    w.add(trigger())
    w.add(setn('In',[('type',"={{ String($json.type||'') }}",'string'),('table_id',"={{ String($json.tableId||$json.table_id||'') }}",'string'),('row_id',"={{ String($json.row||$json.row_id||'') }}",'string'),
      ('row_data',"={{ (r=>{ r={...(r||{})}; for (const k of Object.keys(r)) { if (Array.isArray(r[k])) r[k] = (r[k][0] && r[k][0].value !== undefined) ? r[k][0].value : '' } if (!r['text-orig'] && r.text_original) r['text-orig']=r.text_original; return r })($json.row_data) }}",'object'),
      ('site',"={{ $json.site || {} }}",'object'),('quality',"={{ String($json.quality||'') }}",'string'),('publish_override',"={{ String($json.publish||'') }}",'string'),
      ('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(pg('Config','select * from lego_pipelines where name = $1 limit 1','={{ $json.type }}'))
    w.add(ifn('Config OK?',[cond('={{ $json.text_module_wf_id }}','notEmpty')]))
    w.add(setn('Fail config',[('ok','={{ false }}','boolean'),('error',"={{ 'тип не найден в lego_pipelines: ' + $('In').first().json.type }}",'string')],keep=False))
    w.add(setn('Job',[('cfg','={{ $json }}','object'),('publish',"={{ ['live','dry'].includes($('In').first().json.publish_override) ? $('In').first().json.publish_override : (String($json.publish||'dry') === 'live' ? 'live' : 'dry') }}",'string'),
      ('prev_status',"={{ String($('In').first().json.row_data.status||'') }}",'string')],keep=False))
    # --- текст (или возврат сохранённого, если строка уже wpready)
    w.add(ifn('Resume story?',[cond("={{ String($('In').first().json.row_data.status||'').toLowerCase() }}",'equals','wpready'),cond("={{ String($('In').first().json.row_data.story_json||'') }}",'notEmpty')]))
    w.add(setn('Restore story',[('ok','={{ true }}','boolean'),('story',"={{ JSON.parse($('In').first().json.row_data.story_json) }}",'object'),('meta',"={{ { module:'restore', source:'story_json' } }}",'object')],keep=False,err='continueErrorOutput'))
    w.add(execwf('TEXT module',"={{ $('Job').first().json.cfg.text_module_wf_id }}"))
    # TEXT получает {row}
    w.add(setn('TEXT input',[('row',"={{ $('In').first().json.row_data }}",'object')],keep=False))
    w.add(ifn('Text OK?',[cond('={{ $json.ok }}','true',None,'boolean')]))
    w.add(setn('Text result',[('story','={{ $json.story }}','object'),('text_meta','={{ $json.meta }}','object'),
      ('lang',"={{ String($('In').first().json.row_data.lang||'') }}",'string')],keep=False))
    # --- CTA
    w.add(setn('CTA Prep',[('story','={{ $json.story }}','object'),('lang',"={{ String($('In').first().json.row_data.lang||'') }}",'string'),
      ('mode',"={{ String($('Job').first().json.cfg.cta_mode||'').toLowerCase() }}",'string')],keep=False))
    w.add(switch('CTA mode',[('da',[cond('={{ $json.mode }}','equals','da')]),('discussion',[cond('={{ $json.mode }}','equals','discussion')])]))
    w.add(execwf('CTA da module',ids['cta.da'])); w.add(execwf('CTA discussion module',ids['cta.discussion']))
    w.add(setn('CTA skip',[('ok','={{ null }}','boolean')],keep=False))
    w.add(setn('Collect',[('cta','={{ $json }}','object')],keep=False))
    w.add(ifn('CTA failed?',[cond('={{ $json.cta.ok }}','false',None,'boolean')]))
    # --- картинка: генерация только в live; в dry берём image_url строки как есть
    w.add(ifn('Generate image?',[cond("={{ $('Job').first().json.publish }}",'equals','live'),cond("={{ ['remake','textimg'].includes(String($('Job').first().json.cfg.image_module||'').toLowerCase()) }}",'true',None,'boolean')]))
    w.add(setn('IMAGE Prep',[('mode',"={{ String($('Job').first().json.cfg.image_module).toLowerCase() }}",'string'),('ratio',"={{ String($('Job').first().json.cfg.image_ratio||'1:1') }}",'string'),
      ('image_url',"={{ String($('In').first().json.row_data.image_url||'') }}",'string'),('text',"={{ String($('In').first().json.row_data['text-orig']||'') }}",'string'),
      ('row_id',"={{ $('In').first().json.table_id + '_' + $('In').first().json.row_id }}",'string'),('quality',"={{ $('In').first().json.quality }}",'string'),
      ('prompts_table',"={{ String($('In').first().json.row_data.prompts_table || '') }}",'string')],keep=False))
    w.add(execwf('IMAGE module',ids['image']))
    w.add(setn('Image result',[('image',"={{ $json.ok === true ? $json.image_url : '' }}",'string'),('image_ok',"={{ $json.ok }}",'boolean')],keep=False))
    w.add(setn('Image keep',[('image',"={{ String($('In').first().json.row_data.image_url||'') }}",'string'),('image_ok',"={{ null }}",'boolean')],keep=False))
    # --- публикация
    w.add(setn('PUBLISH input',[('story',"={{ $('CTA Prep').first().json.story }}",'object'),('cta',"={{ $('Collect').first().json.cta }}",'object'),('lang',"={{ $('CTA Prep').first().json.lang }}",'string'),
      ('table_id',"={{ $('In').first().json.table_id }}",'string'),('row_id',"={{ $('In').first().json.row_id }}",'string'),('site',"={{ $('In').first().json.site }}",'object'),
      ('image','={{ $json.image }}','string'),('dry_run',"={{ $('Job').first().json.publish !== 'live' }}",'boolean'),
      ('story_json',"={{ JSON.stringify($('CTA Prep').first().json.story) }}",'string')],keep=False))
    w.add(execwf('PUBLISH module',ids['publish']))
    w.add(ifn('Publish OK?',[cond('={{ $json.ok }}','true',None,'boolean')]))
    # --- в dry-режиме строку возвращаем в исходный статус (диспетчер её уже захватил)
    w.add(ifn('Dry run?',[cond("={{ $('Job').first().json.publish }}",'equals','dry')]))
    w.add(http('Restore row (dry)','PATCH',ROW,"={{ JSON.stringify({ status: $('Job').first().json.prev_status, error: '' }) }}",err='continueRegularOutput'))
    # --- сбой до WP: как Decide Fail Status — статус пустой, RETRY (строку можно повторить без дублей)
    w.add(setn('Fail msg',[('msg',"={{ String($json.error?.message || $json.error || $json.meta?.error || $json.cta?.meta?.error || $json.text_meta?.error || 'сбой воркера').slice(0,180) }}",'string')]))
    w.add(http('Mark failed','PATCH',ROW,"={{ JSON.stringify($('Job').first().json.publish === 'dry' ? { status: $('Job').first().json.prev_status, error: 'DRY-FAIL: ' + $json.msg } : { status: '', error: 'RETRY: ' + $json.msg }) }}",err='continueRegularOutput'))
    w.add(setn('Result',[('ok',"={{ $('Publish OK?').isExecuted ? $('PUBLISH module').first().json.ok === true : false }}",'boolean'),('type',"={{ $('In').first().json.type }}",'string'),
      ('row',"={{ $('In').first().json.row_id }}",'string'),('publish',"={{ $('Job').first().json.publish }}",'string'),
      ('publish_result',"={{ $('PUBLISH module').isExecuted ? $('PUBLISH module').first().json : null }}",'object'),
      ('meta',"={{ { module:'worker', duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, failed: $('Fail msg').isExecuted ? $('Fail msg').first().json.msg : null } }}",'object')],keep=False))
    k=w.link
    k('Start','In'); k('In','Config'); k('Config','Config OK?'); k('Config OK?','Job',0); k('Config OK?','Fail config',1)
    k('Job','Resume story?'); k('Resume story?','Restore story',0); k('Resume story?','TEXT input',1)
    k('Restore story','CTA Prep',0); k('Restore story','Fail msg',1)
    k('TEXT input','TEXT module'); k('TEXT module','Text OK?'); k('Text OK?','Text result',0); k('Text OK?','Fail msg',1); k('Text result','CTA Prep')
    k('CTA Prep','CTA mode'); k('CTA mode','CTA da module',0); k('CTA mode','CTA discussion module',1); k('CTA mode','CTA skip',2)
    for a in ('CTA da module','CTA discussion module','CTA skip'): k(a,'Collect')
    k('Collect','CTA failed?'); k('CTA failed?','Fail msg',0); k('CTA failed?','Generate image?',1)
    k('Generate image?','IMAGE Prep',0); k('Generate image?','Image keep',1); k('IMAGE Prep','IMAGE module'); k('IMAGE module','Image result'); k('Image result','PUBLISH input'); k('Image keep','PUBLISH input')
    k('PUBLISH input','PUBLISH module'); k('PUBLISH module','Publish OK?'); k('Publish OK?','Dry run?',0); k('Publish OK?','Fail msg',1)
    k('Dry run?','Restore row (dry)',0); k('Dry run?','Result',1); k('Restore row (dry)','Result')
    k('Fail msg','Mark failed'); k('Mark failed','Result')
    w.add(sticky('Sticky','LEGO worker [std]: берёт строку от диспетчера и ведёт по цепочке TEXT → CTA → (IMAGE в live) → PUBLISH. Режим publish из lego_pipelines: dry (по умолчанию, наружу не пишет, строку возвращает в прежний статус) или live.\nЧасть строк-статусов: сбой до WP → status "" + "RETRY: …" (повторить можно без дублей).'))
    return w
if __name__=='__main__': print(deploy(build(),key='worker'))
