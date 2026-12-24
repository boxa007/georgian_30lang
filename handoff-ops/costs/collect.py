"""Пробный сборщик расходов: только читает выполнения n8n, ничего не пишет.
usage: python3 collect.py <workflowId> [n]"""
import json,sys,re
sys.path.insert(0,'/home/user/ops')
from n8n import req
# $ за 1 млн токенов: вход, из кэша, запись в кэш, выход
LLM={'gpt-5.6-luna':(0.20,0.02,0.25,1.20),'gpt-6-luna':(0.10,0.01,0.125,0.50)}
# $ за картинку: (модель, вариант)
IMG={('openai/gpt-image-2.5-flare','low'):0.012,('openai/gpt-image-2.5-flare','medium'):0.047}
def walk(eid,acc,depth=0):
    e=req('GET',f'/api/v1/executions/{eid}?includeData=true')
    nodes={n['name']:n for n in e['workflowData']['nodes']}
    rd=e['data']['resultData']['runData']
    for name,runs in rd.items():
        n=nodes.get(name,{}); p=json.dumps(n.get('parameters',{}),ensure_ascii=False); t=n.get('type','')
        ismodel='api.openai.com' in p or 'api.replicate.com' in p or t.endswith('.openAi') or 'lmChat' in t
        for r in runs:
            sub=(r.get('metadata') or {}).get('subExecution')
            if sub and depth<4: walk(sub['executionId'],acc,depth+1)
            if not ismodel: continue
            found=False
            for out in (r.get('data') or {}).values():
                for o in out:
                    for it in (o or []):
                        j=it.get('json') or {}; b=j.get('body') if isinstance(j.get('body'),dict) else j
                        if not isinstance(b,dict) or not b.get('id'): continue
                        if b.get('usage') and b.get('model'):
                            found=True; acc['llm'][b['id']]=(name,b['model'],b['usage'])
                        elif b.get('metrics') is not None and b.get('model'):
                            found=True
                            if b.get('status')=='succeeded': acc['img'][b['id']]=(name,b['model'],b['metrics'])
                            else: acc['pending'].add(b['id'])
            if not found and ('api.openai.com' in p or t.endswith('.openAi')): acc['nousage'].append(name)
    return e
def article(eid):
    acc={'llm':{},'img':{},'pending':set(),'nousage':[]}
    e=walk(eid,acc)
    rd=e['data']['resultData']['runData']
    q=rd[list(rd)[0]][0]['data']['main'][0][0]['json']; q=q.get('query') or q.get('body') or q
    lines=[];text=img=0.0;unknown=[]
    for name,model,u in acc['llm'].values():
        d=u.get('input_tokens_details') or {}
        cached=d.get('cached_tokens',0); write=d.get('cache_write_tokens',0)
        base=model if model in LLM else next((k for k in LLM if model.startswith(k+'-2')),None)
        if not base: unknown.append(model); continue
        pi,pc,pw,po=LLM[base]
        c=((u['input_tokens']-cached-write)*pi+cached*pc+write*pw+u['output_tokens']*po)/1e6
        text+=c; lines.append((name,model,u['input_tokens'],u['output_tokens'],c))
    for name,model,m in acc['img'].values():
        key=(model,m.get('model_variant'))
        if key not in IMG: unknown.append(f'{model}/{m.get("model_variant")}'); continue
        c=IMG[key]*(m.get('image_output_count') or 1); img+=c; lines.append((name,model,None,None,c))
    return {'exec':eid,'table':q.get('tableId'),'row':q.get('row'),'text':text,'image':img,'lines':lines,
            'unknown':unknown,'not_counted':acc['nousage']}
if __name__=='__main__':
    ex=req('GET',f'/api/v1/executions?workflowId={sys.argv[1]}&status=success&limit={sys.argv[2] if len(sys.argv)>2 else 6}')['data']
    res=[article(x['id']) for x in ex]
    for a in res:
        print(f"table {a['table']} row {a['row']}: текст ${a['text']:.4f} + картинка ${a['image']:.4f} = ${a['text']+a['image']:.4f} | не учтено: {sorted(set(a['not_counted']))} | без цены: {a['unknown']}")
    print('\nпо этапам, первая статья:')
    for l in res[0]['lines']: print('  ',l[0],'|',l[1],'|',l[2],l[3],'| $%.5f'%l[4])
    n=len(res); print(f"\nсреднее по {n}: ${sum(a['text']+a['image'] for a in res)/n:.4f} (текст ${sum(a['text'] for a in res)/n:.4f}, картинка ${sum(a['image'] for a in res)/n:.4f})")
    json.dump(res,open('/home/user/ops/costs/pilot.json','w'),ensure_ascii=False,indent=1)
