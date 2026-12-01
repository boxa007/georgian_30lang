# Test the NEW nodes alone: stub 'Edit Fields4' + 'Assemble Base' feed the real Discussion nodes.
import json,uuid,urllib.request,urllib.error,sys,time
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
from disc_nodes import build_nodes,CONN
def run(stories,timeout=290):
    p='tmpu-'+uuid.uuid4().hex[:16]
    cred={'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'}
    stub1="const s=$input.first().json.body.story; return [{json:{lang:s.lang}}];"
    stub2="const s=$('Webhook').first().json.body.story; return [{json:{part1:s.part1,part2:s.part2,part2_label:'ЧАСТЬ 2',part3_label:'ЧАСТЬ 3',text:'x',blog_body:'b'}}];"
    nodes=[{'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
      {'name':'Edit Fields4','type':'n8n-nodes-base.code','typeVersion':2,'position':[200,0],'parameters':{'jsCode':stub1}},
      {'name':'Assemble Base','type':'n8n-nodes-base.code','typeVersion':2,'position':[400,0],'parameters':{'jsCode':stub2}}]+build_nodes(400,0,cred)
    conns={'Webhook':{'main':[[{'node':'Edit Fields4','type':'main','index':0}]]},'Edit Fields4':{'main':[[{'node':'Assemble Base','type':'main','index':0}]]},'Assemble Base':{'main':[[{'node':'Discussion Input','type':'main','index':0}]]}}
    conns.update(CONN)
    w=req('POST','/api/v1/workflows',{'name':'TMP sql unit '+p,'nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1'}})
    res=[]
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for s in stories:
            body=json.dumps({'story':s}).encode()
            for i in range(6):
                try:
                    r=urllib.request.Request(B+'/webhook/'+p,data=body,method='POST',headers={'Content-Type':'application/json'})
                    with urllib.request.urlopen(r,timeout=timeout) as f: res.append(json.loads(f.read().decode())); break
                except urllib.error.HTTPError as e:
                    if e.code==404 and i<5: time.sleep(2); continue
                    res.append({'error':e.read().decode()[:300]}); break
        return res
    finally: _rm(w['id'])
if __name__=='__main__':
    st=[s for s in json.load(open('/home/user/ops/test_stories.json')) if s['lang'] in ('romunian','czech','spanish','hungerian')]
    res=run(st)
    for s,r in zip(st,res):
        print('=====',s['lang'],'|',r.get('discussion_status'),'attempts',r.get('discussion_attempts'),'reasons',r.get('discussion_reasons'),'tokens',r.get('discussion_tokens'),'breaks',r.get('comment_breaks'),r.get('error',''))
        t=r.get('comment_text','')
        print(t[:60].replace('\n',' | '),' ... ',t[-900:])
