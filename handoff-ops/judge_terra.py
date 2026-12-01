import sys,json,random,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax_judge as J
from llm import LLM,text
JUDGE='gpt-6.1-terra'
res=json.load(open('/home/user/ops/lunax3_raw.json')); F=json.load(open('/home/user/ops/fable56_raw.json'))
SYS=J.SYS.replace('language (живой естественный русский, без канцелярита и ляпов)','language (живой естественный язык, на котором написана история, без канцелярита, кальки и ляпов)')
def stories(lang):
    st={k.split('|')[1]:json.loads(text(v)) for k,v in res.items() if k.startswith(lang+'|') and k.split('|')[1].startswith('5.6')}
    st.update({k.split('|')[1]:v['story'] for k,v in F.items() if k.startswith(lang+'|')})
    return st
def run(L,lang,seed,out):
    st=stories(lang); keys=sorted(st); random.Random(seed).shuffle(keys); lab={k:chr(65+i) for i,k in enumerate(keys)}
    u=''.join(f"\n\n######## ИСТОРИЯ {lab[k]} ########\nЗАГОЛОВОК: {st[k]['headline']}\n\nЧАСТЬ 1:\n{st[k]['part1']}\n\nЧАСТЬ 2:\n{st[k]['part2']}\n\nЧАСТЬ 3:\n{st[k]['part3']}\n\nЧАСТЬ 4:\n{st[k]['part4']}" for k in keys)
    r=L.call({'model':JUDGE,'max_output_tokens':20000,'input':[{'role':'system','content':SYS},{'role':'user','content':u}],'text':{'format':{'type':'json_schema','name':'j','strict':True,'schema':J.SCH}},'store':False})
    out[f'{lang}|{seed}']={'lab':lab,'r':r}
out={}
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,lang,s,out)) for lang in ['russian','georgian','hungerian'] for s in (11,22,33)]
    [t.start() for t in th]; [t.join() for t in th]
json.dump(out,open('/home/user/ops/judge_terra.json','w'),ensure_ascii=False)
C=['hook','tension','show','twists','ending','language','logic','overall']
tot={}
for lang in ['russian','georgian','hungerian']:
    agg={}
    for s in (11,22,33):
        o=out[f'{lang}|{s}']; t=text(o['r'])
        if not t: print(lang,s,'ERR',str(o['r'])[:300]); continue
        inv={v:k for k,v in o['lab'].items()}
        for sc in json.loads(t)['scores']: agg.setdefault(inv[sc['label'].strip()[-1]],[]).append(sc)
    print('=====',lang)
    for k in sorted(agg,key=lambda k:-sum(x['overall'] for x in agg[k])):
        print(f'{k:7} '+' '.join(f"{c[:5]} {sum(x[c] for x in agg[k])/len(agg[k]):.1f}" for c in C))
        tot.setdefault(k.split('#')[0],[]).extend(agg[k])
print('===== ИТОГО (3 языка, судья',JUDGE,')')
for g,v in sorted(tot.items(),key=lambda x:-sum(y['overall'] for y in x[1])/len(x[1])):
    print(f'{g:5} '+' '.join(f"{c[:5]} {sum(x[c] for x in v)/len(v):.1f}" for c in C),'n=',len(v))
