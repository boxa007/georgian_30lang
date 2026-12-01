import sys,json,copy,uuid,time,threading,urllib.request,urllib.error,re
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
PRE=['Row Source','Edit Fields4','Edit Fields1','Select CTA Variant1','Limit1','Render Story Prompt']
def build(model):
    w=req('GET','/api/v1/workflows/b9crSDPva1ILFdk2'); nd={n['name']:copy.deepcopy(n) for n in w['nodes']}
    p='tmpg-'+uuid.uuid4().hex[:14]
    nodes=[nd[k] for k in PRE]
    sw=nd['Story Writer 3 Parts2']; sw['onError']='continueRegularOutput'; sw['retryOnFail']=True; sw['maxTries']=5; sw['waitBetweenTries']=5000
    jb=sw['parameters']['jsonBody']
    if model.startswith('gemini'):
        m=re.search(r'"schema": (\{.*\})\s*\}\s*\}, "store"',jb,re.S)
        schema=m.group(1)
        sw['parameters']['url']=f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
        sw['parameters']['nodeCredentialType']='googlePalmApi'
        sw['credentials']={'googlePalmApi':{'id':'tObhf0ILa2CLvUIB','name':'AND Gemini'}}
        sw['parameters']['jsonBody']='={{ JSON.stringify({"systemInstruction":{"parts":[{"text":$json.system_prompt}]},"contents":[{"role":"user","parts":[{"text":$json.user_prompt}]}],"generationConfig":{"maxOutputTokens":16000,"responseMimeType":"application/json","responseJsonSchema":'+schema+' } }) }}'
    else:
        base,_,opt=model.partition('@')
        jb=jb.replace('"model": "gpt-5.6-luna"','"model": "%s"'%base)
        for o in filter(None,opt.split(',')):
            k,v=o.split('=')[0],o.split('=')[1]
            if k=='e': jb=jb.replace('"max_output_tokens": 16000,','"max_output_tokens": 16000, "reasoning": {"effort": "%s"},'%v)
            if k=='v': jb=jb.replace('"text": {"format"','"text": {"verbosity": "%s", "format"'%v)
            if k=='L':
                if v!='2': jb=jb.replace('"part1": {"type": "string", "minLength": 1500}','"part1": {"type": "string", "minLength": 3400}').replace('"part2": {"type": "string", "minLength": 1500}','"part2": {"type": "string", "minLength": 2800}').replace('"part3": {"type": "string", "minLength": 1500}','"part3": {"type": "string", "minLength": 3400}').replace('"part4": {"type": "string", "minLength": 2500}','"part4": {"type": "string", "minLength": 6500}')
                add=' + "\\n\\n=== ТОЧНЫЙ ОБЪЁМ В ЗНАКАХ (проверь перед ответом) ===\\nТы склонна писать короче, чем нужно. Ориентир в знаках с пробелами: part1 3400–4000, part2 2800–3300, part3 3400–4000, part4 6500–8000. Добирай объём не водой, а сценами: диалогом, физической деталью, внутренней реакцией. Если часть короче нижней границы, допиши в неё ещё одну сцену."'
                jb=jb.replace('"content": $json.system_prompt}','"content": $json.system_prompt'+add+'}')
                assert 'ТОЧНЫЙ ОБЪЁМ' in jb; v='L'
            assert v in jb
        sw['parameters']['jsonBody']=jb
        assert base in jb
    nodes.append(sw)
    nodes+=[{'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
      {'name':'Row In','type':'n8n-nodes-base.code','typeVersion':2,'position':[200,0],'parameters':{'jsCode':"return [{json:$input.first().json.body.row}];"}},
      {'name':'Edit Fields46','type':'n8n-nodes-base.code','typeVersion':2,'position':[400,0],'parameters':{'jsCode':"return [{json:{...$input.first().json,nanobanana:''},pairedItem:{item:0}}];"}}]
    conns={}
    for k,v in w['connections'].items():
        if k in PRE: conns[k]={'main':[[c for c in (o or []) if c['node'] in PRE+['Story Writer 3 Parts2']] for o in v['main']]}
    conns['Webhook']={'main':[[{'node':'Row In','type':'main','index':0}]]}
    conns['Row In']={'main':[[{'node':'Edit Fields46','type':'main','index':0}]]}
    conns['Edit Fields46']={'main':[[{'node':'Row Source','type':'main','index':0}]]}
    conns['Row Source']={'main':[[{'node':'Edit Fields4','type':'main','index':0}]]}
    conns['Edit Fields4']={'main':[[{'node':'Edit Fields1','type':'main','index':0}]]}
    return p,{'name':'TMP gen4m '+model.replace('@',' '),'nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','executionTimeout':900}}
def run(model,row,res):
    p,wf=build(model); w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate"); time.sleep(1.5)
        body=json.dumps({'row':row}).encode()
        for i in range(8):
            try:
                s=time.time()
                with urllib.request.urlopen(urllib.request.Request(B+'/webhook/'+p,data=body,method='POST',headers={'Content-Type':'application/json'}),timeout=800) as f:
                    res[model]={'t':round(time.time()-s,1),'r':json.loads(f.read().decode())}; return
            except urllib.error.HTTPError as e:
                if e.code==404 and i<7: time.sleep(2); continue
                res[model]={'error':f'{e.code} '+e.read().decode()[:600]}; return
            except Exception as e: res[model]={'error':str(e)[:300]}; return
    finally: _rm(w['id'])
if __name__=='__main__':
    row=json.load(open('/home/user/ops/gen5_ru7_raw.json'))['rows'][0]
    models=sys.argv[1:]
    res={}; th=[threading.Thread(target=run,args=(m,row,res)) for m in models]
    [t.start() for t in th]; [t.join() for t in th]
    old={}
    try: old=json.load(open('/home/user/ops/gen4m_raw.json'))
    except: pass
    old.update(res); json.dump(old,open('/home/user/ops/gen4m_raw.json','w'),ensure_ascii=False)
    for m,v in res.items(): print(m, v.get('t'), str(v.get('error') or '')[:600])
