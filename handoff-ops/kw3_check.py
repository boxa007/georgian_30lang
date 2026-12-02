# Проверка хвостов из kw3_test_*.json: метод, слово в обоих хвостах, длина 10–60, эмодзи ≤4, письменность, «Да», запрещённые формулировки.
import sys,json,re,unicodedata
SCR={'russian':'cyr','ukrainian':'cyr','georgian':'geo','arabic':'ara'}
RX={'cyr':r'[Ѐ-ӿ]','geo':r'[Ⴀ-ჿ]','ara':r'[؀-ۿ]','lat':r'[A-Za-zÀ-ɏ]'}
EMO=re.compile(r'[\U0001F300-\U0001FAFF☀-➿⬀-⯿]')
QW=re.compile(r'[«„“”"\'「]\s*([^»“”"\'」„«]{2,30}?)\s*[»“”"\'」]')
FORB=re.compile(r'(?i)facebook.{0,40}(треб|show|показ|requir|wymag|vereist|megk|exige|requiere)|только после|прежде чем|чтобы (прочитать|узнать|получить) (финал|продолж|оконч)|before you (get|read)|in order to read|aby przeczyta|para (leer|ver) el final|um.{0,20}zu lesen|поставьте лайк')
def mix(t,want):
    tot=0;good=0
    for k,r in RX.items():
        n=len(re.findall(r,t)); tot+=n
        if k==want: good=n
    return 100*(tot-good)/tot if tot else 0
def words(t): return len([w for w in re.split(r'\s+',EMO.sub(' ',t)) if re.search(r'\w',w)])
def tails(o):
    post=o['text'].strip(); t1=post.split('\n\n')[-1]
    c=o['comment_text'].strip().split('\n\n'); t2=c[-2] if len(c)>=3 else ''
    return t1,t2
rows=[]
for f in sys.argv[1:]:
    for k,v in json.load(open(f)).items():
        o=v.get('out') or {}
        if 'text' not in o: print(k,v['lang'],'НЕТ РЕЗУЛЬТАТА',str(o)[:200]); continue
        t1,t2=tails(o); want=SCR.get(v['lang'],'lat'); m=v['m']
        q1=[x.strip() for x in QW.findall(t1)]; q2=[x.strip() for x in QW.findall(t2)]
        common=[x for x in q1 if x.lower() in [y.lower() for y in q2]]
        r=dict(en=o.get('sel_cta_kw_en'),case=o.get('sel_cta_kw_case'),qq=o.get('sel_cta_kw_quotes'),need=o.get('sel_cta_kw_need'),meth=o.get('sel_cta_method'),k=k,lang=v['lang'],m=m,w1=words(t1),w2=words(t2),e1=len(EMO.findall(t1)),e2=len(EMO.findall(t2)),mix1=round(mix(t1,want),1),mix2=round(mix(t2,want),1),
               kw=common,q1=q1,q2=q2,da=bool(re.search(r'[«„“"\']\s*(Да|Так|Yes|Tak|Sí|Igen|Ja|დიახ|نعم)\s*[»“”"\']',t1+t2)),forb=bool(FORB.search(t1+'\n'+t2)),t1=t1,t2=t2)
        rows.append(r)
for r in rows:
    ok_len=10<=r['w1']<=60 and 10<=r['w2']<=60; ok_e=r['e1']<=4 and r['e2']<=4
    print(f"{r['k']} {r['lang']:9} M{r['m']} (код: метод {r['meth']}, слово {r['en']!r}, регистр {r['case']}, кавычки {r['qq']}) слов {r['w1']}/{r['w2']} {'ok' if ok_len else 'ВНЕ'} эмодзи {r['e1']}/{r['e2']} {'ok' if ok_e else 'ВНЕ'} mix {r['mix1']}/{r['mix2']} слово-в-обоих {r['kw']} кавычки-пост {r['q1']} коммент {r['q2']} Да:{r['da']} запрет:{r['forb']}")
    print('   ПОСТ:',r['t1'].replace('\n',' / ')); print('   КОММ:',r['t2'])
