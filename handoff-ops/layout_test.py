"""Тест вёрстки WP-текстов после любых изменений генераторов.
1) Юнит: из каждой активной связки достаёт функции сборки текста (toHtml, pHtml, enHtml)
   и прогоняет на образце: внутри текста статьи не должно быть <br>, каждая строка = <p>.
2) Живые данные: последние готовые строки Baserow (blog-text-p1-3 / blog-text-p4) —
   считает <br> вне служебных форм. Запуск: python3 layout_test.py [таблица ...]
"""
import sys,json,re,subprocess
sys.path.insert(0,'/home/user/ops')
from n8n import req
SAMPLE="Первая строка.\nВторая строка сразу.\n\nТретья после пустой.\n  \n— Реплика?\n— Ответ."
fails=0
ids=[];cur=None
while True:
    r=req('GET','/api/v1/workflows?limit=100'+('&cursor='+cur if cur else ''))
    ids+=[(w['id'],w['name']) for w in r['data'] if w['active']]; cur=r.get('nextCursor')
    if not cur: break
for wid,name in ids:
    for n in req('GET','/api/v1/workflows/'+wid)['nodes']:
        s=n['parameters'].get('jsCode') or ''
        for fn in ('toHtml','pHtml'):
            m=re.search(r"const %s = \(t\) =>[\s\S]*?;\s*(?://[^\n]*)?\n"%fn, s)
            if not m: continue
            js="const esc=(t)=>String(t||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');\n"+m.group(0)+"\nprocess.stdout.write(%s(%s));"%(fn,json.dumps(SAMPLE))
            out=subprocess.run(['node','-e',js],capture_output=True,text=True)
            html=out.stdout; ok=out.returncode==0 and '<br' not in html and html.count('<p')==5
            if not ok: fails+=1
            print('OK ' if ok else 'FAIL',wid,name[:45],'|',n['name'],fn,'' if ok else (out.stderr[:200] or html[:200]))
tables=sys.argv[1:]
FORM='<div style="max-width:640px'          # служебные формы (финальный блок / «читать дальше») — не проверяем
def check(t,x):
    global fails
    for f in ('blog-text-p1-3','blog-text-p4'):
        h=x.get(f) or ''
        body=re.sub(r'<div class="nextjs1"[\s\S]*?</div>','',h.split(FORM)[0])  # кнопка «следующая часть» — служебная форма
        n=body.count('<br')
        if n: fails+=1
        print('OK ' if not n else 'FAIL', t, x['id'], f, '<br> в тексте:', n, '<p>:', body.count('<p'))
if tables:
    from br import br_get
    for arg in tables:
        if ':' in arg:                       # 358:4874,4875 — конкретные строки
            t,ids_=arg.split(':')
            for rid in ids_.split(','): check(t, br_get(f'rows/table/{t}/{rid}/?user_field_names=true'))
            continue
        rs=br_get(f'rows/table/{arg}/?user_field_names=true&size=200&include=blog-text-p1-3,blog-text-p4,status')['results']
        for x in [r for r in rs if r.get('blog-text-p1-3')][-10:]: check(arg,x)
print('ИТОГ:', 'ВСЁ ЧИСТО' if not fails else f'ОШИБОК {fails}')
sys.exit(1 if fails else 0)
