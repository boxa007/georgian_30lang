from test_api import *
import time
R={}
def show(name,r,t): R[name]={'t':t,'r':r}; print(name,'t=',t,json.dumps({k:r.get(k) for k in ['ok','v','mode','lang','src','set_id','nr','title','fb_post_url','fb_page_url']},ensure_ascii=False)[:400],'| comments',len(r.get('comments') or []),'| keys',sorted(r.keys()))
# a) v1 (plugin 1.2.0 request shape)
r,t=get(v1req('test/ru-comments','ru')); show('v1 comments',r,t)
r,t=get(v1req('test/hu-page','ru')); show('v1 page (hu article, site ru)',r,t)
pg("delete from cta_posts where post_key='test/v1-nolinks'")
r,t=get({**v1req('test/v1-nolinks','ru'),'text':ST['ru'][1]['story'],'title':ST['ru'][1]['title']}); show('v1 no links in DB (legacy)',r,t)
# b) language unknown -> detected from story
seed('test/null-page',None,ST['uk'][0]['story'],ST['uk'][0]['title'],None,PAGE)
r,t=get(v2req('test/null-page','ru','',PAGE)); show('v2 lang NULL (uk story), hint ru',r,t)
print('   cta_posts.lang now:',pg("select lang from cta_posts where post_key='test/null-page'"))
# c) mode none / links from request
pg("delete from cta_posts where post_key in ('test/none','test/reqpost')")
r,t=get(v2req('test/none','ru','','')); show('v2 no links',r,t)
r,t=get({**v2req('test/reqpost','ru',POST,PAGE),'text':ST['pl'][1]['story'],'title':ST['pl'][1]['title']}); show('v2 links only in WP request (pl story)',r,t)
print('   cta_posts:',pg("select lang,fb_post_url,fb_page_url from cta_posts where post_key='test/reqpost'"))
# e) uniqueness: another ru page article
seed('test/ru-page2','ru',ST['ru'][1]['story'],ST['ru'][1]['title'],None,PAGE)
r,t=get(v2req('test/ru-page2','ru','',PAGE)); show('v2 ru page article #2',r,t)
print('   #1:',pg("select title from cta_texts where post_key='test/ru-page'")[0]['title'],'| #2:',r['title'])
# d) hits
print('hit page click', hit('e=click&u='+urllib.parse.quote('https://test/hu-page')+'&v=0&l=hu&s=test&p=0&c=0&m=page&x=2'))
sid=pg("select id from cta_pool where post_key='test/ka-comments' and issued_at is null order by id limit 1")[0]['id']
print('hit copy', hit(f'e=copy&u=https%3A%2F%2Ftest%2Fka-comments&v=0&l=ka&s=test&p=1&c=0&m=comments&x=2'))
print('hit click set', sid, hit(f'e=click&u=https%3A%2F%2Ftest%2Fka-comments&v=0&l=ka&s=test&p=1&c={sid}&m=comments&x=2'))
time.sleep(25)
print('   issued:',pg(f"select issued_at is not null as issued from cta_pool where id={sid}"))
print('   pools:',pg("select post_key,count(*) n from cta_pool where post_key like 'test/%' group by 1 order by 1"))
print('   page refill_at:',pg("select post_key,refill_at from cta_posts where post_key like 'test/%page%'"))
print('   events:',pg("select event,mode,api_v,lang,count(*) n from cta_events where post_key like 'test/%' group by 1,2,3,4 order by 1,2"))
json.dump(R,open(D+'run2.json','w'),ensure_ascii=False,indent=1)
