# Тест без модели: временный workflow Webhook -> Edit Fields4 -> Select CTA Variant1 (патч fix_kw3, FB) -> FB Limits -> Mock (ответ модели) -> FB Measure. Удаляется.
import sys,json,copy,uuid,urllib.request,collections
sys.path.insert(0,'/home/user/ops')
from n8n import req,B
from pgq import _rm
import fix_kw3
w=req('GET','/api/v1/workflows/N15uCiA6vtuw9ksv'); nd={n['name']:copy.deepcopy(n) for n in w['nodes']}
fix_kw3.patch(nd,'FB')
p='tmpg-'+uuid.uuid4().hex[:14]
def code(name,js,x): return {'name':name,'type':'n8n-nodes-base.code','typeVersion':2,'position':[x,0],'parameters':{'jsCode':js}}
MOCK=r"""const b = $('Webhook').first().json.body;
const post = 'Первая строка крючок.\n' + 'Абзац истории. '.repeat(700) + '...';
const comment = 'Окончание. '.repeat(320);
return [{ json: { status: 'completed', output: [{ type: 'message', content: [{ type: 'output_text', text: JSON.stringify({ narrator_gender: 'female', post, comment, cta: b.cta }) }] }] } }];"""
sel=nd['Select CTA Variant1']; sel['position']=[400,0]; lim=nd['FB Limits']; lim['position']=[600,0]; me=nd['FB Measure']; me['position']=[1000,0]
nodes=[{'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':1,'position':[0,0],'webhookId':p,'parameters':{'httpMethod':'POST','path':p,'responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
       code('Edit Fields4',"return [{json:{lang:$input.first().json.body.lang}}];",200),sel,lim,code('Mock',MOCK,800),me,
       code('Out',"return [{json:{sel:$('Select CTA Variant1').first().json, m:$input.first().json}}];",1200)]
ch=['Webhook','Edit Fields4','Select CTA Variant1','FB Limits','Mock','FB Measure','Out']
conns={a:{'main':[[{'node':b,'type':'main','index':0}]]} for a,b in zip(ch,ch[1:])}
wf=req('POST','/api/v1/workflows',{'name':'TMP kw3 fbsel '+p,'nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1'}})
out=[]
try:
    req('POST',f"/api/v1/workflows/{wf['id']}/activate")
    cases=[(l,'') for l in ['russian']*10+['georgian']*5+['hungerian']*5+['polish']*4+['arabic']*3]+[('russian','Хвост с latin words внутри, достаточно длинный текст'),('georgian','ქართული ტექსტი საკმარისად გრძელი ❤️'),('hungerian','Ez egy elég hosszú magyar szöveg vége')]
    for lang,cta in cases:
        body=json.dumps({'lang':lang,'cta':cta}).encode()
        r=urllib.request.Request(B+'/webhook/'+p,data=body,method='POST',headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(r,timeout=60) as f: out.append((lang,cta,json.loads(f.read().decode())))
finally: _rm(wf['id'])
C=collections.Counter(); seeds=set(); bad=0
for lang,cta,o in out:
    s=o['sel']; m=o['m']; C[(s['cta_method'])]+=1; seeds.add(s['cta_seed_text'])
    if 'Да»' in s['cta_seed_text'] or (s['cta_method']==4 and s['cta_kw_need']): bad+=1
    print(lang,'M',s['cta_method'],'kw',s['cta_kw_need'],s['cta_kw_source'],s['cta_kw_case'],s['cta_kw_quotes'],'emo',s['cta_emoji1'],'| measure ok:',m.get('ok'),'src',m.get('cta_source'),'cta=',repr(m.get('cta'))[:90],'| post_breaks',m.get('post_breaks'))
print('методы',dict(C),'разных сидов',len(seeds),'bad',bad,'вызовов',len(out))
