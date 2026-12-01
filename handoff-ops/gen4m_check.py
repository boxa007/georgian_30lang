import json,re,sys
def J(r):
    txt=r['candidates'][0]['content']['parts'][0]['text'] if 'candidates' in r else [o for o in r['output'] if o.get('type')=='message'][0]['content'][0]['text']
    return json.loads(txt)
def row(name,v):
    r=v['r']; j=J(r); P=['part1','part2','part3','part4']
    w=[len(j[k].split()) for k in P]
    u=r.get('usage',{}); ti=u.get('input_tokens',0); to=u.get('output_tokens',0); rt=u.get('output_tokens_details',{}).get('reasoning_tokens',0)
    cost=ti/1e6*0.1+to/1e6*0.5 if '6-luna' in name else None
    p4=[p for p in re.split(r'\n+',j['part4']) if p.strip()]
    print(f"{name:34} {v['t']:6}с слов {w} = {sum(w):4} | размышл {rt:5} | ${cost or 0:.4f} | абз p4 {sum(map(len,p4))//len(p4)} | cta1: {j['cta_part1'][:60]!r}")
    return j
if __name__=='__main__':
    d={}
    d.update(json.load(open('gen4m_var1.json')))
    cur=json.load(open('gen4m_raw.json'))
    d.update({k+'#2':v for k,v in cur.items() if '@' in k})
    d['gpt-6-luna (medium, сейчас)']=cur['gpt-6-luna']; d['gpt-5.6-luna (medium, сейчас)']=cur['gpt-5.6-luna']
    out={}
    for k in sorted(d): out[k]=row(k,d[k])
    json.dump(out,open('gen4m_var_parsed.json','w'),ensure_ascii=False)
