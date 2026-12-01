import json,uuid,urllib.request,urllib.error,sys,time
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
SYS=open('/home/user/ops/prompts/discussion_system.txt').read()
LN={'germany':'German','france':'French','romunian':'Romanian','spanish':'Spanish','portuguese':'Portuguese','hungerian':'Hungarian','czech':'Czech'}
def run(stories,model='gpt-5.6-luna',timeout=280):
    p='tmpd-'+uuid.uuid4().hex[:16]
    build="""const S=$input.first().json.body.stories, SYS=$input.first().json.body.sys, M=$input.first().json.body.model;
return S.map((s,i)=>({json:{i,lang:s.lang,body:{model:M,max_output_tokens:4000,input:[{role:'system',content:SYS},{role:'user',content:'Создай дискуссионный блок на основании следующей истории.\\n\\nЯзык результата: '+s.language+'\\n\\nЧАСТЬ 1:\\n'+s.part1+'\\n\\nЧАСТЬ 2:\\n'+s.part2}]}}}));"""
    collect="""return [{json:{results:$input.all().map(it=>{const r=it.json;let t='';try{t=(r.output||[]).filter(o=>o.type==='message').map(o=>o.content.map(c=>c.text||'').join('')).join('\\n')}catch(e){}return {text:t,usage:r.usage,status:r.status,err:r.error||null}})}}];"""
    wf={'name':'TMP sql disc '+p,'nodes':[
     {'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p},
     {'parameters':{'jsCode':build},'name':'B','type':'n8n-nodes-base.code','typeVersion':2,'position':[250,0]},
     {'parameters':{'method':'POST','url':'https://api.openai.com/v1/responses','authentication':'predefinedCredentialType','nodeCredentialType':'openAiApi','sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify($json.body) }}','options':{'timeout':120000}},'name':'O','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[500,0],'credentials':{'openAiApi':{'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}}},
     {'parameters':{'jsCode':collect},'name':'C','type':'n8n-nodes-base.code','typeVersion':2,'position':[750,0]}],
     'connections':{'W':{'main':[[{'node':'B','type':'main','index':0}]]},'B':{'main':[[{'node':'O','type':'main','index':0}]]},'O':{'main':[[{'node':'C','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        body=json.dumps({'stories':stories,'sys':SYS,'model':model}).encode()
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+p,data=body,method='POST',headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(r,timeout=timeout) as f: return json.loads(f.read().decode())['results']
            except urllib.error.HTTPError as e:
                if e.code==404 and i<5: time.sleep(2); continue
                raise RuntimeError(e.read().decode()[:400])
    finally: _rm(w['id'])
if __name__=='__main__':
    st=[s for s in json.load(open('/home/user/ops/test_stories.json')) if s['lang'] in LN]
    for s in st: s['language']=LN[s['lang']]
    res=run(st)
    json.dump(res,open('/home/user/ops/disc_results.json','w'),ensure_ascii=False)
    for s,r in zip(st,res):
        print('=====',s['language'],'| words',len(r['text'].split()),'| tokens',(r.get('usage') or {}).get('total_tokens'),r['status'],r['err'] or '')
        print(r['text'])
