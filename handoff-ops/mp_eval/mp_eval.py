"""Оценка текстов Луны 6 V2 по критериям из разбора ChatGPT (код, без моделей-судей).
Использование: python3 mp_eval.py run <метка> <id_строк через запятую>   — прогнать модуль (без публикации) и оценить
               python3 mp_eval.py rows <файл.json> ...                    — оценить уже готовые story-файлы"""
import os,sys,json,re,time,threading,urllib.request
S='/tmp/claude-0/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88/scratchpad/'
SRC={x['row']['id']:x['row'] for x in json.load(open('/home/user/ops/src_rows.json'))}
SHABLON=re.compile(r'побледн|замер(?:ла|ли|л)?\b|перестал[аи]? улыба|дрогнул|дрожал[аи]? рук|резко|отодвинул[аи]? стул|перехватило дыхани|кровь отлила|лицо.{0,15}(?:изменилось|окаменело)|окаменел',re.I)
def sents(t): return [s.strip().lower() for s in re.split(r'(?<=[.!?…])\s+|\n+',t) if len(s.strip())>25]
def words(t): return re.findall(r'[а-яёa-z]{5,}',t.lower())
def metrics(story,src_text=None):
    m={}; p=[story['part%d'%i] for i in (1,2,3,4)]
    m['len']=[len(x) for x in p]; m['title_len']=len(story['headline'])
    m['shablon_title']=len(SHABLON.findall(story['headline']))
    m['shablon_parts']=[len(SHABLON.findall(x)) for x in p]
    # повтор: пересечение предложений между соседними частями + конец ч.N vs начало ч.N+1
    rep=[]
    for i in range(3):
        a=set(sents(p[i])); b=set(sents(p[i+1])); rep.append(len(a&b))
        ea=words(p[i][-700:]); eb=words(p[i+1][:700]); inter=len(set(ea)&set(eb)); rep.append(round(inter/max(1,len(set(eb))),2))
    m['overlap_sent_and_end_start']=rep
    # спойлеры: слова тизера/заголовка, встречающиеся только в части 4 (редкие)
    p123=set(words(' '.join(p[:3]))); p4=set(words(p[3]))
    only4=p4-p123
    tz=words(story['final_lead']+' '+story['final_title']); m['teaser_words_only_in_p4']=sorted(set(tz)&only4)
    th=words(story['headline']); m['title_words_only_in_p4']=sorted(set(th)&only4)
    # язык
    letters=re.findall(r'[^\W\d_]',story['part1']+story['part4']); cyr=sum(1 for c in letters if re.match(r'[а-яё]',c.lower())); m['cyr']=round(cyr/max(1,len(letters)),3)
    # концы частей 1-3: оборваны действием/вопросом/многоточием?
    ends=[]
    for i in range(3):
        last=[x for x in p[i].split('\n') if x.strip()][-1]
        ends.append(('…' in last[-6:] or '...' in last[-6:]) or last.rstrip().endswith('?') or last.rstrip().endswith('—'))
    m['cliff_punct']=ends
    m['cta_part1']=story.get('cta_part1','')[:60]
    # имена: самые частые заглавные слова (проверка единства имён)
    caps={}
    for w in re.findall(r'(?<![.!?«\n—]\s)(?<!^)\b[А-ЯЁ][а-яё]{2,}\b',' '.join(p)): caps[w]=caps.get(w,0)+1
    m['top_names']=sorted(caps.items(),key=lambda x:-x[1])[:6]
    return m
def call(rid,lang='russian',out=None,key=None):
    r=dict(SRC[rid]); r['lang']=[{'id':0,'value':lang}]; r['status']=''
    t=time.time(); req=urllib.request.Request(os.environ.get('MPURL','https://kuts.air2.top/webhook/lego-std-test-mp'),data=json.dumps({'row':r}).encode(),headers={'Content-Type':'application/json'},method='POST')
    try:
        with urllib.request.urlopen(req,timeout=900) as f: o=json.loads(f.read().decode())
    except Exception as e: o={'ok':False,'meta':{'error':str(e)[:300]}}
    o['_wall']=round(time.time()-t,1); out[rid]=o
def run(label,rows):
    out={}; th=[threading.Thread(target=call,args=(r,'russian',out)) for r in rows]; [t.start() for t in th]; [t.join() for t in th]
    json.dump({str(k):v for k,v in out.items()},open(S+f'iter_{label}.json','w'),ensure_ascii=False); return out
def report(out):
    tot=0
    for rid,o in sorted(out.items()):
        m=o.get('meta') or {}
        print(f"\n=== {rid}: ok={o.get('ok')} wall={o.get('_wall')}s cost=${m.get('cost_usd')} err={m.get('error')} qc={json.dumps(m.get('qc'),ensure_ascii=False)[:300]}")
        if not o.get('ok'): continue
        tot+=m.get('cost_usd') or 0
        s=o['story']; x=metrics(s)
        print(' title:',s['headline']); print(' ',{k:x[k] for k in ('len','title_len','shablon_title','shablon_parts','overlap_sent_and_end_start','teaser_words_only_in_p4','title_words_only_in_p4','cyr','cliff_punct')})
        print('  cta_part1:',x['cta_part1'].replace('\n',' / '),'| names:',x['top_names'])
    print('\nИТОГО cost',round(tot,4))
if __name__=='__main__':
    if sys.argv[1]=='run':
        label=sys.argv[2]; rows=[int(x) for x in sys.argv[3].split(',')]; out=run(label,rows); report(out)
