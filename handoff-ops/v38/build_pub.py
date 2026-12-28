"""LEGO 3.8: модуль «части 5+», копия воркера std с выбором картинки, режимы lego-3.8-da / -disc в реестре (dry)."""
import json,sys,uuid,copy
sys.path.insert(0,'/home/user/ops')
from n8n import req
from pgq import pg
D='/home/user/ops/v38/'; ids=json.load(open(D+'ids.json'))
def save(): json.dump(ids,open(D+'ids.json','w'))
def upsert(key,wf):
    if ids.get(key): req('PUT','/api/v1/workflows/'+ids[key],wf)
    else: ids[key]=req('POST','/api/v1/workflows',wf)['id']; save()
    try: req('POST',f"/api/v1/workflows/{ids[key]}/activate",{})
    except Exception as e: print('activate',key,str(e)[:200])
JS=r'''const j=$input.first().json; const s=j.story||{}; const extra=(s.extra_parts||[]).filter(t=>String(t||'').trim());
if(!extra.length) return [{json:{ok:true,extra:0}}];
const dry=j.dry_run!==false; const site=j.site||{}; const base=String(site.Name||'').replace(/\/+$/,'');
const esc=t=>String(t||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
const html=t=>String(t).split(/\n+/).map(x=>x.trim()).filter(Boolean).map(x=>'<p>'+esc(x)+'</p>').join('\n');
const label=k=>{const l=String(s.part4_label||'PART 4'); return /4/.test(l)?l.replace('4',String(k)):l+' '+k;};
const button=url=>'<div style="text-align:center;margin:36px 0;"><a href="'+url+'" style="display:inline-block;padding:18px 34px;border-radius:999px;background:#ff2020;color:#ffffff;font-size:19px;font-weight:800;text-decoration:none;">'+esc(s.next_button||'→')+'</a></div>';
const pages=extra.map((t,i)=>({k:5+i,title:label(5+i)+' — '+s.headline,body:'<h2>'+esc(label(5+i))+'</h2>\n'+html(t)}));
if(dry) return [{json:{ok:true,extra:pages.length,mode:'plan',pages:pages.map(p=>({k:p.k,title:p.title,chars:p.body.length}))}}];
const headers={Authorization:site.Token,'Content-Type':'application/json','User-Agent':'n8n-lego/3.8'};
const call=(method,url,body)=>this.helpers.httpRequest({method,url,headers,body,json:true,timeout:90000});
const img=j.image?'<img src="'+j.image+'">\n':''; const cat=site.cat_id?{categories:[Number(site.cat_id)]}:{};
let next=''; const urls=[];
for(let i=pages.length-1;i>=0;i--){ const p=pages[i];
  const r=await call('POST',base+'/wp-json/wp/v2/posts',{title:p.title,content:img+p.body+(next?'\n'+button(next):''),status:'publish',...cat});
  next=r.link||(r.guid&&r.guid.rendered)||''; if(!next) return [{json:{ok:false,error:'часть '+p.k+' не опубликовалась'}}]; urls.unshift(next); }
// кнопка «дальше» в конец части 4
const url4=String(j.part4_url||''); let id=(url4.match(/[?&]p=(\d+)/)||[])[1];
if(!id){ const slug=url4.split('?')[0].replace(/\/+$/,'').split('/').pop(); const f=await call('GET',base+'/wp-json/wp/v2/posts?slug='+encodeURIComponent(decodeURIComponent(slug))); id=f&&f[0]&&f[0].id; }
if(!id) return [{json:{ok:false,error:'не найдена опубликованная часть 4: '+url4,urls}}];
const cur=await call('GET',base+'/wp-json/wp/v2/posts/'+id+'?context=edit'); const raw=(cur.content&&(cur.content.raw||cur.content.rendered))||'';
if(!raw.includes(urls[0])) await call('POST',base+'/wp-json/wp/v2/posts/'+id,{content:raw+'\n'+button(urls[0])});
return [{json:{ok:true,extra:pages.length,mode:'live',urls}}];'''
nodes=[{'id':str(uuid.uuid4()),'name':'Start','type':'n8n-nodes-base.executeWorkflowTrigger','typeVersion':1.1,'position':[0,0],'parameters':{'inputSource':'passthrough'}},
 {'id':str(uuid.uuid4()),'name':'Строка','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'position':[220,0],'onError':'continueRegularOutput','parameters':{'url':'=https://kuts.air2.top:8443/api/database/rows/table/{{ $json.table_id }}/{{ $json.row_id }}/?user_field_names=true','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':60000}},'credentials':{'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}},
 {'id':str(uuid.uuid4()),'name':'Вход','type':'n8n-nodes-base.code','typeVersion':2,'position':[440,0],'parameters':{'jsCode':"const s=$('Start').first().json; return [{json:{...s, part4_url:String($input.first().json['blog_url-4']||'')}}];"}},
 {'id':str(uuid.uuid4()),'name':'Части 5+','type':'n8n-nodes-base.code','typeVersion':2,'position':[660,0],'parameters':{'jsCode':JS}}]
names=[n['name'] for n in nodes]
upsert('extra',{'name':'LEGO 3.8 · publish части 5+','nodes':nodes,'connections':{a:{'main':[[{'node':b,'type':'main','index':0}]]} for a,b in zip(names,names[1:])},'settings':{'executionOrder':'v1'}})
# копия воркера
w=req('GET','/api/v1/workflows/EXQzjSCVctAmS8ZU'); ns=copy.deepcopy(w['nodes']); N={n['name']:n for n in ns}; con=copy.deepcopy(w['connections'])
A=N['In']['parameters']['assignments']['assignments']
for k in('image_module','image_ratio'): A.append({'id':str(uuid.uuid4()),'name':k,'value':"={{ String($json.%s||'') }}"%k,'type':'string'})
C=next(a for a in N['Job']['parameters']['assignments']['assignments'] if a['name']=='cfg')
C['value']="={{ Object.assign({}, $json, $('In').first().json.image_module ? { image_module: $('In').first().json.image_module } : {}, $('In').first().json.image_ratio ? { image_ratio: $('In').first().json.image_ratio } : {}) }}"
def assign(name,val,t='string'): return {'id':str(uuid.uuid4()),'name':name,'value':val,'type':t}
p=N['Dry run?']['position']
pre={'id':str(uuid.uuid4()),'name':'Extra input (3.8)','type':'n8n-nodes-base.set','typeVersion':N['PUBLISH input']['typeVersion'],'position':[p[0],p[1]-220],'parameters':{'assignments':{'assignments':[
  assign('story',"={{ $('PUBLISH input').first().json.story }}",'object'),assign('site',"={{ $('PUBLISH input').first().json.site }}",'object'),assign('image',"={{ $('PUBLISH input').first().json.image }}"),
  assign('table_id',"={{ $('In').first().json.table_id }}"),assign('row_id',"={{ $('In').first().json.row_id }}"),assign('dry_run',"={{ $('Job').first().json.publish !== 'live' }}",'boolean')]},'options':{}}}
ex={'id':str(uuid.uuid4()),'name':'Extra parts (3.8)','type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'position':[p[0]+220,p[1]-220],'onError':'continueRegularOutput','parameters':{'source':'database','workflowId':{'__rl':True,'value':ids['extra'],'mode':'id'},'workflowInputs':{'mappingMode':'defineBelow','value':{}},'mode':'once','options':{'waitForSubWorkflow':True}}}
ns+= [pre,ex]
assert [t['node'] for t in con['Publish OK?']['main'][0]]==['Dry run?']
con['Publish OK?']['main'][0]=[{'node':pre['name'],'type':'main','index':0}]
con[pre['name']]={'main':[[{'node':ex['name'],'type':'main','index':0}]]}; con[ex['name']]={'main':[[{'node':'Dry run?','type':'main','index':0}]]}
st={k:v for k,v in w['settings'].items() if k in('executionOrder','errorWorkflow','executionTimeout','timezone','callerPolicy')}
upsert('worker',{'name':'LEGO · worker [3.8 full article]','nodes':ns,'connections':con,'settings':st})
# режимы в реестре
for mode in('da','disc'):
    name=f'lego-3.8-{mode}'
    if pg(f"select 1 a from lego_pipelines where name='{name}'") and pg(f"select 1 a from lego_pipelines where name='{name}'")[0].get('a'):
        pg(f"update lego_pipelines set text_module_wf_id='{ids['text']}', worker_wf_id='{ids['worker']}' where name='{name}' returning 1 a"); continue
    cols=[r['column_name'] for r in pg("select column_name from information_schema.columns where table_name='lego_pipelines' and column_name not in('id','created_at') order by ordinal_position")]
    over={'name':f"'{name}'",'text_module_wf_id':f"'{ids['text']}'",'worker_wf_id':f"'{ids['worker']}'",'format':"'4parts'",'publish':"'dry'",
      'note':"'Full Article 3.8: статья с сайта по ссылке из комментария, 4–10 частей, Luna 6'",
      'required_fields':"""(select (required_fields::jsonb || '["URL"]'::jsonb)::text::%s from lego_pipelines where name='lego-3.6-%s')""",
      'api_filters':"api_filters || '&filter__URL__not_empty='"}
    typ=pg("select data_type t, udt_name u from information_schema.columns where table_name='lego_pipelines' and column_name='required_fields'")[0]
    over['required_fields']={'jsonb':"required_fields::jsonb || '[\"URL\"]'::jsonb",'json':"(required_fields::jsonb || '[\"URL\"]'::jsonb)::json",'ARRAY':"array_append(required_fields,'URL')"}.get(typ['t'],"required_fields")
    pg(f"insert into lego_pipelines({','.join(cols)}) select {','.join(over.get(c,c) for c in cols)} from lego_pipelines where name='lego-3.6-{mode}' returning name")
for r in pg("select name,publish,table_id,worker_wf_id,text_module_wf_id,required_fields::text rf from lego_pipelines where name like 'lego-3.8%'"): print(r)
print(ids)
