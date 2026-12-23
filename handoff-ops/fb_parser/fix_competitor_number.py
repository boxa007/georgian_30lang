import json,re,sys,subprocess
sys.path.insert(0,'/home/user/ops')
from n8n import req
w=json.load(open('/tmp/wf_kS8_live.json'))
assert req('GET','/api/v1/workflows/kS8KYt4zwhQl8ZKx')['updatedAt']==w['updatedAt']
json.dump(json.loads(re.sub(r'apify_api_\w+','***',json.dumps(w))),open('/home/user/ops/backups/kS8KYt4zwhQl8ZKx_before6_compnum.json','w'),ensure_ascii=False)
n={x['name']:x for x in w['nodes']}['Собрать пакет']['parameters']
js=n['jsCode']
a="const rows = posts.map(p => ({"; assert a in js
js=js.replace(a,"""// Номер конкурента заполнен вручную в таблице доноров (120) — копируем в каждый пост (122).
const cn = $('Loop Over Items3').first().json.competitors_number;
const comp = (cn === undefined || cn === null || cn === '') ? {} : { competitor_number: Number(cn) };
const rows = posts.map(p => ({
  ...comp,""")
n['jsCode']=js
st={k:v for k,v in w['settings'].items() if k in('executionOrder','errorWorkflow','executionTimeout','timezone','callerPolicy')}
# local test of the node code before upload
open('/tmp/fb/c.js','w').write("const code="+json.dumps(js)+""";
for (const cn of ['3','',null]) {
  const $=(name)=> name==='Loop Over Items3' ? {first:()=>({json:{competitors_number:cn}})} : {all:()=>[{json:{postId:'1',status:0}}]};
  const out=new Function('$','$now',code)($,{toISO:()=>'now'});
  console.log(JSON.stringify(cn),'->',out[0].json.items[0].competitor_number);
}
""")
print(subprocess.run(['node','/tmp/fb/c.js'],capture_output=True,text=True))
req('PUT','/api/v1/workflows/kS8KYt4zwhQl8ZKx',{'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':st})
a=req('GET','/api/v1/workflows/kS8KYt4zwhQl8ZKx')
print(a['active'],len(a['nodes']),'competitor_number' in json.dumps(a))
open('/home/user/deepseek/handoff-ops/fb_parser/kS8KYt4zwhQl8ZKx_scraperone.json','w').write(re.sub(r'apify_api_\w+','***',json.dumps(a,ensure_ascii=False,indent=1)))
