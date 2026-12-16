import sys,json,re,threading,statistics as st
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
S='/tmp/claude-0/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88/scratchpad/'
P=open(S+'ev/E_prompt_v2.txt').read()
PFULL=P.replace('Оценка 8 и выше — только если','ВАЖНО О ШКАЛЕ: эталоны ниже поставлены экспертом, и твои оценки должны быть в той же шкале. Раньше ты занижал сильные концовки на 3–4 балла: если концовка по силе сопоставима с эталонами 9–10, ставь 9–10; слабая вроде эталонов 4–6 получает 4–6. Не будь строже эксперта.\nОценка 8 и выше — только если')
EX=[("Оксана подтащила чемодан к моим ногам.\n— Если оставишь Марийку здесь, нашего брака больше не будет.",10,2),
("— Подпишешь эту схему — сама представишь проект инвесторам. Откажешься — на твоё место ведущего архитектора поставлю другого.",10,2),
("— Я обещал маме не только дачу, — сказал Андрей. — Я обещал ей всё наследство.",9,2),
("— Почему подпись Михаила написана твоей рукой, Ольга?",9,3),
("Яровой повернулся к Виктории перед всеми тремястами гостями и указал на кольцо у неё на руке.\n— Сними кольцо.",9,3),
("— Правда, что Оксана просила меня забрать её, — сказала Галина. — Только это было ещё до того, как пропали деньги.",9,1),
("— Не отдашь сама — заберём, — сказал он.",9,1),
("— Я знаю, кто распорядился убрать имя Миколы из протокола, — сказал он. — Назову его при всех.",9,2),
("Артём Геннадьевич остановил лист под пальцем и вслух произнёс:\n— Здесь указан совсем другой адрес.",4,1),
("— Ты вошла в мой дом и взяла папку из прихожей? — спросила я.\n— Я взяла её, когда заходила проверить дом, — сказала Галина.",4,3),
("Он положил мой пропуск поверх закрытого ноутбука.\n— Зачем?",4,1),
("— Галина, вы сами хоть раз платили за этот дом?",4,2),
("Андрей подтвердил: Борис Семёнович знал, что сын обещал матери распоряжаться моим наследством, и всё равно завещал его мне.",5,3),
("— Я рассчитывал, что ты подпишешь. Ты всегда уступала, когда я настаивал. Ты и сейчас отдашь мне квартиру?",5,3),
("Павел отправил заявление в суд из больничного коридора. Брак ещё не был расторгнут, но подпись Александра уже запустила процесс.",5,1),
("— Мам, — позвал Матвей. — Он наш папа?",6,3)]
def prompt(t,n):
    key=t.replace('\n',' ')[:28]
    Q='\n'.join(l for l in PFULL.split('\n') if key not in l.replace('\n',' ')) if True else PFULL
    return (Q.replace('{{НОМЕР_ЧАСТИ}}',str(n)).replace('{{ПОРОГ}}','8').replace('{{ЗАГОЛОВОК}}','').replace('{{ПЛАН_ЧАСТИ}}','').replace('{{КОНЕЦ_ПРЕДЫДУЩЕЙ}}','').replace('{{ТЕКУЩАЯ_ЧАСТЬ}}',t).replace('{{ТИЗЕР}}','').replace('{{ЯЗЫК}}','русский'))
res={}
def one(L,eff,i,k):
    t,sc,n=EX[i]
    r=L.call({'model':'gpt-6-luna','reasoning':{'effort':eff},'max_output_tokens':6000,'input':[{'role':'user','content':prompt(t,n)}],'store':False})
    try:
        o=json.loads(re.search(r'\{.*\}',text(r) or '',re.S).group(0)); res[(eff,i,k)]=float(o['score_before']); res[('cost',eff,i,k)]=(r.get('usage') or {})
    except Exception as e: res[(eff,i,k)]=None
with LLM() as L:
    th=[threading.Thread(target=one,args=(L,eff,i,k)) for eff in ('high',) for i in range(len(EX)) for k in range(2)]
    for x in th: x.start()
    for x in th: x.join()
for eff in ('high',):
    errs=[];sd=[];ot=0
    for i,(t,sc,n) in enumerate(EX):
        v=[res.get((eff,i,k)) for k in range(2)]; v=[x for x in v if x is not None]
        if not v: continue
        errs.append(abs(st.mean(v)-sc)); 
        if len(v)==2: sd.append(abs(v[0]-v[1]))
        for k in range(2): ot+=(res.get(('cost',eff,i,k)) or {}).get('output_tokens',0)
    hi=[st.mean([x for x in (res.get((eff,i,0)),res.get((eff,i,1))) if x is not None] or [0]) for i,e in enumerate(EX) if e[1]>=9]
    lo=[st.mean([x for x in (res.get((eff,i,0)),res.get((eff,i,1))) if x is not None] or [0]) for i,e in enumerate(EX) if e[1]<=6]
    print(eff,'MAE',round(st.mean(errs),2),'расхождение между прогонами',round(st.mean(sd),2),'сильные ср.',round(st.mean(hi),1),'слабые ср.',round(st.mean(lo),1),'вых.токенов на вызов',ot//32)
