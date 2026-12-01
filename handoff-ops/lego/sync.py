#!/usr/bin/env python3
"""Сторож расхождений LEGO ↔ прод. Прод только ЧИТАЕТСЯ.
  sync.py baseline [часть]   запомнить текущее состояние боевых узлов как «учтено в LEGO»
  sync.py check              что в проде изменилось с момента baseline (по частям LEGO); код возврата 1 при расхождении
  sync.py show часть         подробный diff изменённых узлов
Соответствие часть → боевые workflow/узлы — в sources.json. Снимки узлов — sources/<wf>.json (токены вычищаются)."""
import sys,os,json,re,hashlib,difflib,time
sys.path.insert(0,'/home/user/ops')
from n8n import req
D='/home/user/ops/lego'; S=json.load(open(D+'/sources.json')); BASE=D+'/sources/baseline.json'
SEC=[r'r8_[A-Za-z0-9]{20,}',r'sk-[A-Za-z0-9_\-]{20,}',r'(?i)bearer\s+[A-Za-z0-9._\-]{24,}']
def scrub(s):
    for p in SEC: s=re.sub(p,'<REDACTED>',s)
    return s
def nodetext(n):
    p=n['parameters']; return re.sub(r'"id": "[0-9a-f\-]{36}"','"id": "-"',scrub(json.dumps({'type':n['type'],'v':n.get('typeVersion'),'p':p,'cred':list((n.get('credentials') or {}).keys())},sort_keys=True,ensure_ascii=False,indent=1)))
def fetch(wf):
    w=req('GET','/api/v1/workflows/'+wf); return w,{n['name']:nodetext(n) for n in w['nodes'] if not n['type'].endswith('stickyNote')}
def h(t): return hashlib.sha256(t.encode()).hexdigest()[:12]
def wanted(spec,nodes): return list(nodes) if spec['nodes']=='*' else spec['nodes']
def state(parts):
    cache={}; out={}
    for part in parts:
        out[part]={}
        for spec in S[part]:
            if spec['wf'] not in cache: cache[spec['wf']]=fetch(spec['wf'])
            w,nodes=cache[spec['wf']]
            out[part][spec['wf']]={'name':w['name'][:60],'updatedAt':w['updatedAt'],'nodes':{k:{'h':h(nodes[k]),'t':nodes[k]} for k in wanted(spec,nodes) if k in nodes},'missing':[k for k in wanted(spec,nodes) if k not in nodes]}
    return out
def load(): return json.load(open(BASE)) if os.path.exists(BASE) else {}
def drift(part,cur,base):
    res=[]
    for wf,c in cur[part].items():
        b=(base.get(part) or {}).get(wf)
        if not b: res.append(('нет baseline',wf)); continue
        for k,v in c['nodes'].items():
            if k not in b['nodes']: res.append(('новый узел',k))
            elif b['nodes'][k]['h']!=v['h']: res.append(('изменён',k))
        for k in b['nodes']:
            if k not in c['nodes']: res.append(('удалён',k))
        for k in c['missing']: res.append(('нет в проде',k))
    return res
if __name__=='__main__':
    a=sys.argv[1:]; cmd=a[0] if a else 'help'
    if cmd=='baseline':
        parts=[a[1]] if len(a)>1 else list(S); base=load(); cur=state(parts)
        for p in parts: base[p]=cur[p]; base[p]['_ts']=time.strftime('%Y-%m-%d %H:%M:%S')
        os.makedirs(D+'/sources',exist_ok=True); json.dump(base,open(BASE,'w'),ensure_ascii=False)
        print('baseline:',{p:sum(len(w['nodes']) for w in cur[p].values() if isinstance(w,dict)) for p in parts})
    elif cmd=='check':
        base=load(); cur=state(list(S)); bad=0
        for p in S:
            d=drift(p,cur,base)
            if d: bad+=1; print('РАСХОЖДЕНИЕ',p,'->',', '.join('%s: %s'%x for x in d))
            else: print('ok',p)
        sys.exit(1 if bad else 0)
    elif cmd=='show':
        p=a[1]; base=load(); cur=state([p])
        for wf,c in cur[p].items():
            b=base[p][wf]
            for k,v in c['nodes'].items():
                if k in b['nodes'] and b['nodes'][k]['h']!=v['h']:
                    print('=====',wf,k); print('\n'.join(list(difflib.unified_diff(b['nodes'][k]['t'].split('\n'),v['t'].split('\n'),'было','стало',lineterm='',n=1))[:60]))
    else: print(__doc__)
