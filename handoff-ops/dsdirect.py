# Direct OpenRouter calls (key from private scratch file, never printed). DeepSeek experiment on 3 Russian stories.
import sys,json,re,threading,time,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops'); sys.argv=sys.argv[:1]
import luna6_prompts as LP, fable56 as F, lunax
KEY=open('/tmp/claude-0/-home-user/dcc2b9fe-015b-5e4d-8ca2-dbee9d25425b/scratchpad/or.key').read().strip()
PRS=json.load(open('/home/user/ops/iter2545/prompts3_ru.json'))
DSF='deepseek/deepseek-v4.1-flash'; DSP='deepseek/deepseek-v4-pro-0813'
FIELDS="headline, hero_name, part1, part2, part3, part4, cta_part1, cta_part2, part2_label, part3_label, part4_label, final_badge, final_title, final_lead, final_quote, final_button, final_note"
WHOLE_ADD=LP.ADD_V8+"\nВерни один JSON-объект с полями: plan, "+FIELDS+"."
CHECK_SYS=LP.EDITOR_V8.replace('Верни один JSON: {"bible": "...", "issues": ["..."], "story": {все поля черновика в том же составе}}.','Верни один JSON-объект: {"bible": "...", "issues": ["..."], "story": {все поля черновика в том же составе}}.')
def call(model,system,user,maxt=16000):
    body={'model':model,'max_tokens':maxt,'reasoning':{'enabled':False},'response_format':{'type':'json_object'},'messages':[{'role':'system','content':system},{'role':'user','content':user}]}
    for i in range(3):
        try:
            rq=urllib.request.Request('https://openrouter.ai/api/v1/chat/completions',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+KEY,'Content-Type':'application/json'})
            s=time.time()
            with urllib.request.urlopen(rq,timeout=900) as f: r=json.loads(f.read())
            r['_t']=round(time.time()-s,1); return r
        except urllib.error.HTTPError as e:
            err=e.read().decode()[:300]
            if i==2: raise RuntimeError(f'{e.code} {err}')
            time.sleep(5)
def pj(r):
    t=r['choices'][0]['message']['content'] or ''
    t=re.sub(r'^```(?:json)?\s*|\s*```$','',t.strip()); return json.loads(t[t.find('{'):t.rfind('}')+1])
def cost(r): return float((r.get('usage') or {}).get('cost') or 0)
res={}
def go(rid,model,i,check):
    key=f"{rid}|{'pro' if model==DSP else 'flash'}{'+check' if check else ''}#{i}"
    try:
        pr=PRS[rid]; r1=call(model,pr['system']+WHOLE_ADD,pr['user']); d=pj(r1); plan=d.pop('plan','')
        c=cost(r1); t=r1['_t']
        if check:
            r2=call(DSF,CHECK_SYS,'ИСХОДНИК:\n'+pr['user']+'\n\nПЛАН:\n'+str(plan)+'\n\nЧЕРНОВИК (JSON):\n'+json.dumps(d,ensure_ascii=False))
            e=pj(r2); st=e.get('story') or {}; c+=cost(r2); t+=r2['_t']
            for k in d:
                if not st.get(k): st[k]=d[k]
            for p in ['part1','part2','part3','part4']:
                if len(str(st[p]))<0.72*len(str(d[p])): st[p]=d[p]
            d=st
        res[key]={'story':d,'cost':c,'t':t}
    except Exception as ex: res[key]={'error':repr(ex)[:300]}
if __name__=='__main__':
    jobs=[(rid,m,i,ch) for rid in PRS for (m,ch) in [(DSF,False),(DSF,True),(DSP,False)] for i in (1,2)]
    th=[threading.Thread(target=go,args=j) for j in jobs]; [t.start() for t in th]; [t.join() for t in th]
    json.dump(res,open('/home/user/ops/iter2545/ds3_raw.json','w'),ensure_ascii=False)
    tot=0
    for k,v in sorted(res.items()):
        if 'error' in v: print(k,'ERR',v['error']); continue
        s=v['story']; tot+=v['cost']; fn=k.replace('|','_').replace('+','plus').replace('#','_')
        open(f'/home/user/ops/iter2545/ds_{fn}.txt','w').write('\n\n'.join(f'=== {p} ===\n{s.get(p,"")}' for p in ['headline','part1','part2','part3','part4']))
        print(f"{k:22} ${v['cost']:.4f} {round(v['t'])}с слов {[len(str(s.get(p,'')).split()) for p in ['part1','part2','part3','part4']]} → ds_{fn}.txt")
    print('итого $%.3f'%tot)
