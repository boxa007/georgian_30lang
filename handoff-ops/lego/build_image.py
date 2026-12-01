import sys,json; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
# боевые подworkflow картинок (НЕ меняются): Replicate/Bunny там неизбежно HTTP
IMG={'remake|1:1':'bQbyxWxM7H6BSYww','remake|4:5':'JtLfek4mfcg5Mzti','textimg|1:1':'rpZ96MZIhca6Q96a','textimg|4:5':'qfjzVnMLdWchKp2Q'}
def build():
    w=WF('LEGO · image [std]',900)
    w.add(trigger())
    w.add(setn('In',[('mode',"={{ String($json.mode||'none').trim().toLowerCase() }}",'string'),('ratio',"={{ String($json.ratio||'1:1').trim() }}",'string'),
      ('key',"={{ String($json.mode||'none').trim().toLowerCase() + '|' + String($json.ratio||'1:1').trim() }}",'string'),
      ('image_url',"={{ String($json.image_url || $json.row?.image_url || '').trim() }}",'string'),
      ('text',"={{ String($json.text || $json.row?.['text-orig'] || $json.row?.text_original || '').trim() }}",'string'),
      ('row_id',"={{ String($json.row_id || ($json.row?.id !== undefined ? 'row_' + $json.row.id : '')) }}",'string'),
      ('quality',"={{ String($json.quality ?? '') }}",'string'),('prompts_table',"={{ String($json.prompts_table || '') }}",'string'),('t0','={{ $now.toMillis() }}','number')],keep=False))
    w.add(switch('Route',[('remake 1:1',[cond('={{ $json.key }}','equals','remake|1:1')]),('remake 4:5',[cond('={{ $json.key }}','equals','remake|4:5')]),
      ('textimg 1:1',[cond('={{ $json.key }}','equals','textimg|1:1')]),('textimg 4:5',[cond('={{ $json.key }}','equals','textimg|4:5')]),
      ('none',[cond('={{ $json.mode }}','equals','none')])],fallback=True))
    w.add(setn('Bad mode',[('ok','={{ false }}','boolean'),('image_url','','string'),('meta',"={{ { module:'image', error:'неизвестный mode/ratio: ' + $json.key + ' (нужно remake|textimg|none и 1:1|4:5)' } }}",'object')],keep=False))
    w.add(setn('Skip',[('ok','={{ null }}','boolean'),('image_url','','string'),('meta',"={{ { module:'image', mode:'none', skipped:'картинка не нужна для этого типа', error:null } }}",'object')],keep=False))
    for k in ('remake','textimg'):
        pass
    # проверка входа для каждого режима
    w.add(ifn('Remake input OK?',[cond('={{ $json.image_url }}','notEmpty'),cond('={{ $json.row_id }}','notEmpty')]))
    w.add(ifn('Remake input OK? 4:5',[cond('={{ $json.image_url }}','notEmpty'),cond('={{ $json.row_id }}','notEmpty')]))
    w.add(ifn('Textimg input OK?',[cond('={{ $json.text }}','notEmpty'),cond('={{ $json.row_id }}','notEmpty'),cond('={{ $json.prompts_table }}','notEmpty')]))
    w.add(ifn('Textimg input OK? 4:5',[cond('={{ $json.text }}','notEmpty'),cond('={{ $json.row_id }}','notEmpty'),cond('={{ $json.prompts_table }}','notEmpty')]))
    w.add(setn('Bad input',[('ok','={{ false }}','boolean'),('image_url','','string'),('meta',"={{ { module:'image', mode:$json.mode, error:'нет входных полей для ' + $json.key + ': remake нужен image_url+row_id, textimg — text+row_id+prompts_table' } }}",'object')],keep=False))
    w.add(setn('Remake Input',[('image_url','={{ $json.image_url }}','string'),('row_id','={{ $json.row_id }}','string'),('quality','={{ $json.quality }}','string')],keep=False))
    w.add(setn('Remake Input 4:5',[('image_url','={{ $json.image_url }}','string'),('row_id','={{ $json.row_id }}','string'),('quality','={{ $json.quality }}','string')],keep=False))
    w.add(setn('Textimg Input',[('text','={{ $json.text }}','string'),('prompts_table','={{ $json.prompts_table }}','string'),('row_id','={{ $json.row_id }}','string'),('quality','={{ $json.quality }}','string')],keep=False))
    w.add(setn('Textimg Input 4:5',[('text','={{ $json.text }}','string'),('prompts_table','={{ $json.prompts_table }}','string'),('row_id','={{ $json.row_id }}','string'),('quality','={{ $json.quality }}','string')],keep=False))
    w.add(execwf('Image Remake',IMG['remake|1:1'])); w.add(execwf('Image Remake 4:5',IMG['remake|4:5']))
    w.add(execwf('Image From Text',IMG['textimg|1:1'])); w.add(execwf('Image From Text 4:5',IMG['textimg|4:5']))
    w.add(setn('Result',[('ok',"={{ !!$json.image_url && !$json.error }}",'boolean'),('image_url',"={{ String($json.image_url||'') }}",'string'),
      ('meta',"={{ { module:'image', mode:$('In').first().json.mode, ratio:$('In').first().json.ratio, model_used:$json.model_used||null, prompt_used:$json.prompt_used||null, attempts:$json.attempts||null, duration_s:Math.round(($now.toMillis()-$('In').first().json.t0)/100)/10, error:($json.image_url && !$json.error) ? null : String($json.error?.message || $json.error || 'картинка не получена') } }}",'object')],keep=False))
    L=w.link
    L('Start','In'); L('In','Route')
    for i,(chk,inp,ex) in enumerate([('Remake input OK?','Remake Input','Image Remake'),('Remake input OK? 4:5','Remake Input 4:5','Image Remake 4:5'),('Textimg input OK?','Textimg Input','Image From Text'),('Textimg input OK? 4:5','Textimg Input 4:5','Image From Text 4:5')]):
        L('Route',chk,i); L(chk,inp,0); L(chk,'Bad input',1); L(inp,ex); L(ex,'Result')
    L('Route','Skip',4); L('Route','Bad mode',5)
    w.add(sticky('Sticky','LEGO image [std]: единый контракт IMAGE поверх боевых подworkflow (Image Remake / Image From Text, обычные и 4:5 — без изменений).\nВход {mode: remake|textimg|none, ratio: 1:1|4:5, row или image_url / text, row_id, quality, prompts_table}; выход {ok, image_url, meta}. Code/HTTP нет.'))
    return w
if __name__=='__main__': print(deploy(build(),key='image'))
