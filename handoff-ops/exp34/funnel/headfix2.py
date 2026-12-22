import sys,json,re
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
def check(L,head,story):
    parts=re.split(r'=== ЧАСТЬ \d ===',story)
    p12=story[:16000]
    q=('Проверь заголовок истории по ВСЕМУ тексту. Исправляй заголовок ТОЛЬКО если он утверждает факт, которого в тексте нет или который тексту прямо противоречит (например, «в документах другой адрес», когда в тексте адрес тот же). Различия в формулировках, синонимы, «спешила» вместо «опаздывала», «как давно» вместо «как долго», порода собаки и мелкие уточнения НЕ ошибка: в этих случаях верни {"ok":true}. '
       'Если всё верно, верни JSON {"ok":true,"head":"<тот же заголовок>"}. Если есть расхождение, перепиши заголовок минимально: сохрани стиль, интригу и длину, убери или исправь неверный факт, только по-русски. Верни JSON {"ok":false,"head":"<новый заголовок>","why":"<что было неверно>"}.\n\nЗАГОЛОВОК: '+head+'\n\nТЕКСТ:\n'+p12)
    r=L.call({'model':'gpt-6-luna','max_output_tokens':6000,'reasoning':{'effort':'low'},'input':[{'role':'user','content':q}],'store':False})
    t=text(r) or ''
    try: return json.loads(re.search(r'\{.*\}',t,re.S).group(0))
    except Exception: return {'ok':True,'head':head,'why':'parse error'}
with LLM() as L:
    for d in (5346,5518,5242,5379,5356,5333):
        t=open(D+f'final30_{d}.txt',encoding='utf-8').read()
        head,story=t.split('\n\n',1)
        r=check(L,head,story)
        print(d,r.get('ok'),'|',head,'->',r.get('head'),'|',r.get('why'),flush=True)
