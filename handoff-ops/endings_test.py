# Регрессионная РАНТАЙМ-проверка готовых концовок (R-69, R-70, TC-53): метрики по хвостам поста и комментария.
# python3 endings_test.py файл.json [...]   Форматы: live_dry/kw5_run*.json (text/comment_text), modular/stage2_raw_*.json и e2e_live_*.json (cta.cta_part1/cta_part2), либо строки таблицы Baserow (fb-text / comment-text).
import sys,json,re
EMO=re.compile(r'[\U0001F300-\U0001FAFF☀-➿⬇⬆❤]️?')
ARROW=re.compile(r'👇|⬇️|⬇')
ASK=re.compile(r'лайк|like|напиш|напиш|type |write |schreib|escrib|írd|írj|napisz|пишите|пиши |скажите|say ',re.I)
QUOTED=re.compile(r'[«„“"\'「](.{1,30}?)[»“”"\'」]')
SHOWALL=re.compile(r'показат\w* все|all comments|alle kommentare|todos los comentarios',re.I)
LIT=re.compile(r'проживаете каждую|помога\S*\s+(этой\s+)?истори\S*\s+жить|остались до этого поворота|остаётесь рядом с|открыла гораздо больше',re.I)
FBREQ=re.compile(r'facebook\s+(требует|не показ)|only after (you )?(like|comment)|после лайка|только после (лайка|комментария)',re.I)
def words(t): return len(re.findall(r"[^\W_]+(?:['’-][^\W_]+)*",EMO.sub(' ',t)))
def check_post(t):
    v=[]
    if QUOTED.search(t): v.append('слово/кавычки в посте')
    if ASK.search(t): v.append('просьба написать/лайк в посте')
    if '?' in t or '？' in t: v.append('вопрос в посте')
    if SHOWALL.search(t): v.append('«показать все комментарии»')
    if '|' in t: v.append('«|»')
    if words(t)>45: v.append('длиннее 45 слов')
    if not ARROW.search(t): v.append('нет стрелки')
    return v
def check_comment(t):
    v=[]
    if words(t)>40: v.append('больше 40 слов')
    if len(re.findall(r'[?？؟]',t))>1: v.append('больше одного вопроса')
    if '|' in t: v.append('«|»')
    if len(ARROW.findall(t))>1: v.append('больше одной стрелки')
    if len(EMO.findall(t))>4: v.append('эмодзи больше 4')
    if LIT.search(t): v.append('литературный оборот')
    if FBREQ.search(t): v.append('«Facebook требует/финал после лайка»')
    return v
def items(f):
    d=json.load(open(f)); out=[]
    if isinstance(d,dict) and 'res' in d: d=d['res']
    if isinstance(d,dict) and 'results' in d: d=d['results']
    rows=d.items() if isinstance(d,dict) and not ('cta' in d or 'fb-text' in d) else [('row',d)]
    if isinstance(d,list): rows=[(str(i),x) for i,x in enumerate(d)]
    for k,v in rows:
        if not isinstance(v,dict): continue
        o=v.get('out') or v
        c=v.get('cta') or {}
        if c.get('cta_part1'): out.append((k,c['cta_part1'],c.get('cta_part2','')))
        elif o.get('text') and o.get('comment_text'): out.append((k,o['text'].split('\n\n')[-1],(['','']+o['comment_text'].split('\n\n'))[-2]))
        elif o.get('fb-text') and o.get('comment-text'): out.append((k,o['fb-text'].split('\n\n')[-1],(['','']+o['comment-text'].split('\n\n'))[-3]))
    return out
tot=bad=0
for f in sys.argv[1:]:
    for k,p,c in items(f):
        vp,vc=check_post(p),check_comment(c); tot+=1; bad+=bool(vp or vc)
        if vp or vc: print('FAIL',f.split('/')[-1],k,'| пост:',vp,'| комментарий:',vc,'|',p[:80].replace('\n',' '),'||',c[:80].replace('\n',' '))
print('ИТОГ:',('ВСЁ ЧИСТО' if not bad else 'НАРУШЕНИЙ %d'%bad),'| проверено историй:',tot)
sys.exit(1 if bad else 0)
