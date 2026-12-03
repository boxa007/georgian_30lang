# создаёт тестовую строку в таблице 974 (копия полей строки 4881; website=[95] prykmeta). Только 974!
import sys,json,uuid,urllib.request,urllib.error,time
sys.path.insert(0,'/home/user/ops')
import br
from n8n import req,B
from pgq import _rm
def make(src_id=4881):
    src=br.br_get('rows/table/974/%d/?user_field_names=true'%src_id)
    body={'text-orig':src['text-orig'],'lang':[13],'image_url':src['image_url'],'website':[95]}
    p='tmpbw-'+uuid.uuid4().hex[:12]
    wf={'name':'TMP sql brw '+p,'nodes':[
     {'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}},'name':'W','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p},
     {'parameters':{'method':'POST','url':'https://kuts.air2.top:8443/api/database/rows/table/974/?user_field_names=true','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','sendBody':True,'specifyBody':'json','jsonBody':json.dumps(body),'options':{}},'name':'H','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[300,0],'credentials':{'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}}],
     'connections':{'W':{'main':[[{'node':'H','type':'main','index':0}]]}},'settings':{'executionOrder':'v1'}}
    w=req('POST','/api/v1/workflows',wf)
    try:
        req('POST',f"/api/v1/workflows/{w['id']}/activate")
        for i in range(6):
            try:
                r=urllib.request.Request(B+'/webhook/'+p,data=b'{}',method='POST',headers={'Content-Type':'application/json'})
                return json.loads(urllib.request.urlopen(r,timeout=60).read().decode()).get('id')
            except urllib.error.HTTPError as e:
                if e.code==404 and i<5: time.sleep(2); continue
                raise
    finally: _rm(w['id'])
if __name__=='__main__': print(make())
