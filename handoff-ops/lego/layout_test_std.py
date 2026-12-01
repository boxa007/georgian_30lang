"""Тест вёрстки LEGO · layout [std] (правило проекта: в тексте только <p>, без <br>, лимит переносов).
Гонит модуль через тест-обвязку на образце с длинными частями и печатает ИТОГ."""
import sys,json,urllib.request; sys.path.insert(0,'/home/user/ops')
from n8n import B
def run(story,lang='russian'):
    inp={'story':story,'cta':None,'lang':lang,'part4_url':'https://example.com/p4','part13_url':'https://example.com/p13'}
    r=urllib.request.Request(B+'/webhook/lego-std-test-layout',data=json.dumps({'input':inp}).encode(),headers={'Content-Type':'application/json'},method='POST')
    return json.loads(urllib.request.urlopen(r,timeout=100).read())
L=lambda n:'\n'.join('Строка %d.'%i for i in range(n))
story={'headline':'Заголовок истории для теста вёрстки','part1':L(40)+'\n\n'+L(5),'part2':L(150),'part3':L(30),'part4':L(20),
  'cta_part1':'Продолжение — в первом комментарии. 👇','cta_part2':'Спасибо! 👇','part2_label':'ЧАСТЬ 2','part3_label':'ЧАСТЬ 3','part4_label':'ЧАСТЬ 4'}
x=run(story); bad=list(x['meta'].get('layout_issues') or [])
if '<br' in x['blog_body'].lower() or '<br' in x['blog4_text'].lower(): bad.append('<br> в тексте')
print('post',x['meta']['post_breaks'],'comment',x['meta']['comment_breaks'],'<p> в blog_body',x['blog_body'].count('<p>'))
print('ИТОГ:','ВСЁ ЧИСТО' if not bad else 'ОШИБОК %d: %s'%(len(bad),bad)); sys.exit(1 if bad else 0)
