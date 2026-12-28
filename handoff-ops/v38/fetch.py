"""Full Article 3.8, шаги 1-2: ссылка из комментария поста -> текст статьи с сайта (проверка локально)."""
import sys,json,re,time,html,urllib.request,urllib.parse,collections
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/costs')
from brmany import many
w=next(x for x in json.load(open('/tmp/fb/active.json')) if x['id']=='kS8KYt4zwhQl8ZKx')
TOK=[q['value'] for n in w['nodes'] if n['name']=='Facebook Posts Scraper1' for q in n['parameters']['queryParameters']['parameters'] if q['name']=='token'][0].lstrip('=')
def apify(actor,inp,maxitems):
    u=f'https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?maxItems={maxitems}&timeout=240&token={TOK}'
    return json.loads(urllib.request.urlopen(urllib.request.Request(u,data=json.dumps(inp).encode(),method='POST',headers={'Content-Type':'application/json'}),timeout=280).read())
urls=[]
for t in (984,961,974,355,959):
    b=many([{'m':'GET','path':f'rows/table/{t}/?user_field_names=true&size=200'}])[0]['b']
    got=[r['URL'] for r in b.get('results',[]) if 'facebook.com' in str(r.get('URL') or '')]
    urls+=got[-2:]
urls=urls[:10]; print('posts',len(urls))
items=apify('thedoor~facebook-comment-scraper',{'postUrls':urls,'targetComments':3,'maxResultsPerRun':40,'includeReplies':True,'maxReplies':3,'includeReactions':False},40)
json.dump(items,open('v38/comments.json','w'),ensure_ascii=False)
LINK=re.compile(r'https?://[^\s"<>\)\]]+')
bypost=collections.defaultdict(list)
for c in items: bypost[c.get('post_url')].append(c)
found={}
for p in urls:
    cs=bypost.get(p,[])
    cand=[c.get('shared_link') for c in cs]+[m for c in cs for m in LINK.findall(c.get('text') or '')]
    cand=[c for c in cand if c and not re.search(r'facebook\.com|fb\.com|fb\.me|instagram\.com',c)]
    found[p]=cand[0].rstrip('.,') if cand else None
    print(len(cs),'comments ->',found[p])
json.dump(found,open('v38/links.json','w'))
