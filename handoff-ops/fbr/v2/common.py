import sys,json,subprocess,os
sys.path.insert(0,'/home/user/ops')
from n8n import req
PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
SSH={'sshPrivateKey':{'id':'TMOWWqrcetg6ELmE','name':'Postiz server SSH'}}
OAI={'openAiApi':{'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}}
G='https://graph.facebook.com/v21.0/'
Q="const q = (s) => (s === null || s === undefined) ? 'NULL' : \"'\" + String(s).replace(/\\u0000/g,'').replace(/'/g, \"''\") + \"'\";\nconst num = (s) => /^[0-9_]+$/.test(String(s || '')) ? String(s) : '';\n"
PSQL="const psql = (sql) => 'echo ' + Buffer.from(sql).toString('base64') + \" | base64 -d | sudo -n docker exec -i postiz-postgres sh -c 'psql -U \\\"$POSTGRES_USER\\\" -d \\\"$POSTGRES_DB\\\" -At -F \\\"|\\\" -f -'\";\n"
FBERR=r"""
const fbErr = (e) => { if (!e) return ''; const c = e.code;
  if (c === 190) return 'Токен страницы истёк или отозван. Переподключите страницу в Postiz.';
  if (c === 10 || c === 200 || (c >= 200 && c < 300)) return 'Не хватает прав у приложения Facebook: ' + (e.message || '');
  if (c === 4 || c === 17 || c === 32 || c === 613) return 'Facebook ограничил частоту запросов. Подождите несколько минут.';
  return 'Ошибка Facebook: ' + (e.message || JSON.stringify(e)).slice(0, 200); };
"""
def code(n,js,x,y,**kw):
    d={'name':n,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x,y],'parameters':{'jsCode':js}}; d.update(kw); return d
def pgn(n,x,y,query='={{ $json.sql }}',**kw):
    d={'name':n,'type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[x,y],'credentials':PG,'parameters':{'operation':'executeQuery','query':query,'options':{}},'alwaysOutputData':True}; d.update(kw); return d
def http(n,x,y,url,method='GET',body=None,extra=None,**kw):
    p={'method':method,'url':url,'options':{'timeout':60000}}
    if body: p.update({'sendBody':True,'specifyBody':'json','jsonBody':body})
    if extra: p['options'].update(extra)
    d={'name':n,'type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[x,y],'parameters':p,'onError':'continueRegularOutput'}; d.update(kw); return d
def iff(n,x,y,expr):
    return {'name':n,'type':'n8n-nodes-base.if','typeVersion':2.2,'position':[x,y],'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':n,'leftValue':expr,'rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}}}
def cron(n,x,y,minutes):
    return {'name':n,'type':'n8n-nodes-base.scheduleTrigger','typeVersion':1.2,'position':[x,y],'parameters':{'rule':{'interval':[{'field':'minutes','minutesInterval':minutes}]}}}
def subtrig(n,x,y):
    return {'name':n,'type':'n8n-nodes-base.executeWorkflowTrigger','typeVersion':1.1,'position':[x,y],'parameters':{'inputSource':'passthrough'}}
def execwf(n,x,y,wid):
    return {'name':n,'type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'position':[x,y],'parameters':{'source':'database','workflowId':{'__rl':True,'value':wid,'mode':'id'},'options':{'waitForSubWorkflow':False}},'onError':'continueRegularOutput'}
C=lambda b,i=0:{'node':b,'type':'main','index':i}
def check(nodes):
    for n in nodes:
        if n['type'].endswith('.code'):
            open('/tmp/x.js','w').write('async function f(){'+n['parameters']['jsCode']+'\n}')
            r=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True,text=True); assert r.returncode==0,(n['name'],r.stderr)
def deploy(key,name,nodes,conns,settings,activate=True):
    check(nodes)
    idf=f'/home/user/ops/fbr/v2/{key}.id'
    if os.path.exists(idf):
        wid=open(idf).read().strip()
        req('PUT','/api/v1/workflows/'+wid,{'name':name,'nodes':nodes,'connections':conns,'settings':settings})
    else:
        wid=req('POST','/api/v1/workflows',{'name':name,'nodes':nodes,'connections':conns,'settings':settings})['id']; open(idf,'w').write(wid)
    if activate: req('POST',f'/api/v1/workflows/{wid}/activate')
    return wid
def wid(key):
    p=f'/home/user/ops/fbr/v2/{key}.id'
    return open(p).read().strip() if os.path.exists(p) else None
