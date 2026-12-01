import sys,json,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
from llm import LLM,text
MODEL='gpt-6-luna'
PICK_SYS="""Ты строгий редактор вирусных историй. Тебе дают два черновика одной истории (A и B) в 4 частях. Выбери тот, который читатель дочитает до конца с большим удовольствием. Главное по порядку: 1) логика — никто не говорит из чужой комнаты, имена/роли/суммы/сроки не путаются, тайна не раскрыта раньше part3, нет брошенных улик; 2) напряжение и крючки в конце частей; 3) нет воды, повторов, пересказа, бухгалтерии; 4) живой голос и финал одной сценой. Сначала коротко перечисли по 3 главных дефекта каждого, потом вердикт."""
SCH={'type':'object','properties':{'defects_A':{'type':'string'},'defects_B':{'type':'string'},'winner':{'type':'string','enum':['A','B']}},'required':['defects_A','defects_B','winner'],'additionalProperties':False}
def body(a,b):
    return {'model':MODEL,'max_output_tokens':4000,'store':False,'input':[{'role':'system','content':PICK_SYS},{'role':'user','content':'=== ЧЕРНОВИК A ===\n'+a+'\n\n=== ЧЕРНОВИК B ===\n'+b}],'text':{'format':{'type':'json_schema','name':'pick','strict':True,'schema':SCH}}}
if __name__=='__main__':
    import os; MODEL=os.environ.get('PICKM',MODEL)
    D='/home/user/ops/iter2545/'; OPUS={1:'B',2:'B',3:'A',4:'B'}; res={}
    def go(L,n,swap):
        a=open(f'{D}it{n}_a.txt').read(); b=open(f'{D}it{n}_b.txt').read()
        r=L.call(body(b,a) if swap else body(a,b)); w=json.loads(text(r))['winner']
        if swap: w={'A':'B','B':'A'}[w]
        res[(n,swap)]=w
    with LLM() as L:
        th=[threading.Thread(target=go,args=(L,n,s)) for n in (1,2,3,4) for s in (0,1)]; [t.start() for t in th]; [t.join() for t in th]
    agree=0
    for n in (1,2,3,4):
        v=[res[(n,0)],res[(n,1)]]; print(n,'luna:',v,'opus:',OPUS[n]); agree+=sum(x==OPUS[n] for x in v)
    print('совпадений',agree,'из 8')
