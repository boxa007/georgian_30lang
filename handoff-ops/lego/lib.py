"""LEGO std: сборка workflow из СТАНДАРТНЫХ нод n8n (Set / IF / Switch / OpenAI / Wait / Execute Workflow / Postgres).
Code и HTTP — только через js()/http() и только там, где стандартной ноды нет (см. lego/README.md)."""
import json, uuid, sys
sys.path.insert(0,'/home/user/ops')
from n8n import req

CRED_OPENAI={"openAiApi":{"id":"LxJl5BNYD3w1oDoL","name":"Sergey_api"}}
CRED_PG={"postgres":{"id":"r1ms6ufD2FlUoEjy","name":"Dispatcher DB (postgres)"}}
def _id(): return str(uuid.uuid4())

class WF:
    def __init__(s,name,timeout=600):
        s.name=name; s.nodes=[]; s.conn={}; s.timeout=timeout; s.x=0; s.y=0
    def add(s,n,pos=None):
        n['id']=_id(); n['position']=pos or [s.x,s.y]; s.x+=240
        assert all(n['name']!=m['name'] for m in s.nodes), 'dup '+n['name']
        s.nodes.append(n); return n['name']
    def link(s,a,b,out=0,inp=0):
        o=s.conn.setdefault(a,{'main':[]})['main']
        while len(o)<=out: o.append([])
        o[out].append({'node':b,'type':'main','index':inp})
    def chain(s,*names):
        for a,b in zip(names,names[1:]): s.link(a,b)
    def json(s):
        return {'name':s.name,'nodes':s.nodes,'connections':s.conn,
                'settings':{'executionOrder':'v1','executionTimeout':s.timeout,'callerPolicy':'workflowsFromSameOwner'}}

def trigger(name='Start'):
    return {'name':name,'type':'n8n-nodes-base.executeWorkflowTrigger','typeVersion':1.1,'parameters':{'inputSource':'passthrough'}}

def setn(name,fields,keep=True,err=None):
    """fields: список (имя, значение-выражение/текст, тип string|number|boolean|object|array)"""
    a=[{'id':_id(),'name':n,'value':v,'type':t} for n,v,t in fields]
    d={'name':name,'type':'n8n-nodes-base.set','typeVersion':3.4,
       'parameters':{'assignments':{'assignments':a},'includeOtherFields':keep,'options':{}}}
    if err: d['onError']=err
    return d

def _cond(left,op,right=None,typ='string'):
    c={'id':_id(),'leftValue':left,'operator':{'type':typ,'operation':op}}
    if right is not None: c['rightValue']=right
    else: c['operator']['singleValue']=True
    return c
def cond(left,op,right=None,typ='string'): return _cond(left,op,right,typ)

def ifn(name,conds,comb='and'):
    return {'name':name,'type':'n8n-nodes-base.if','typeVersion':2.2,
      'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose','version':2},
        'conditions':conds,'combinator':comb},'looseTypeValidation':True,'options':{}}}

def switch(name,rules,fallback=True):
    """rules: список (метка, [cond...])"""
    vals=[{'conditions':{'options':{'caseSensitive':False,'leftValue':'','typeValidation':'loose','version':2},
            'conditions':cs,'combinator':'and'},'renameOutput':True,'outputKey':k} for k,cs in rules]
    return {'name':name,'type':'n8n-nodes-base.switch','typeVersion':3.2,
      'parameters':{'rules':{'values':vals},'looseTypeValidation':True,'options':({'fallbackOutput':'extra'} if fallback else {})}}

def wait(name,expr_seconds):
    return {'name':name,'type':'n8n-nodes-base.wait','typeVersion':1.1,'webhookId':_id(),'parameters':{'amount':expr_seconds}}

def openai(name,model,system,user,schema=None,schema_name='out',max_tokens=16000,effort=None,err='continueErrorOutput',tries=2,timeout=None):
    opts={'maxTokens':max_tokens}
    if schema is not None:
        opts['textFormat']={'textOptions':{'type':'json_schema','name':schema_name,'schema':schema,'strict':True}}
    if effort: opts['reasoning']={'reasoningOptions':{'effort':effort}}
    if timeout: opts['timeout']=timeout
    return {'name':name,'type':'@n8n/n8n-nodes-langchain.openAi','typeVersion':2.1,'retryOnFail':True,'maxTries':tries,
      'waitBetweenTries':5000,'onError':err,
      'parameters':{'modelId':{'__rl':True,'value':model,'mode':'id'},
        'responses':{'values':[{'role':'system','content':system},{'content':user}]},
        'builtInTools':{},'simplify':False,'options':opts},'credentials':CRED_OPENAI}

def execwf(name,wf_id_expr,err='continueRegularOutput'):
    return {'name':name,'type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'onError':err,
      'parameters':{'source':'database','workflowId':{'__rl':True,'value':wf_id_expr,'mode':'id'},'mode':'once','options':{'waitForSubWorkflow':True}}}

def pg(name,query,replacement=None):
    o={}
    if replacement: o['queryReplacement']=replacement
    return {'name':name,'type':'n8n-nodes-base.postgres','typeVersion':2.5,'alwaysOutputData':True,
      'parameters':{'operation':'executeQuery','query':query,'options':o},'credentials':CRED_PG}

def sticky(name,text,w=480,h=200):
    return {'name':name,'type':'n8n-nodes-base.stickyNote','typeVersion':1,'parameters':{'content':text,'width':w,'height':h}}

def js(name,code,why,err=None):
    """Code-нода — ТОЛЬКО с обоснованием why (попадает в README и заметку)"""
    JS_LOG.append((name,why))
    d={'name':name,'type':'n8n-nodes-base.code','typeVersion':2,'parameters':{'jsCode':'// JS-ИСКЛЮЧЕНИЕ: '+why+'\n'+code}}
    if err: d['onError']=err
    return d
JS_LOG=[]

def deploy(w,ids_file='/home/user/ops/lego/std_ids.json',key=None):
    ids=json.load(open(ids_file)) if __import__('os').path.exists(ids_file) else {}
    body=w.json(); key=key or w.name
    assert body['name'].startswith('LEGO'), 'только LEGO-workflow'
    if key in ids:
        cur=req('GET','/api/v1/workflows/'+ids[key])
        try:
            import vc; vc.snap_key(key,'авто: перед deploy')
        except Exception as e: print('снимок перед deploy не сделан:',str(e)[:80])
        json.dump(cur,open(f'/home/user/ops/backups/{ids[key]}_{__import__("time").strftime("%H%M%S")}_std_pre.json','w'),ensure_ascii=False)
        r=req('PUT','/api/v1/workflows/'+ids[key],body)
    else:
        r=req('POST','/api/v1/workflows',body); ids[key]=r['id']
    json.dump(ids,open(ids_file,'w'),indent=1,ensure_ascii=False)
    try:
        import vc; vc.snap_key(key,'deploy '+w.name)
    except Exception as e: print('снимок версии не сделан:',str(e)[:80])
    json.dump(body,open(f'/home/user/ops/lego/{key.replace(" ","_").replace("·","").replace("/","_").strip("_")}.json','w'),ensure_ascii=False,indent=1)
    return ids[key]
