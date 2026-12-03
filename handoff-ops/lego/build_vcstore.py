# LEGO · vc store: приём снимков версий по вебхуку и запись в lego_versions (Postgres). Токен — в файле .vc_token (в git не кладётся).
import sys,json,os,secrets; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
TF='/home/user/ops/lego/.vc_token'
if not os.path.exists(TF): open(TF,'w').write(secrets.token_hex(24))
TOKEN=open(TF).read().strip()
def build():
    w=WF('LEGO · vc store')
    w.add({'name':'Hook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'lego-vc-save','parameters':{'httpMethod':'POST','path':'lego-vc-save','responseMode':'lastNode','options':{}}})
    w.add(ifn('Token ok?',[cond('={{ $json.body.token }}','equals',TOKEN),cond('={{ $json.body.key }}','notEmpty'),cond('={{ typeof $json.body.wf }}','equals','object')]))
    w.add(pg('Save',"insert into lego_versions(key,n,sha,ts,msg,node_count,active,wf) values($1,$2::int,$3,$4,$5,$6::int,$7::boolean,$8::jsonb) on conflict (key,n) do nothing returning key,n",
        "={{ [ $json.body.key, $json.body.n, $json.body.sha, $json.body.ts, $json.body.msg || '', $json.body.nodes || 0, !!$json.body.active, JSON.stringify($json.body.wf) ] }}"))
    w.add(setn('Saved',[('ok','={{ true }}','boolean'),('key',"={{ $('Hook').first().json.body.key }}",'string'),('n',"={{ $('Hook').first().json.body.n }}",'number')],keep=False))
    w.add(setn('Denied',[('ok','={{ false }}','boolean'),('error','нет доступа или неверный снимок','string')],keep=False))
    w.link('Hook','Token ok?'); w.link('Token ok?','Save',0); w.link('Token ok?','Denied',1); w.link('Save','Saved')
    w.add(sticky('Sticky','LEGO · vc store: принимает снимок workflow (key, n, sha, ts, msg, nodes, active, wf, token) и пишет в lego_versions. Токен — секрет, лежит на машине ассистента (.vc_token). Без Code и HTTP.'))
    return w
if __name__=='__main__':
    wid=deploy(build(),key='vcstore'); print(wid)
    from n8n import req
    req('POST',f'/api/v1/workflows/{wid}/activate')
