"""LEGO 3.8 · source: статья для строки. Берёт из 122; иначе комментарий поста -> ссылка -> Keenable -> запись в 122."""
import json,sys,uuid,re
sys.path.insert(0,'/home/user/ops')
from n8n import req
BR='https://kuts.air2.top:8443/api/database'
TOKC={'httpHeaderAuth':{'id':'EUNPjcjLBFuPpWEF','name':'Baserow Token (62.169.31.82)'}}
KEEN={'httpHeaderAuth':{'id':'gYb1QIqsqYygZnWQ','name':'Keenable API'}}
w=next(x for x in json.load(open('/tmp/fb/active.json')) if x['id']=='kS8KYt4zwhQl8ZKx')
APIFY=[q for n in w['nodes'] if n['name']=='Facebook Posts Scraper1' for q in n['parameters']['queryParameters']['parameters'] if q['name']=='token'][0]['value']
nodes=[];con={};x=[0]
def add(name,typ,ver,params,cred=None,**kw):
    n={'id':str(uuid.uuid4()),'name':name,'type':'n8n-nodes-base.'+typ,'typeVersion':ver,'position':[x[0],0],'parameters':params};x[0]+=220
    if cred:n['credentials']=cred
    n.update(kw);nodes.append(n)
def link(a,b,out=0):
    m=con.setdefault(a,{'main':[]})['main']
    while len(m)<=out: m.append([])
    m[out].append({'node':b,'type':'main','index':0})
code=lambda n,js:add(n,'code',2,{'jsCode':js})
def iff(n,expr): add(n,'if',2.2,{'conditions':{'options':{'caseSensitive':True,'typeValidation':'loose','version':2},'combinator':'and','conditions':[{'id':str(uuid.uuid4()),'leftValue':expr,'rightValue':'','operator':{'type':'boolean','operation':'true','singleValue':True}}]},'options':{}})
def http(n,params,cred=None,auth=True,**kw):
    if cred and auth: params.update(authentication='genericCredentialType',genericAuthType='httpHeaderAuth')
    kw.setdefault('onError','continueRegularOutput'); add(n,'httpRequest',4.2,params,cred,**kw)
add('Start','executeWorkflowTrigger',1.1,{'inputSource':'passthrough'})
code('Вход','''const j=$input.first().json; const row=j.row||j.row_data||{};
const url=String(row['URL']||row['fb_post_url']||row['Url']||'').trim();
return [{json:{url, valid:/^https?:\\/\\/(www\\.|m\\.)?(facebook\\.com|fb\\.com)\\//i.test(url)}}];''')
iff('Ссылка на пост есть?','={{ $json.valid }}')
http('Искать в парсинге',{'url':'='+BR+'/rows/table/122/?user_field_names=true&size=5&filter__url__equal={{ encodeURIComponent($json.url) }}','options':{'timeout':90000}},TOKC,retryOnFail=True)
code('Что в парсинге','''const res=($input.first().json.results)||[]; const has=res.find(r=>String(r.article_text||'').trim().length>500);
return [{json:{url:$('Вход').first().json.url, id122: (has||res[0]||{}).id||null, ready:!!has, article_text: has?has.article_text:'', web_url: has?String(has.web_url||''):''}}];''')
iff('Текст уже есть?','={{ $json.ready }}')
http('Комментарии поста',{'method':'POST','url':'https://api.apify.com/v2/acts/thedoor~facebook-comment-scraper/run-sync-get-dataset-items','sendQuery':True,
  'queryParameters':{'parameters':[{'name':'token','value':APIFY},{'name':'timeout','value':'240'},{'name':'maxItems','value':'30'}]},'sendBody':True,'specifyBody':'json',
  'jsonBody':"={{ JSON.stringify({ postUrls:[$json.url], targetComments:10, maxResultsPerRun:30, includeReplies:true, maxReplies:5, includeReactions:false }) }}",
  'options':{'timeout':270000}},alwaysOutputData=True)
