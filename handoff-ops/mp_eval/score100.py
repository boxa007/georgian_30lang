"""Чек-лист на 100 баллов. python3 score100.py iter_X.json  (нужен judge_iter_X.json от judge.py)"""
import sys,json,re
import mp_eval as M
S=M.S; f=sys.argv[1]
it=json.load(open(S+f)); jd=json.load(open(S+'judge_'+f))
# (блок, пункт, баллы)
W={'A':[('нет шаблонных реакций в заголовке',3),('заголовок 80–125 знаков',2),('кавычки закрыты',1),('[С] триггер оригинала сохранён',5),('[С] вирусность заголовка',4)],
 'B':[('обрыв ч.1–3 с «…»',3),('подпись поста 👇 без вопроса',1),('[С] вход в конфликт (ч.1)',4),('[С] обрыв ч.1 → открыть комментарий',4)],
 'C':[('[С] переход 1→2 без пересказа',5),('[С] обрыв ч.2 → новый вопрос, на сайт',5)],
 'D':[('[С] обрыв ч.3 → открыть ч.4',8),('тизер без слов только из ч.4',2),('нет повтора предложений между частями',2)],
 'E':[('[С] финал: отвечает и закрывает',6),('часть 4: 4000–6500 знаков',4)],
 'F':[('[С] логика сюжета',8),('[С] естественность, без воды',8),('шаблонных реакций в частях ≤ 2',2),('14 правил редактора (судья)',11)],
 'G':[('язык: кириллица ≥ 97%',5),('длины частей в норме, нет «ЧАСТЬ N»',2),('цена ≤ $0.03',3),('время ≤ 4 мин',2)]}
assert sum(p for b in W.values() for _,p in b)==100,sum(p for b in W.values() for _,p in b)
res={}
for k,v in sorted(it.items()):
    if not v.get('ok') or k not in jd: continue
    s=v['story']; m=M.metrics(s); sc={x['key']:x['score'] for x in jd[k]['scores']}; rp=sum(1 for r in jd[k]['rules'] if r['ok'])
    J=lambda key,p:round(sc.get(key,0)/10*p,1)
    A=[3*(m['shablon_title']==0),2*(80<=m['title_len']<=125),1*(s['headline'].count('«')==s['headline'].count('»') and s['headline'].count('"')%2==0),J('title_match',5),J('title_viral',4)]
    B=[3*all(m['cliff_punct']),1*('👇' in s['cta_part1'] and '?' not in s['cta_part1']),J('hook1',4),J('open_comments',4)]
    C=[J('link12',5),J('open_site',5)]
    D=[J('open_p4',8),2*(not m['teaser_words_only_in_p4']),2*(max(m['overlap_sent_and_end_start'][0::2])<2)]
    E=[J('ending',6),4*(4000<=m['len'][3]<=6500)]
    F=[J('plot',8),J('natural',8),2*(sum(m['shablon_parts'])<=2),round(rp/14*11,1)]
    lab=not re.search(r'(?m)^\s*(ЧАСТЬ|Часть)\s*\d',' \n'.join(s['part%d'%i] for i in (1,2,3,4)))
    G=[5*(m['cyr']>=0.97),2*(all(x>=1500 for x in m['len'][:3]) and m['len'][3]>=2500 and lab),3*((v['meta'].get('cost_usd') or 9)<=0.03),2*(v['_wall']<=240)]
    blk={b:round(sum(x),1) for b,x in zip('ABCDEFG',(A,B,C,D,E,F,G))}
    tot=round(sum(blk.values()),1)
    if m['cyr']<0.85: tot=0
    res[k]=(blk,tot)
mx={b:sum(p for _,p in W[b]) for b in W}
print('Блок (макс): '+' '.join(f'{b}({mx[b]})' for b in W)+'  ИТОГ(100)')
for k,(blk,tot) in res.items(): print(k,' '.join(f'{blk[b]:5}' for b in W),f' {tot}')
avg={b:round(sum(r[0][b] for r in res.values())/len(res),1) for b in W}
print('среднее',' '.join(f'{avg[b]:5}' for b in W),f' {round(sum(r[1] for r in res.values())/len(res),1)}')
