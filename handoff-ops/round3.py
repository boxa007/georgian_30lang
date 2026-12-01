import sys,json,re,threading
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import lunax, round2
from llm import LLM,text
P=json.load(open('/home/user/ops/lunax3_prompts.json'))
WRITER=open('/home/user/ops/prompts_fable/writer_v2.txt').read()
EDITOR=open('/home/user/ops/prompts_fable/patcher_v2.txt').read()
def cta(lang):
    m=re.search(r'КАТЕГОРИЯ СИДА: (.*)\nТЕКСТ СИДА \(русский, только ориентир\): (.*?)\n\nПерепиши',P[lang]['system'],re.S); return m.group(1),m.group(2).replace('\n',' / ')
def writer_sys(lang):
    c,s=cta(lang)
    ru='для русского part2 — 430–480 слов и не длиннее 3300 знаков, абзацы через один \\n.' if lang=='russian' else ''
    w=WRITER.replace('{{LANG}}',round2.NAME[lang]).replace('{{CTA_CATEGORY}}',c).replace('{{CTA_SEED}}',s)
    w=w.replace(' {{RU_ONLY: для русского part2 — 430–480 слов и не длиннее 3300 знаков, абзацы через один \\n.}}',(' '+ru) if ru else '')
    w=w.replace('{{LANG}}',round2.NAME[lang])
    assert '{{' not in w, re.findall(r'\{\{.*?\}\}',w)
    return w
PARTS=['part1','part2','part3','part4']
TARGET={'part1':520,'part2':520,'part3':520,'part4':900}
def number(st,lang):
    out=[]; idx={}
    for n,p in enumerate(PARTS,1):
        ps=[x for x in re.split(r'\n+',st[p]) if x.strip()]; idx[p]=ps
        out.append(f'=== {p} ===\n'+'\n'.join(f'[{n}.{i+1}] {x}' for i,x in enumerate(ps)))
    head='\n'.join(f'[{k}] {st[k]}' for k in ['headline','final_title','final_lead','final_quote'])
    return head+'\n\n'+'\n\n'.join(out), idx
def flags(st,lang):
    f=[]
    t=(80 if lang=='russian' else 0)
    for p in PARTS:
        w=len(st[p].split()); need=(430 if (lang=='russian' and p=='part2') else TARGET[p])
        if w<need*0.92: f.append(f'{p} короче нормы на {need-w} слов')
    for p in PARTS:
        if len(re.findall(r'\b\d{1,2}:\d{2}\b',st[p]))>2: f.append(f'{p}: часы и минуты встречаются слишком часто')
    return f
def apply(st,idx,ops,lang,mixfn):
    st=json.loads(json.dumps(st)); log=[]
    newp={p:[[x] for x in idx[p]] for p in PARTS}  # each slot -> list of paragraphs
    for op in ops:
        i=str(op.get('id','')).strip().strip('[]').strip(); kind=op.get('op'); t=str(op.get('text','')).strip()
        if t and mixfn(lang,t)>1.0: log.append(('reject-alphabet',i)); continue
        if i in ('headline','final_title','final_lead','final_quote'):
            if kind=='replace' and t: st[i]=t; log.append(('ok',i))
            continue
        m=re.match(r'^(\d)\.(\d+)$',i)
        if not m: log.append(('bad-id',i)); continue
        p=PARTS[int(m.group(1))-1]; k=int(m.group(2))-1
        if k<0 or k>=len(idx[p]): log.append(('bad-id',i)); continue
        if p=='part1' and k==0: log.append(('protected',i)); continue
        if p in ('part1','part2','part3') and k==len(idx[p])-1: log.append(('protected',i)); continue
        if kind=='replace' and t: newp[p][k][0]=t
        elif kind=='delete': newp[p][k][0]=None
        elif kind=='insert_after' and t: newp[p][k].append(t)
        else: log.append(('bad-op',i)); continue
        log.append(('ok',i))
    for p in PARTS:
        sep='\n' if (lang=='russian' and p=='part2') else '\n\n'
        new=sep.join(x for slot in newp[p] for x in slot if x)
        old=st[p]
        if -0.05*len(old) <= len(new)-len(old) <= 0.15*len(old) or len(new)>len(old): st[p]=new
        else: log.append(('reject-length',p))
    return st,log
