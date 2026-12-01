import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
ids=json.load(open('/home/user/ops/lego/std_ids.json'))
def build():
    w=WF('LEGO · orchestrator [std]',timeout=1500)
    w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1c1',
      'parameters':{'httpMethod':'POST','path':'lego-std-orch','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
    w.add(setn('Request',[('type',"={{ String($json.body.type||'').trim() }}",'string'),('row','={{ $json.body.row }}','object')],keep=False))
    w.add(ifn('Request OK?',[cond('={{ $json.type }}','notEmpty'),cond('={{ typeof $json.row }}','equals','object')]))
    w.add(setn('Fail request',[('ok','={{ false }}','boolean'),('error','нужны поля type (имя строки lego_pipelines) и row (строка Baserow)','string')],keep=False))
    w.add(pg('Read lego_pipelines','select name, text_module_wf_id, cta_mode, image_module, image_ratio, format, publish, note from lego_pipelines where name = $1 limit 1','={{ $json.type }}'))
    w.add(ifn('Type found?',[cond('={{ $json.text_module_wf_id }}','notEmpty')]))
    w.add(setn('Fail type',[('ok','={{ false }}','boolean'),('error',"={{ 'тип не найден в lego_pipelines или пуст text_module_wf_id: ' + $('Request').first().json.type }}",'string')],keep=False))
    w.add(setn('Prep',[('cfg','={{ { name:$json.name, text_module_wf_id:$json.text_module_wf_id, cta_mode:$json.cta_mode, image_module:$json.image_module, image_ratio:$json.image_ratio, format:$json.format, publish:$json.publish } }}','object'),
      ('row',"={{ $('Request').first().json.row }}",'object')],keep=False))
    w.add(execwf('TEXT module','={{ $json.cfg.text_module_wf_id }}'))
    w.add(setn('CTA Prep',[('story','={{ $json.story || null }}','object'),
      ('lang',"={{ (r=>{ r=Array.isArray(r)?r[0]:r; return String((r&&typeof r==='object')?r.value:(r||'')).trim() })($('Prep').first().json.row.lang) }}",'string'),
      ('mode',"={{ String($('Prep').first().json.cfg.cta_mode||'').trim().toLowerCase() }}",'string'),
      ('text_ok','={{ $json.ok === true }}','boolean')],keep=False))
    w.add(switch('CTA mode',[('da',[cond('={{ $json.text_ok }}','true',None,'boolean'),cond('={{ $json.mode }}','equals','da')]),
                              ('discussion',[cond('={{ $json.text_ok }}','true',None,'boolean'),cond('={{ $json.mode }}','equals','discussion')])]))
    w.add(execwf('CTA da module',ids['cta.da'])); w.add(execwf('CTA discussion module',ids['cta.discussion']))
    w.add(setn('CTA skip',[('ok','={{ null }}','boolean'),('skipped',"={{ $json.text_ok ? ('cta_mode=' + ($json.mode||'пусто') + ': CTA пропущен') : 'text_failed' }}",'string')],keep=False))
    w.add(setn('Collect',[('cta','={{ $json }}','object'),('text_ok',"={{ $('CTA Prep').first().json.text_ok }}",'boolean')],keep=False))
    w.add(ifn('Text OK?',[cond('={{ $json.text_ok }}','true',None,'boolean')]))
    w.add(setn('IMAGE Prep',[('mode',"={{ ['remake','textimg'].includes(String($('Prep').first().json.cfg.image_module||'').toLowerCase()) ? String($('Prep').first().json.cfg.image_module).toLowerCase() : 'none' }}",'string'),
      ('ratio',"={{ String($('Prep').first().json.cfg.image_ratio||'1:1') }}",'string'),('row','={{ $("Prep").first().json.row }}','object'),
      ('row_id',"={{ 'std_' + ($('Prep').first().json.row.id ?? '') }}",'string'),('prompts_table',"={{ String($('Prep').first().json.row.prompts_table || '') }}",'string'),('quality',"={{ String($('Prep').first().json.row.quality ?? '') }}",'string')],keep=False))
    w.add(execwf('IMAGE module',ids['image']))
    w.add(setn('LAYOUT Prep',[('story',"={{ $('TEXT module').first().json.story }}",'object'),('cta',"={{ $('Collect').first().json.cta }}",'object'),
      ('lang',"={{ $('CTA Prep').first().json.lang }}",'string')],keep=False))
    w.add(execwf('LAYOUT module',ids['layout']))
    w.add(setn('Result',[('type',"={{ $('Prep').first().json.cfg.name }}",'string'),('cfg',"={{ $('Prep').first().json.cfg }}",'object'),
      ('text',"={{ $('TEXT module').first().json }}",'object'),('cta',"={{ $('Collect').first().json.cta }}",'object'),
      ('image',"={{ $('IMAGE module').isExecuted ? $('IMAGE module').first().json : null }}",'object'),
      ('layout',"={{ $('LAYOUT module').isExecuted ? $('LAYOUT module').first().json : null }}",'object'),
      ('story_final',"={{ (t=>{ const c=$('Collect').first().json.cta; if(!t.story) return null; const s={...t.story}; if(c && c.ok===true){ s.cta_part1=c.cta_part1; s.cta_part2=c.cta_part2; if(c.part3_label) s.part3_label=c.part3_label } return s })($('TEXT module').first().json) }}",'object'),
      ('ok',"={{ $('TEXT module').first().json.ok === true && ($('Collect').first().json.cta.ok === true || $('Collect').first().json.cta.ok === null) && ($('LAYOUT module').isExecuted ? $('LAYOUT module').first().json.ok === true : false) && ($('IMAGE module').first().json.ok !== false) }}",'boolean')],keep=False))
    L=w.link
    L('Webhook','Request'); L('Request','Request OK?'); L('Request OK?','Read lego_pipelines',0); L('Request OK?','Fail request',1)
    L('Read lego_pipelines','Type found?'); L('Type found?','Prep',0); L('Type found?','Fail type',1)
    L('Prep','TEXT module'); L('TEXT module','CTA Prep'); L('CTA Prep','CTA mode')
    L('CTA mode','CTA da module',0); L('CTA mode','CTA discussion module',1); L('CTA mode','CTA skip',2)
    for a in ('CTA da module','CTA discussion module','CTA skip'): L(a,'Collect')
    L('Collect','Text OK?'); L('Text OK?','IMAGE Prep',0); L('Text OK?','Result',1)
    L('IMAGE Prep','IMAGE module'); L('IMAGE module','LAYOUT Prep'); L('LAYOUT Prep','LAYOUT module'); L('LAYOUT module','Result')
    w.add(sticky('Sticky','LEGO orchestrator [std] (тест): POST /webhook/lego-std-orch {type,row}. Без Code/HTTP. IMAGE и LAYOUT подключены; PUBLISH — следующий этап.'))
    return w
if __name__=='__main__': print(deploy(build(),key='orchestrator'))
