# Copies of all image generators with the 4:5 / no phones / no text rules. Originals untouched.
import sys,json,time,copy,uuid,subprocess
sys.path.insert(0,'/home/user/ops')
from n8n import req
import img_rules_patch as R
OUT='/home/user/ops/img45_ids.json'
ids=json.load(open(OUT)) if __import__('os').path.exists(OUT) else {}
ST=('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')
def patch_obj(w, remake):
    nd={n['name']:n for n in w['nodes']}; c=w['connections']
    dr=nd['Decide Route']['parameters']['jsCode']
    if remake:
        o="let route=cfg.force_model"; assert dr.count(o)==1
        dr=R.RULES_JS+dr.replace(o,"cfg.image_prompt=cleanPrompt(cfg.image_prompt)+imageRules(is_double===true);\n"+o)
        for g,old,new in (('Gen Flare',"aspect_ratio:'auto'","aspect_ratio:'3:4'"),('Gen Qwen',"aspect_ratio:'match_input_image'","aspect_ratio:'3:4'"),
                          ('Gen Grok',"$('Decide Route').first().json.image_url)} })","$('Decide Route').first().json.image_url),aspect_ratio:'3:4'} })")):
            b=nd[g]['parameters']['jsonBody']; assert b.count(old)==1,(g,old); nd[g]['parameters']['jsonBody']=b.replace(old,new)
    else:
        o="return [{json:{image_prompt:prompt,"; assert dr.count(o)==1
        dr=R.RULES_JS+dr.replace(o,"return [{json:{image_prompt:cleanPrompt(prompt)+imageRules(false),")
    nd['Decide Route']['parameters']['jsCode']=dr
    x,y=nd['Download Result']['position']; w['nodes']+=R.fit_nodes(x,y)
    outs=c['Download Result']['main']; assert [t['node'] for t in outs[0]]==['Get Grain']
    outs[0]=[{'node':'Image Info','type':'main','index':0}]
    c['Image Info']={'main':[[{'node':'Fit Plan','type':'main','index':0}]]}
    c['Fit Plan']={'main':[[{'node':'Fit 4:5','type':'main','index':0}]]}
    c['Fit 4:5']={'main':[[{'node':'Get Grain','type':'main','index':0}]]}
    jg=nd['Join Grain']['parameters']['jsCode']; o="$('Download Result').item.binary.data"; assert jg.count(o)==1
    nd['Join Grain']['parameters']['jsCode']=jg.replace(o,"$('Fit 4:5').item.binary.data")
    for n in w['nodes']:
        if n['type'].endswith('.code'):
            open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
            r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,(n['name'],r.stderr)
    return w
def create(src, name, mutate):
    w=req('GET','/api/v1/workflows/'+src)
    json.dump(w,open(f'/home/user/ops/backups/{src}_{int(time.time())}_pre45copy.json','w'),ensure_ascii=False)
    w=copy.deepcopy(w); mutate(w)
    for n in w['nodes']: n['id']=str(uuid.uuid4())
    st={k:v for k,v in w['settings'].items() if k in ST}
    body={'name':name,'nodes':w['nodes'],'connections':w['connections'],'settings':st}
    if src in ids: req('PUT','/api/v1/workflows/'+ids[src],body); wid=ids[src]
    else: wid=req('POST','/api/v1/workflows',body)['id']; ids[src]=wid; json.dump(ids,open(OUT,'w'),indent=1)
    req('POST',f'/api/v1/workflows/{wid}/activate'); return wid
SUBS={'bQbyxWxM7H6BSYww':True,'rpZ96MZIhca6Q96a':False}
for s,rm in SUBS.items():
    nm=req('GET','/api/v1/workflows/'+s)['name']
    print(s,'->',create(s, nm+' — 4:5, без телефонов и текста', lambda w,rm=rm: patch_obj(w,rm)))
GENS=['b9crSDPva1ILFdk2','SJRXQ8StMsm7xHuQ','PMtkf1sN3kWDg35F','SCmk4Z2avk9fxc2B','6BCyUdOypyUznHKu','6qFITNr3uAcKIMcM','De8pX3nAPq20Sx9I','CQVnlTWiKkbvfNEO']
def gen_mut(w):
    for n in w['nodes']:
        if n['type'].endswith('webhook'):
            p=n['parameters']['path']; n['parameters']['path']=(p[:-3]+'-4x5-br') if p.endswith('-br') else p+'-4x5'; n['webhookId']=str(uuid.uuid4())
        if n['type'].endswith('executeWorkflow') and isinstance(n['parameters'].get('workflowId'),dict):
            v=n['parameters']['workflowId'].get('value')
            if v in SUBS: n['parameters']['workflowId']={'__rl':True,'value':ids[v],'mode':'id'}
links={}
for g in GENS:
    nm=req('GET','/api/v1/workflows/'+g)['name']
    wid=create(g, ('КАРТИНКИ 4:5 · '+nm)[:120], gen_mut)
    w=req('GET','/api/v1/workflows/'+wid)
    links[wid]={'name':w['name'],'active':w['active'],'hooks':[n['parameters']['path'] for n in w['nodes'] if n['type'].endswith('webhook')],
                'subs':sorted({n['parameters']['workflowId']['value'] for n in w['nodes'] if n['type'].endswith('executeWorkflow') and not n.get('disabled') and isinstance(n['parameters'].get('workflowId'),dict)})}
json.dump(links,open('/home/user/ops/img45_links.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(links,ensure_ascii=False,indent=1))