code('Найти ссылку','''const items=$input.all().map(i=>i.json); const LINK=/https?:\\/\\/[^\\s"<>)\\]]+/g;
const bad=/(facebook\\.com|fb\\.com|fb\\.me|fb\\.watch|instagram\\.com|youtube\\.com|youtu\\.be|tiktok\\.com|wa\\.me|t\\.me)/i;
const pick=c=>[c.shared_link, ...(String(c.text||'').match(LINK)||[])].filter(l=>l&&!bad.test(l)).map(l=>String(l).replace(/[.,;!…]+$/,''));
let err=items.find(i=>i.error); const all=items.flatMap(c=>pick(c).map(l=>({l,len:String(c.text||'').length,t:c.timestamp||0})));
if(!all.length) return [{json:{ok:false, error: err? ('комментарии не получены: '+String((err.error&&err.error.message)||err.error).slice(0,120)) : (items.filter(i=>i.id).length? 'в комментариях поста нет ссылки на сайт' : 'комментарии поста не получены')}}];
all.sort((a,b)=>a.t-b.t);
return [{json:{ok:true, web_url:all[0].l, comments:items.filter(i=>i.id).length}}];''')
iff('Ссылка на сайт есть?','={{ $json.ok }}')
code('Страницы',r'''// обычный бесплатный запрос: конечный адрес и ссылки на следующие страницы той же статьи
const u=$json.web_url; const UA={'User-Agent':'Mozilla/5.0 (compatible; article-fetch/1.0)'};
const strip=h=>h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/gi,'');
const paras=h=>[...strip(h).matchAll(/<p[^>]*>([\s\S]*?)<\/p>/gi)].map(m=>m[1].replace(/<[^>]+>/g,'').replace(/&nbsp;/g,' ').replace(/&amp;/g,'&').replace(/&quot;|&#8220;|&#8221;/g,'"').replace(/&#8217;|&#039;/g,"'").trim()).filter(t=>t.length>1).join('\n\n');
const get=async url=>{ try{ const r=await this.helpers.httpRequest({url:encodeURI(decodeURI(url)),headers:UA,timeout:30000,returnFullResponse:true,ignoreHttpStatusErrors:true});
  return {status:r.statusCode, html:typeof r.body==='string'?r.body:''}; }catch(e){ return {status:0,html:''}; } };
const first=await get(u); const pages=[{url:u,plain:paras(first.html)}];
const [base,query]=u.split('?'); const root=base.replace(/\/+$/,'');
const hrefs=[...first.html.matchAll(/href=["']([^"'#]+)["']/gi)].map(m=>m[1].replace(/&amp;/g,'&'));
const esc=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
let nums=new Set();
for(const h of hrefs){ let m=h.match(new RegExp(esc(root.replace(/^https?:\/\/(www\.)?/,''))+'/(\\d{1,2})/?$')); if(!m&&query) m=h.match(new RegExp('[?&]'+esc(query)+'.*?&page=(\\d{1,2})')); if(m&&+m[1]>1&&+m[1]<=10) nums.add(+m[1]); }
if(nums.size){ const max=Math.max(...nums); for(let p=2;p<=max;p++){ const pu=query? base+'?'+query+'&page='+p : root+'/'+p+'/'; const r=await get(pu); pages.push({url:pu,plain:paras(r.html)}); } }
return [{json:{web_url:u, pages, urls:pages.map(p=>p.url)}}];''')
http('Keenable',{'method':'POST','url':'https://api.keenable.ai/v1/fetch','sendHeaders':True,'headerParameters':{'parameters':[{'name':'User-Agent','value':'article-fetch/1.0'}]},
  'sendBody':True,'specifyBody':'json','jsonBody':'={{ JSON.stringify({ urls: $json.urls.slice(0,10), content: { max_chars: 300000 } }) }}','options':{'timeout':120000}},KEEN)
