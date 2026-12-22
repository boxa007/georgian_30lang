import json,copy,uuid,sys
sys.path.insert(0,'/home/user/ops')
w=json.load(open('/tmp/wf_kS8_live.json'))
N={n['name']:n for n in w['nodes']}; C=w['connections']
OLD='KoJrdxJCTtpon81KY'; NEW='zanTWNqB3Poz44qdY'
def link(*t): return [{'node':x,'type':'main','index':0} for x in t]
def add(name,base,pos,params,**kw):
    n=copy.deepcopy(N[base]); n['name']=name; n['id']=str(uuid.uuid4()); n['position']=pos; n['parameters']=params
    for k in('onError','executeOnce','webhookId'): n.pop(k,None)
    n.update(kw); w['nodes'].append(n); N[name]=n
# stage 1: scraper_one by default, old actor if the start fails
s=N['Facebook Posts Scraper1']; oldp=copy.deepcopy(s['parameters'])
s['parameters']['url']='https://api.apify.com/v2/acts/scraper_one~facebook-posts-scraper/runs'
s['parameters']['jsonBody']='={{ JSON.stringify({ pageUrls: [$json.url], onlyPostsNewerThan: $(\'Edit Fields2\').item.json.from, onlyPostsOlderThan: $(\'Edit Fields2\').item.json.to, resultsLimit: Number($(\'Edit Fields2\').item.json.limit) }) }}'
fb=copy.deepcopy(oldp); fb['jsonBody']=fb['jsonBody'].replace("{{ $json.url }}","{{ $('Loop Over Items1').item.json.url }}")
p=s['position']
add('Запуск не удался: старый актор','Facebook Posts Scraper1',[p[0],p[1]+220],fb,onError='continueErrorOutput')
C['Facebook Posts Scraper1']['main']=[link('BR Update donor task_id'),link('Запуск не удался: старый актор')]
C['Запуск не удался: старый актор']={'main':[link('BR Update donor task_id'),link('BR Reset donor')]}
# stage 2: always one item from dataset
g=N['GFR']['parameters']; g.setdefault('options',{})['response']={'response':{'fullResponse':True,'responseFormat':'json'}}
sv=N['Select Viral']['parameters']
js=sv['jsCode']
a='const all = $input.all().map(i => i.json);'
assert a in js
js=js.replace(a,'''// GFR отдаёт {body:[...]} (чтобы пустой датасет не останавливал цикл).
const raw = $input.all().flatMap(i => Array.isArray(i.json.body) ? i.json.body : [i.json]);
// Приводим формат scraper_one к формату apify/facebook-posts-scraper.
const all = raw.map(p => {
  if (!p || (p.postText === undefined && p.reactionsCount === undefined)) return p;
  const at = Array.isArray(p.attachments) ? p.attachments : [];
  const video = at.some(a => /video|reel/i.test(a.type || '')) || /\\/(reel|videos)\\//.test(p.url || '');
  const photo = at.find(a => a.type === 'photo') || at[0] || {};
  return {
    postId: p.postId, url: p.url, text: p.postText || '',
    likes: Number(p.reactionsCount) || 0, comments: Number(p.commentsCount) || 0, shares: Number(p.sharesCount) || 0,
    time: p.timestamp ? new Date(Number(p.timestamp)).toISOString() : '',
    facebookUrl: p.inputUrl || p.pageUrl || '',
    media: [{ photo_image: { uri: photo.thumbnail || photo.url || '' } }],
    isVideo: video, error: p.error,
  };
});''')
sv['jsCode']=js
q=N['Select Viral']['position']
cond="={{ (() => { const run = (($('Apify: запуск').first().json) || {}).data || {}; return $json.__no_posts === true && run.actId === '%s' && !['RUNNING','READY'].includes(run.status); })() }}"%NEW
ifn=copy.deepcopy(N['Есть что писать?']['parameters'])
ifn['conditions']['conditions']=[{'id':str(uuid.uuid4()),'leftValue':cond,'rightValue':'','operator':{'type':'boolean','operation':'true','singleValue':True}}]
add('Нужен повтор старым?','Есть что писать?',[q[0]+110,q[1]+260],ifn)
add('BR Лимит повтора','BR Get from_to',[q[0]+300,q[1]+260],copy.deepcopy(N['BR Get from_to']['parameters']),executeOnce=True)
rp=copy.deepcopy(oldp)
rp['jsonBody']="={{ (() => { const d = $('Loop Over Items3').first().json; const [from, to] = String(d['Период']).split(' - '); return JSON.stringify({ captionText: false, onlyPostsNewerThan: from, onlyPostsOlderThan: to, resultsLimit: Number($('BR Лимит повтора').first().json.results[0].limit), startUrls: [{ url: d.url }] }); })() }}"
add('Повтор: старый актор','Facebook Posts Scraper1',[q[0]+500,q[1]+260],rp,onError='continueErrorOutput',executeOnce=True)
up=copy.deepcopy(N['BR Цена прогона']['parameters'])
up['jsonBody']="={{ (() => { const run = (($('Apify: запуск').first().json) || {}).data || {}; const c = Number((run.usageTotalUsd || 0).toFixed(4)); return JSON.stringify({ task_id: $json.data.defaultDatasetId, posts: 'id_ready', price: c, status_scrape: 'повтор старым актором: scraper_one без постов ' + $now.format('yyyy-MM-dd') + ' · $' + c }); })() }}"
add('BR Повтор записать','BR Цена прогона',[q[0]+700,q[1]+260],up,onError='continueRegularOutput',executeOnce=True)
C['Select Viral']['main']=[link('Нужен повтор старым?')]
C['Нужен повтор старым?']={'main':[link('BR Лимит повтора'),link('Edit Fields5')]}
C['BR Лимит повтора']={'main':[link('Повтор: старый актор')]}
C['Повтор: старый актор']={'main':[link('BR Повтор записать'),link('Edit Fields5')]}
C['BR Повтор записать']={'main':[link('Wait5')]}
# price = sum of both runs; mark old actor in status
extra="((String($('Loop Over Items3').first().json.status_scrape || '').startsWith('повтор')) ? Number($('Loop Over Items3').first().json.price) || 0 : 0)"
pr=N['BR Цена прогона']['parameters']; a="{ price: Number(run.usageTotalUsd.toFixed(4)) }"; assert a in pr['jsonBody']
pr['jsonBody']=pr['jsonBody'].replace(a,"{ price: Number((run.usageTotalUsd + %s).toFixed(4)) }"%extra)
u=N['BR Update donor posts_found']['parameters']; a="Number(run.usageTotalUsd.toFixed(4))"; assert a in u['jsonBody']
u['jsonBody']=u['jsonBody'].replace(a,"Number((run.usageTotalUsd + %s).toFixed(4))"%extra)
a="body.status_scrape = (body.status_scrape + ' · $' + price)"; assert a in u['jsonBody']
u['jsonBody']=u['jsonBody'].replace(a,"body.status_scrape = (body.status_scrape + (run.actId === '%s' ? ' · старый актор' : '') + ' · $' + price)"%OLD)
json.dump(w,open('/tmp/fb/wf_new.json','w'),ensure_ascii=False)
# local check of the two code nodes on the real scraper_one dataset (no Apify calls)
open('/tmp/fb/t.js','w').write('''
const fs=require('fs');
const w=JSON.parse(fs.readFileSync('/tmp/fb/wf_new.json'));
const code=n=>w.nodes.find(x=>x.name===n).parameters.jsCode;
const items=JSON.parse(fs.readFileSync('/tmp/claude-0/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88/scratchpad/scraper_one_sample.json'));
for (const body of [items, []]) {
  const inp=[{json:{body}}];
  const sel=new Function('$input','$',code('Select Viral'))({all:()=>inp},null);
  const $=()=>({all:()=>sel});
  const pk=new Function('$input','$','$now',code('Собрать пакет'))(null,$,{toISO:()=>'now'});
  const rows=pk.flatMap(i=>i.json.items);
  console.log('in',body.length,'rows',rows.length,'no_posts',!!sel[0].json.__no_posts);
  if(rows.length){const r={...rows[0]}; r.text=r.text.slice(0,60); r.image=r.image.slice(0,60); r.image_fb=r.image_fb.slice(0,30); console.log(r); console.log(rows.map(r=>r.status+':'+r.likes+':'+r.comment))}
}
''')
