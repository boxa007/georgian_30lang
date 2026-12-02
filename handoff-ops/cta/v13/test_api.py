# API v2 tests against the TEMPORARY copy (webhook paths with -test- suffix). Test rows: post_key 'test/...'
import sys, json, time, urllib.request, urllib.parse, re
sys.path.insert(0, '/home/user/ops')
from n8n import B
from pgq import pg
D = '/home/user/ops/cta/v13/'
cfg = json.load(open(D + 'testcopy.json')); SUF = cfg['suffix']
ST = json.load(open(D + 'stories.json'))
POST = 'https://www.facebook.com/testpage/posts/1000'; PAGE = 'https://www.facebook.com/testpage'
def esc(s): return "'" + str(s).replace("'", "''") + "'" if s is not None else 'NULL'

def seed(key, lang, story, title, post, page):
    pg(f"""insert into cta_posts(post_key,url,site,lang,title,story,fb_post_url,fb_page_url) values ({esc(key)},{esc('https://'+key)},'test',{esc(lang)},{esc(title)},{esc(story)},{esc(post)},{esc(page)})
      on conflict (post_key) do update set lang=excluded.lang,title=excluded.title,story=excluded.story,fb_post_url=excluded.fb_post_url,fb_page_url=excluded.fb_page_url returning 1""")

def get(body, path='cta-get'):
    data = json.dumps(body).encode(); s = time.time()
    r = urllib.request.Request(B + '/webhook/' + path + SUF, data=data, method='POST', headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=90) as f:
        return json.loads(f.read().decode() or 'null'), round(time.time() - s, 2)

def hit(q):
    s = time.time()
    with urllib.request.urlopen(B + '/webhook/cta-hit' + SUF + '?' + q, timeout=30) as f: f.read()
    return round(time.time() - s, 2)

def v2req(key, hint='ru', post='', page=''):
    return {'v': 2, 'plugin': '1.3.0', 'url': 'https://' + key, 'site': 'test', 'title': 'x', 'text': '', 'ua': 'Mozilla/5.0 test', 'lang_hint': hint, 'fb_post': post, 'fb_page': page}

def v1req(key, lang='ru'):  # exact shape sent by plugin 1.2.0 JS
    return {'url': 'https://' + key, 'site': 'test', 'lang': lang, 'title': 'x', 'text': '', 'ua': 'Mozilla/5.0 test', 'nr': 3}

def cost(u): return (u or {}).get('in', 0) * 0.1e-6 + (u or {}).get('out', 0) * 0.5e-6