code('Собрать текст',r'''const P=$('Страницы').first().json; const res=($input.first().json.results)||[];
const clean=md=>String(md||'').replace(/!\[[^\]]*\]\([^)]*\)/g,'').replace(/\[\s*\]\([^)]*\)/g,'').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1')
  .split('\n').filter(l=>!/^\s*(https?:\/\/|#{1,6}\s*(related|you may|read more))/i.test(l)).join('\n').replace(/\n{3,}/g,'\n\n').trim();
const parts=[]; const seen=new Set(); let keen=0; const how=[];
P.pages.forEach((pg,i)=>{ const r=res.find(x=>x.url===pg.url)||res[i]; let t=''; if(r&&r.status==='ok'){ t=clean(r.content); keen++; how.push('keenable'); }
  if(t.length<300){ t=pg.plain||''; how.push('plain'); }
  const key=t.replace(/\s+/g,' ').slice(200,600); if(t&&!seen.has(key)){ seen.add(key); parts.push(t); } });
const text=parts.join('\n\n').slice(0,200000);
if(text.length<1500) return [{json:{ok:false,error:'сайт не прочитан ('+text.length+' знаков): '+P.web_url}}];
return [{json:{ok:true, article_text:text, web_url:P.web_url, pages:parts.length, keen_pages:keen, how:how.join(',')}}];''')
iff('Сохранить?',"={{ $json.ok && !!$('Что в парсинге').first().json.id122 }}")
http('Записать в парсинг',{'method':'PATCH','url':"="+BR+"/rows/table/122/{{ $('Что в парсинге').first().json.id122 }}/?user_field_names=true",'sendBody':True,'specifyBody':'json',
  'jsonBody':'={{ JSON.stringify({ web_url: $json.web_url, article_text: $json.article_text }) }}','options':{'timeout':90000}},TOKC)
code('Out',r'''const ex=n=>{try{return $(n).isExecuted}catch(e){return false}}; const g=n=>$(n).first().json;
if(!g('Вход').valid) return [{json:{ok:false,no_link:true,error:'в строке нет ссылки на пост (колонка URL)'}}];
if(ex('Что в парсинге') && g('Что в парсинге').ready){ const c=g('Что в парсинге'); return [{json:{ok:true,source:'table122',article_text:c.article_text,web_url:c.web_url}}]; }
if(ex('Найти ссылку') && !g('Найти ссылку').ok) return [{json:{ok:false,no_link:true,error:g('Найти ссылку').error}}];
const s=g('Собрать текст'); if(!s.ok) return [{json:{ok:false,error:s.error}}];
return [{json:{ok:true,source:'site',article_text:s.article_text,web_url:s.web_url,pages:s.pages,keen_pages:s.keen_pages,how:s.how,saved:!!(g('Что в парсинге')||{}).id122,comments:g('Найти ссылку').comments}}];''')
link('Start','Вход');link('Вход','Ссылка на пост есть?');link('Ссылка на пост есть?','Искать в парсинге');link('Ссылка на пост есть?','Out',1)
link('Искать в парсинге','Что в парсинге');link('Что в парсинге','Текст уже есть?');link('Текст уже есть?','Out');link('Текст уже есть?','Комментарии поста',1)
link('Комментарии поста','Найти ссылку');link('Найти ссылку','Ссылка на сайт есть?');link('Ссылка на сайт есть?','Страницы');link('Ссылка на сайт есть?','Out',1)
link('Страницы','Keenable');link('Keenable','Собрать текст');link('Собрать текст','Сохранить?');link('Сохранить?','Записать в парсинг');link('Сохранить?','Out',1);link('Записать в парсинг','Out')
wf={'name':'LEGO 3.8 · source [full article]','nodes':nodes,'connections':con,'settings':{'executionOrder':'v1'}}
try: ids=json.load(open('/home/user/ops/v38/ids.json'))
except Exception: ids={}
if ids.get('source'):
    req('PUT','/api/v1/workflows/'+ids['source'],wf); wid=ids['source']
else:
    wid=req('POST','/api/v1/workflows',wf)['id']; ids['source']=wid; json.dump(ids,open('/home/user/ops/v38/ids.json','w'))
try: req('POST',f'/api/v1/workflows/{wid}/activate',{})
except Exception as e: print('activate',str(e)[:200])
print('source',wid)