def plan_schema():
    s=json.loads(json.dumps(lunax.SCHEMA)); s['properties']={'plan':{'type':'string'},**s['properties']}; s['required']=['plan']+s['required']; return s
ED_SCH={'type':'object','properties':{'check':{'type':'string'},'issues':{'type':'array','items':{'type':'string'}},
 'ops':{'type':'array','items':{'type':'object','properties':{'id':{'type':'string'},'op':{'type':'string','enum':['replace','delete','insert_after']},'text':{'type':'string'}},'required':['id','op','text'],'additionalProperties':False}}},
 'required':['check','issues','ops'],'additionalProperties':False}
res={}
def go(L,lang,model,key):
    try:
        r1=L.call(lunax.body(model,writer_sys(lang),P[lang]['user'],plan_schema()))
        d=json.loads(text(r1)); plan=d.pop('plan')
        mx=round2.mix(lang,' '.join(d[p] for p in ['headline']+PARTS))
        fb=None
        if mx>1.0:
            fb=mx; r1b=L.call(lunax.body('gpt-5.6-luna',writer_sys(lang),P[lang]['user'],plan_schema())); d=json.loads(text(r1b)); plan=d.pop('plan'); r1['usage2']=r1b.get('usage')
        num,idx=number(d,lang); fl=flags(d,lang)
        emodel='gpt-5.6-luna' if fb else model
        r2=L.call(lunax.body(emodel,EDITOR,'ИСХОДНИК:\n'+P[lang]['user']+'\n\nИСТОРИЯ:\n'+num+'\n\nФЛАГИ:\n'+('\n'.join(fl) or 'нет'),ED_SCH))
        e=json.loads(text(r2)); st,log=apply(d,idx,e['ops'],lang,round2.mix)
        pi,po=round2.PRICE[model]; c=r1['usage']['input_tokens']*pi/1e6+r1['usage']['output_tokens']*po/1e6
        if fb: u=r1['usage2']; c+=u['input_tokens']*0.2e-6+u['output_tokens']*1.2e-6
        pi2,po2=round2.PRICE[emodel]; c+=r2['usage']['input_tokens']*pi2/1e6+r2['usage']['output_tokens']*po2/1e6
        res[key]={'story':st,'draft':d,'plan':plan,'issues':e['issues'],'check':e['check'],'ops':len(e['ops']),'log':log,'flags':fl,'fallback':fb,'cost':c,'t':r1.get('_t',0)+r2.get('_t',0)}
    except Exception as ex: res[key]={'error':repr(ex)[:300]}
if __name__=='__main__':
    jobs=[(lang,m,f"{lang}|{'56' if m=='gpt-5.6-luna' else '6'}FB2b#{i}") for lang in P for m in ['gpt-5.6-luna','gpt-6-luna'] for i in (1,2)]
    with LLM() as L:
        th=[threading.Thread(target=go,args=(L,*j)) for j in jobs]; [t.start() for t in th]; [t.join() for t in th]
    json.dump(res,open('/home/user/ops/round3b_raw.json','w'),ensure_ascii=False)
    for k in sorted(res):
        v=res[k]
        if 'error' in v: print(k,'ERR',v['error']); continue
        s=v['story']; lang=k.split('|')[0]; okn=sum(1 for x in v['log'] if x[0]=='ok')
        print(f"{k:20} {round(v['t']):4}с ${v['cost']:.4f} слов {[len(s[p].split()) for p in PARTS]} чужих {round2.mix(lang,' '.join(s[p] for p in ['headline']+PARTS)):.2f}% правок {okn}/{v['ops']} флаги {len(v['flags'])} откат-на-5.6 {v['fallback']} отказы {[x for x in v['log'] if x[0]!='ok'][:4]}")
