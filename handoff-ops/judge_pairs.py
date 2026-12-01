import sys,json,random,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax_judge as J
from llm import LLM,text
SYS=J.SYS+" Особенно строго оценивай воду (повторы, пересказ, объяснения чувств) и бытовую логику (кто где находится, кто кому кем приходится, правдоподобие)."
new={int(r['id']):x for r,x in zip(*[json.load(open('/home/user/ops/luna6_v4_raw.json'))[k] for k in ('rows','res')])}
ru3=json.load(open('/home/user/ops/luna6_ru3_raw.json'))['res']; v3=json.load(open('/home/user/ops/luna6_v3_raw.json'))['res']
old={2545:ru3[0],2540:ru3[2],2536:v3[0]}
out={}
def run(L,rid,seed):
    st={'old':old[rid],'new':new[rid]}; keys=['old','new']; random.Random(seed).shuffle(keys); lab={k:chr(65+i) for i,k in enumerate(keys)}
    u=''.join(f"\n\n######## ИСТОРИЯ {lab[k]} ########\nЗАГОЛОВОК: {st[k]['headline']}\n\nЧАСТЬ 1:\n{st[k]['part1']}\n\nЧАСТЬ 2:\n{st[k]['part2']}\n\nЧАСТЬ 3:\n{st[k]['part3']}\n\nЧАСТЬ 4:\n{st[k]['part4']}" for k in keys)
    r=L.call({'model':'gpt-6.1-terra','max_output_tokens':12000,'input':[{'role':'system','content':SYS},{'role':'user','content':u}],'text':{'format':{'type':'json_schema','name':'j','strict':True,'schema':J.SCH}},'store':False})
    out[(rid,seed)]=(lab,r)
with LLM() as L:
    th=[threading.Thread(target=run,args=(L,rid,s)) for rid in (2545,2536,2540) for s in (11,22,33)]; [t.start() for t in th]; [t.join() for t in th]
C=['tension','show','twists','ending','language','logic','overall']
agg={}
for (rid,s),(lab,r) in out.items():
    inv={v:k for k,v in lab.items()}
    for sc in json.loads(text(r))['scores']:
        agg.setdefault((rid,inv[sc['label'].strip()[-1]]),[]).append(sc)
print('строка   версия  '+' '.join(f'{c[:6]:>7}' for c in C))
for rid in (2545,2536,2540):
    for v in ('old','new'):
        a=agg[(rid,v)]; print(f'{rid}     {v:5}  '+' '.join(f"{sum(x[c] for x in a)/len(a):7.1f}" for c in C))
    print('   new −:',agg[(rid,'new')][0]['minus'][:220])
tot={v:[x for (rid,vv),a in agg.items() if vv==v for x in a] for v in ('old','new')}
print('ИТОГО old overall %.1f logic %.1f | new overall %.1f logic %.1f'%(sum(x['overall'] for x in tot['old'])/9,sum(x['logic'] for x in tot['old'])/9,sum(x['overall'] for x in tot['new'])/9,sum(x['logic'] for x in tot['new'])/9))
