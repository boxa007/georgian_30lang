#!/usr/bin/env python3
"""Контроль версий LEGO: снимки workflow и реестра, откат любой части.
  vc.py snap [-m сообщение]       снимок всех LEGO-workflow (только если изменились) + реестр lego_pipelines
  vc.py list [ключ]               версии (ключ — как в std_ids.json: text.v56, layout, worker …)
  vc.py diff ключ [A [B]]         что изменилось между версиями (по умолчанию последняя и живая)
  vc.py rollback ключ N [--force] откат ОДНОЙ части на версию N (перед откатом снимается текущее состояние)
  vc.py tag МЕТКА                 пометить текущие версии ВСЕХ частей как релиз (например stable-1)
  vc.py rollback-tag МЕТКА        откатить ВСЕ части на релиз
  vc.py registry [N]              показать/откатить реестр lego_pipelines
Снимки лежат в versions/<ключ>/NNNN.json, манифест — versions/manifest.json (коммитятся в git)."""
import sys,os,json,hashlib,time,urllib.error
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/lego')
from n8n import req
D='/home/user/ops/lego/versions'; MF=D+'/manifest.json'
SKIP=('harness',)               # тест-обвязки в релиз не входят
def ids(): return json.load(open('/home/user/ops/lego/std_ids.json'))
def manifest(): return json.load(open(MF)) if os.path.exists(MF) else {'versions':{},'tags':{}}
def save_mf(m): json.dump(m,open(MF,'w'),ensure_ascii=False,indent=1)
def clean(w): return {'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':{k:v for k,v in (w.get('settings') or {}).items() if k in ('executionOrder','executionTimeout','callerPolicy','errorWorkflow','timezone','saveExecutionProgress','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions')}}
def sha(body):
    b=json.loads(json.dumps(body)); 
    for n in b['nodes']: n.pop('position',None)
    return hashlib.sha256(json.dumps(b,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:12]

VCURL='https://kuts.air2.top/webhook/lego-vc-save'
def _tok():
    try: return open('/home/user/ops/lego/.vc_token').read().strip()
    except Exception: return ''
def push(key,n,entry,wfbody,active):
    """копия снимка в Postgres (lego_versions) — оттуда её видит страница «Версии» и кнопка отката"""
    import urllib.request,re
    body={'token':_tok(),'key':key,'n':n,'sha':entry['sha'],'ts':entry['ts'],'msg':entry.get('msg') or '','nodes':entry.get('nodes') or 0,'active':bool(active),'wf':wfbody}
    txt=json.dumps(body,ensure_ascii=False)
    txt=re.sub(r'Basic [A-Za-z0-9+/=]{20,}','Basic REDACTED',txt); txt=re.sub(r'Bearer [A-Za-z0-9._-]{30,}','Bearer REDACTED',txt)
    r=urllib.request.Request(VCURL,data=txt.encode(),method='POST',headers={'Content-Type':'application/json'})
    try: return json.loads(urllib.request.urlopen(r,timeout=90).read().decode()).get('ok')
    except Exception as e: print('  push в БД не удался:',str(e)[:80]); return False
def pgmax(key):
    try:
        import pgq; r=pgq.pg("select coalesce(max(n),0) m from lego_versions where key=$q$%s$q$"%key); return int(r[0]['m'])
    except Exception: return 0
def snap_key(key,msg='',force=False):
    wid=ids()[key]; w=req('GET','/api/v1/workflows/'+wid); body=clean(w); h=sha(body)
    m=manifest(); vs=m['versions'].setdefault(key,[])
    if vs and vs[-1]['sha']==h and not force: return None
    n=max((vs[-1]['n'] if vs else 0),pgmax(key))+1
    os.makedirs(f'{D}/{key}',exist_ok=True)
    json.dump({'workflow':body,'active':w.get('active'),'wf_id':wid,'updatedAt':w.get('updatedAt')},open(f'{D}/{key}/{n:04d}.json','w'),ensure_ascii=False)
    vs.append({'n':n,'sha':h,'ts':time.strftime('%Y-%m-%d %H:%M:%S'),'msg':msg,'updatedAt':w.get('updatedAt'),'active':w.get('active'),'nodes':len(body['nodes'])})
    save_mf(m); push(key,n,vs[-1],body,w.get('active')); return n
def snap_registry(msg=''):
    import pgq
    rows=pgq.pg("select * from lego_pipelines order by id")
    h=hashlib.sha256(json.dumps(rows,sort_keys=True,default=str).encode()).hexdigest()[:12]
    m=manifest(); vs=m['versions'].setdefault('registry',[])
    if vs and vs[-1]['sha']==h: return None
    n=(vs[-1]['n']+1) if vs else 1
    os.makedirs(D+'/registry',exist_ok=True); json.dump(rows,open(f'{D}/registry/{n:04d}.json','w'),ensure_ascii=False,default=str)
    vs.append({'n':n,'sha':h,'ts':time.strftime('%Y-%m-%d %H:%M:%S'),'msg':msg,'rows':len(rows)}); save_mf(m); return n
def keys(): return [k for k in ids() if not any(s in k for s in SKIP)]
def snap(msg=''):
    out={}
    for k in keys():
        try: out[k]=snap_key(k,msg)
        except Exception as e: out[k]='ERR '+str(e)[:60]
    out['registry']=snap_registry(msg); return out
def load(key,n): return json.load(open(f'{D}/{key}/{int(n):04d}.json'))
def rollback(key,n,force=False,msg=None):
    wid=ids()[key]; v=load(key,n); cur=req('GET','/api/v1/workflows/'+wid)
    m=manifest(); last=m['versions'].get(key,[])
    if last and cur['updatedAt']!=last[-1]['updatedAt'] and not force:
        snap_key(key,'авто: перед откатом (состояние изменено вне снимков)')
    else: snap_key(key,'авто: перед откатом на v%s'%n)
    was_active=cur.get('active')
    if was_active:
        try: req('POST',f'/api/v1/workflows/{wid}/deactivate')
        except Exception: pass
    req('PUT','/api/v1/workflows/'+wid,v['workflow'])
    if was_active or v.get('active'):
        try: req('POST',f'/api/v1/workflows/{wid}/activate')
        except urllib.error.HTTPError as e: print('  активация не удалась:',e.read().decode()[:200])
    new=req('GET','/api/v1/workflows/'+wid)
    ok=sha(clean(new))==sha(v['workflow'])
    snap_key(key,msg or 'откат на v%s'%n,force=True)
    return ok
def diff(key,a=None,b=None):
    m=manifest()['versions'][key]
    A=load(key,a or m[-1]['n'])['workflow']
    B=load(key,b)['workflow'] if b else clean(req('GET','/api/v1/workflows/'+ids()[key]))
    an={n['name']:n for n in A['nodes']}; bn={n['name']:n for n in B['nodes']}
    res={'добавлено':[k for k in bn if k not in an],'удалено':[k for k in an if k not in bn],'изменено':[]}
    for k in an:
        if k in bn:
            x=json.dumps({a:b for a,b in an[k].items() if a!='position'},sort_keys=True); y=json.dumps({a:b for a,b in bn[k].items() if a!='position'},sort_keys=True)
            if x!=y: res['изменено'].append(k)
    if json.dumps(A['connections'],sort_keys=True)!=json.dumps(B['connections'],sort_keys=True): res['связи']='изменены'
    return res
def push_all():
    m=manifest()['versions']; done=0
    for key,vs in m.items():
        if key=='registry': continue
        have=set()
        try:
            import pgq; have={int(r['n']) for r in pgq.pg("select n from lego_versions where key=$q$%s$q$"%key) if r.get('n')}
        except Exception: pass
        for v in vs:
            if v['n'] in have: continue
            f=f"{D}/{key}/{v['n']:04d}.json"
            if not os.path.exists(f): continue
            j=json.load(open(f))
            if push(key,v['n'],v,j['workflow'],j.get('active')): done+=1
    return done
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='push-all': print('залито версий:',push_all()); sys.exit(0)
    a=sys.argv[1:]; cmd=a[0] if a else 'help'
    if cmd=='snap':
        msg=a[a.index('-m')+1] if '-m' in a else 'snap'
        print(snap(msg))
    elif cmd=='list':
        m=manifest()
        for k,vs in m['versions'].items():
            if len(a)>1 and a[1]!=k: continue
            print(k); [print('  v%-3d %s  %-12s %s'%(v['n'],v['ts'],v['sha'],v.get('msg',''))) for v in vs[-8:]]
        print('метки:',m['tags'])
    elif cmd=='diff': print(json.dumps(diff(a[1],*(int(x) for x in a[2:4])),ensure_ascii=False,indent=1))
    elif cmd=='rollback':
        ok=rollback(a[1],int(a[2]),'--force' in a); print('откат',a[1],'->v'+a[2],'OK, состояние совпало' if ok else 'ВНИМАНИЕ: состояние не совпало')
    elif cmd=='tag':
        snap('перед меткой '+a[1]); m=manifest(); m['tags'][a[1]]={k:m['versions'][k][-1]['n'] for k in list(keys())+['registry'] if k in m['versions']}; m['tags'][a[1]]['_ts']=time.strftime('%Y-%m-%d %H:%M:%S'); save_mf(m); print(a[1],m['tags'][a[1]])
    elif cmd=='rollback-tag':
        t=manifest()['tags'][a[1]]
        for k,n in t.items():
            if k.startswith('_') or k=='registry': continue
            print(k,'->v',n,rollback(k,n,msg='откат на метку '+a[1]))
        if 'registry' in t: print('реестр: откат вручную: vc.py registry',t['registry'])
    elif cmd=='registry':
        import pgq
        if len(a)==1: print(json.dumps(manifest()['versions'].get('registry',[])[-5:],ensure_ascii=False,indent=1))
        else:
            rows=json.load(open(f'{D}/registry/{int(a[1]):04d}.json')); snap_registry('авто: перед откатом реестра')
            cols=[c for c in rows[0] if c not in ('id','created_at')]
            for r in rows:
                sets=', '.join(f"{c} = {('$q$'+json.dumps(r[c],ensure_ascii=False)+'$q$::jsonb') if isinstance(r[c],(list,dict)) else ('null' if r[c] is None else ('$q$'+str(r[c]).replace('$','')+'$q$'))}" if not isinstance(r[c],bool) else f"{c} = {str(r[c]).lower()}" for c in cols if c!='name')
                print(r['name'],pgq.pg(f"update lego_pipelines set {sets} where name = $q${r['name']}$q$ returning name"))
    else: print(__doc__)
