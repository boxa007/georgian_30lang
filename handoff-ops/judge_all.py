# Blind judge (gpt-6.1-terra; astra banned) over chosen variants per language. usage: judge_all.py VAR1 VAR2 ...  (variant prefix like 5.6, 5.6F, 6P2, 56FB2b)
import sys,json,random,threading
sys.path.insert(0,'/home/user/ops'); want=sys.argv[1:]; sys.argv=sys.argv[:1]
import lunax_judge as J
from llm import LLM,text
JUDGE='gpt-6.1-terra'
SYS=J.SYS.replace('language (живой естественный русский, без канцелярита и ляпов)','language (живой естественный язык, на котором написана история, без канцелярита, кальки и ляпов)')
src={}
for k,v in json.load(open('/home/user/ops/lunax3_raw.json')).items():
    t=text(v)
    if t: src[k]=json.loads(t)
for f in ['fable56_raw.json','round2_raw.json','round3_raw.json','round3b_raw.json']:
    try:
        for k,v in json.load(open('/home/user/ops/'+f)).items():
            if 'story' in v: src[k]=v['story']
    except FileNotFoundError: pass
def stories(lang): return {k.split('|')[1]:v for k,v in src.items() if k.startswith(lang+'|') and k.split('|')[1].split('#')[0] in want}
def run(L,lang,seed,out):
    st=stories(lang); keys=sorted(st); random.Random(seed).shuffle(keys); lab={k:chr(65+i) for i,k in enumerate(keys)}
    u=''.join(f"\n\n######## ИСТОРИЯ {lab[k]} ########\nЗАГОЛОВОК: {st[k]['headline']}\n\nЧАСТЬ 1:\n{st[k]['part1']}\n\nЧАСТЬ 2:\n{st[k]['part2']}\n\nЧАСТЬ 3:\n{st[k]['part3']}\n\nЧАСТЬ 4:\n{st[k]['part4']}" for k in keys)
    r=L.call({'model':JUDGE,'max_output_tokens':25000,'input':[{'role':'system','content':SYS},{'role':'user','content':u}],'text':{'format':{'type':'json_schema','name':'j','strict':True,'schema':J.SCH}},'store':False})
    out[f'{lang}|{seed}']={'lab':lab,'r':r}
out={}
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,lang,s,out)) for lang in ['russian','georgian','hungerian'] for s in (11,22,33)]
    [t.start() for t in th]; [t.join() for t in th]
json.dump(out,open('/home/user/ops/judge_all.json','w'),ensure_ascii=False)
C=['hook','tension','show','twists','ending','language','logic','overall']
tot={}; perlang={}
for lang in ['russian','georgian','hungerian']:
    for s in (11,22,33):
        o=out[f'{lang}|{s}']; t=text(o['r'])
        if not t: print(lang,s,'ERR',str(o['r'])[:300]); continue
        inv={v:k for k,v in o['lab'].items()}
        for sc in json.loads(t)['scores']:
            k=inv.get(sc['label'].strip()[-1]); 
            if not k: continue
            g=k.split('#')[0]; tot.setdefault(g,[]).append(sc); perlang.setdefault((g,lang),[]).append(sc['overall'])
print('судья',JUDGE)
print('вариант  '+' '.join(f'{c[:6]:>7}' for c in C)+'    ru    ka    hu   n')
for g,v in sorted(tot.items(),key=lambda x:-sum(y['overall'] for y in x[1])/len(x[1])):
    pl=' '.join(f"{(sum(perlang.get((g,l),[0]))/max(1,len(perlang.get((g,l),[])))):5.1f}" for l in ['russian','georgian','hungerian'])
    print(f'{g:8} '+' '.join(f"{sum(x[c] for x in v)/len(v):7.1f}" for c in C)+'  '+pl+f'  {len(v)}')
