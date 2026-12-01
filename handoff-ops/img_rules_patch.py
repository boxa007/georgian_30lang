# Image rules for all image generation (Image Remake bQby..., Image From Text rpZ9...):
# 1080x1350 (4:5) final size, no phones, no text/graphics, one full-frame realistic scene.
import sys,json,time,copy,uuid
sys.path.insert(0,'/home/user/ops')
from n8n import req
RULES_JS=r"""
// Mandatory image rules (owner's task 30.11): 4:5 full-frame realistic scene, no phones, no text, no graphics.
const cleanPrompt = (p) => String(p || '')
  .replace(/\b(?:smart|mobile\s+|cell\s*)?phone\s+(?=(?:photo|photograph|picture|snapshot|shot|image|camera|quality)s?\b)/gi, '')
  .replace(/\b(?:taken|shot)\s+(?:with|on)\s+(?:a|an)\s+(?:smart|mobile\s+|cell\s*)?phone\b/gi, '');
const imageRules = (isDouble) => '\n\nMANDATORY IMAGE RULES (they override anything above):\n'
  + '1. Format: vertical 4:5 portrait frame for a Facebook post. One complete, realistic photographic scene from the story fills the entire frame edge to edge; keep the people and their faces in the central part of the frame, with some space at the top and bottom.\n'
  + '2. Absolutely NO phones in the image: no smartphones or mobile phones in anyone\'s hands or on tables, no phone frames or bezels, no device screens, no app interfaces, no chat windows, no notifications, no screenshots. If the story mentions a phone, a message or a call, show that moment through the people\'s emotions, gestures and the setting instead.\n'
  + '3. Absolutely NO text in the image: no captions, titles, headlines, quotes, subtitles, labels, letters, words, numbers, signs with writing, watermarks, logos, signatures, stickers or emojis. Never write the story, this prompt or any part of these instructions into the image.\n'
  + (isDouble ? '4. No borders, frames, overlays, icons or arrows; if the reference consists of two photos, keep them as clean photographs with no captions or dates between them.'
              : '4. NO graphic elements: no borders, frames, collages, split screens, panels, overlays, icons or arrows - only the photograph itself.');
"""
FIT_PLAN=r"""// Plans the crop to exactly 1080x1350 (4:5): scale to cover, then center-crop.
const i = $json;
const w = Number((i.size && i.size.width) || i.width || 0), h = Number((i.size && i.size.height) || i.height || 0);
const W = 1080, H = 1350;
if (!w || !h) throw new Error('IMAGE_SIZE_UNKNOWN');
const s = Math.max(W / w, H / h), nw = Math.ceil(w * s), nh = Math.ceil(h * s);
return { json: { ...$('Download Result').item.json, src_w: w, src_h: h, nw, nh, x: Math.floor((nw - W) / 2), y: Math.floor((nh - H) / 2) }, binary: $('Download Result').item.binary };"""
def fit_nodes(x,y):
    return [
     {'id':str(uuid.uuid4()),'name':'Image Info','type':'n8n-nodes-base.editImage','typeVersion':1,'position':[x,y+180],'parameters':{'operation':'information'}},
     {'id':str(uuid.uuid4()),'name':'Fit Plan','type':'n8n-nodes-base.code','typeVersion':2,'position':[x+200,y+180],'parameters':{'mode':'runOnceForEachItem','jsCode':FIT_PLAN}},
     {'id':str(uuid.uuid4()),'name':'Fit 4:5','type':'n8n-nodes-base.editImage','typeVersion':1,'position':[x+400,y+180],'parameters':{'operation':'multiStep','operations':{'operations':[
        {'operation':'resize','width':'={{ $json.nw }}','height':'={{ $json.nh }}','resizeOption':'ignoreAspectRatio'},
        {'operation':'crop','width':1080,'height':1350,'positionX':'={{ $json.x }}','positionY':'={{ $json.y }}'}]},'options':{'format':'jpeg','quality':95}}}]
def patch(wid, remake, apply):
    w=req('GET','/api/v1/workflows/'+wid); upd=w['updatedAt']
    json.dump(w,open(f'/home/user/ops/backups/{wid}_{int(time.time())}_preimgrules.json','w'),ensure_ascii=False)
    nd={n['name']:n for n in w['nodes']}; c=w['connections']
    assert 'Fit 4:5' not in nd
    dr=nd['Decide Route']['parameters']['jsCode']
    if remake:
        o="let route=cfg.force_model"
        assert dr.count(o)==1
        dr=RULES_JS+dr.replace(o,"cfg.image_prompt=cleanPrompt(cfg.image_prompt)+imageRules(is_double===true);\n"+o)
        for g,old,new in (('Gen Flare',"aspect_ratio:'auto'","aspect_ratio:'3:4'"),('Gen Qwen',"aspect_ratio:'match_input_image'","aspect_ratio:'3:4'"),
                          ('Gen Grok',"$('Decide Route').first().json.image_url)} })","$('Decide Route').first().json.image_url),aspect_ratio:'3:4'} })")):
            b=nd[g]['parameters']['jsonBody']; assert b.count(old)==1,(g,old); nd[g]['parameters']['jsonBody']=b.replace(old,new)
    else:
        o="return [{json:{image_prompt:prompt,"
        assert dr.count(o)==1
        dr=RULES_JS+dr.replace(o,"return [{json:{image_prompt:cleanPrompt(prompt)+imageRules(false),")
        for g in ('Gen Flare','Gen Grok','Gen Qwen'): assert "aspect_ratio: '3:4'" in nd[g]['parameters']['jsonBody']
    nd['Decide Route']['parameters']['jsCode']=dr
    # insert Image Info -> Fit Plan -> Fit 4:5 between Download Result and Get Grain
    x,y=nd['Download Result']['position']
    w['nodes']+=fit_nodes(x,y)
    outs=c['Download Result']['main']; assert [t['node'] for t in outs[0]]==['Get Grain'],outs
    outs[0]=[{'node':'Image Info','type':'main','index':0}]
    c['Image Info']={'main':[[{'node':'Fit Plan','type':'main','index':0}]]}
    c['Fit Plan']={'main':[[{'node':'Fit 4:5','type':'main','index':0}]]}
    c['Fit 4:5']={'main':[[{'node':'Get Grain','type':'main','index':0}]]}
    jg=nd['Join Grain']['parameters']['jsCode']; o="$('Download Result').item.binary.data"; assert jg.count(o)==1
    nd['Join Grain']['parameters']['jsCode']=jg.replace(o,"$('Fit 4:5').item.binary.data")
    # syntax check of the edited code
    import subprocess
    for n in ('Decide Route',):
        open('/tmp/x.js','w').write('async function f(){'+nd[n]['parameters']['jsCode']+'\n}')
        r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,r.stderr
    st={k:v for k,v in w['settings'].items() if k in('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
    if not apply: print('dry ok',wid); return
    assert req('GET','/api/v1/workflows/'+wid)['updatedAt']==upd
    r=req('PUT','/api/v1/workflows/'+wid,{'name':w['name'],'nodes':w['nodes'],'connections':c,'settings':st})
    print('updated',wid,r['updatedAt'],r['active'])
if __name__=='__main__':
    a=len(sys.argv)>1 and sys.argv[1]=='apply'
    patch('bQbyxWxM7H6BSYww',True,a); patch('rpZ96MZIhca6Q96a',False,a)
