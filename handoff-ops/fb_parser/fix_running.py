import json,copy,uuid,sys,re,time
sys.path.insert(0,'/home/user/ops')
from n8n import req
w=req('GET','/api/v1/workflows/kS8KYt4zwhQl8ZKx')
json.dump(json.loads(re.sub(r'apify_api_\w+','***',json.dumps(w))),open('/home/user/ops/backups/kS8KYt4zwhQl8ZKx_before5_running.json','w'),ensure_ascii=False)
N={n['name']:n for n in w['nodes']}; C=w['connections']
link=lambda t:[{'node':t,'type':'main','index':0}]
r=N['Apify: запуск']['parameters']
r['queryParameters']['parameters'].append({'name':'waitForFinish','value':'60'}); r['options']['timeout']=90000
q=N['Apify: запуск']['position']
def add(name,base,pos,params):
    n=copy.deepcopy(N[base]); n['name']=name; n['id']=str(uuid.uuid4()); n['position']=pos; n['parameters']=params; n.pop('webhookId',None)
    w['nodes'].append(n); N[name]=n
p=copy.deepcopy(N['Есть что писать?']['parameters'])
p['conditions']['conditions']=[{'id':str(uuid.uuid4()),'leftValue':"={{ ['RUNNING','READY'].includes((($json.data) || {}).status) }}",'rightValue':'','operator':{'type':'boolean','operation':'true','singleValue':True}}]
add('Ещё парсится?','Есть что писать?',[q[0]+110,q[1]+220],p)
u=copy.deepcopy(N['BR Ошибка выдачи']['parameters'])
u['jsonBody']="={{ JSON.stringify({ posts: 'id_ready', status_scrape: 'ещё парсится ' + $now.format('yyyy-MM-dd HH:mm') }) }}"
add('BR Вернуть в очередь','BR Ошибка выдачи',[q[0]+330,q[1]+220],u)
assert [t['node'] for t in C['Apify: запуск']['main'][0]]==['GFR']
C['Apify: запуск']['main']=[link('Ещё парсится?')]
C['Ещё парсится?']={'main':[link('BR Вернуть в очередь'),link('GFR')]}
C['BR Вернуть в очередь']={'main':[link('Wait5')]}
st={k:v for k,v in w['settings'].items() if k in('executionOrder','errorWorkflow','executionTimeout','timezone','callerPolicy')}
req('PUT','/api/v1/workflows/kS8KYt4zwhQl8ZKx',{'name':w['name'],'nodes':w['nodes'],'connections':C,'settings':st})
a=req('GET','/api/v1/workflows/kS8KYt4zwhQl8ZKx')
print('active',a['active'],len(a['nodes']))
open('/home/user/deepseek/handoff-ops/fb_parser/kS8KYt4zwhQl8ZKx_scraperone.json','w').write(re.sub(r'apify_api_\w+','***',json.dumps(a,ensure_ascii=False,indent=1)))
