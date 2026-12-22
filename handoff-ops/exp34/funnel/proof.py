import sys,json,re
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
D='/home/user/ops/exp34/funnel/'
PR=open(D+'prompt_v27_proof_system.txt',encoding='utf-8').read()
def proof(L,head,story):
    r=L.call({'model':'gpt-6-luna','max_output_tokens':20000,'reasoning':{'effort':'medium'},'input':[{'role':'system','content':PR},{'role':'user','content':'ЗАГОЛОВОК: '+head+'\n\nТЕКСТ:\n'+story}],'store':False})
    t=text(r) or ''
    try: j=json.loads(re.search(r'\{.*\}',t,re.S).group(0))
    except Exception: return head,story,[],[]
    applied=[];skipped=[]
    for p in j.get('patches',[]):
        o=p.get('old','');n=p.get('new','')
        if o and n and story.count(o)==1 and o!=n and not re.search(r'[A-Za-z]|[іїєґ]',n): story=story.replace(o,n); applied.append(p)
        else: skipped.append(p)
    return j.get('headline') or head,story,applied,skipped
if __name__=='__main__':
    with LLM() as L:
        for d in (5242,5346,5518,5379,5356,5333):
            t=open(D+f'final29_{d}.txt',encoding='utf-8').read()
            head,story=t.split('\n\n',1)
            h2,s2,ap,sk=proof(L,head,story)
            open(D+f'final30_{d}.txt','w',encoding='utf-8').write(h2+'\n\n'+s2)
            print('=====',d,'applied',len(ap),'skipped',len(sk),'| headline changed:',h2!=head)
            if h2!=head: print('  HEAD:',head,'->',h2)
            for p in ap: print('  -',p['old'][:140].replace('\n',' '),'=>',p['new'][:140].replace('\n',' '),'|',p.get('why','')[:80])
            for p in sk: print('  SKIP',p.get('old','')[:80])
