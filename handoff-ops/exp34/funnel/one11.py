import os,sys,json,re,time,threading,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
import br_write
KEY=os.environ['GKEY']; D='/home/user/ops/exp34/funnel/'
S=open(D+'prompt_v7_system.txt',encoding='utf-8').read(); U=open(D+'prompt_v7_user.txt',encoding='utf-8').read()
src={d:br_write.br_call('GET',f'rows/table/975/{d}/?user_field_names=true')['body']['text-orig'] for d in (5346,5382,5294)}
def run(model,did):
    body={'systemInstruction':{'parts':[{'text':S}]},'contents':[{'role':'user','parts':[{'text':U.replace('{DONOR}',src[did])}]}],'generationConfig':{'maxOutputTokens':20000,'thinkingConfig':{'thinkingLevel':'low'}}}
    t=time.time(); d=None
    for i in range(5):
        try:
            r=urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',data=json.dumps(body).encode(),headers={'x-goog-api-key':KEY,'Content-Type':'application/json'})
            d=json.loads(urllib.request.urlopen(r,timeout=600).read()); break
        except urllib.error.HTTPError as e:
            err=e.read().decode()[:200]; d={'err':f'{e.code} {err}'}; time.sleep(20)
        except Exception as e: d={'err':str(e)[:200]}; time.sleep(20)
    try:
        tx=''.join(p.get('text','') for p in d['candidates'][0]['content']['parts']); u=d['usageMetadata']
    except Exception: print(model,did,'ERR',str(d)[:300]); return
    st=re.sub(r'<card>.*?</card>','',tx,flags=re.S).strip()
    open(D+f'story11{model.replace("gemini-","")}_{did}.txt','w',encoding='utf-8').write(st)
    parts=re.split(r'=== ЧАСТЬ \d ===',st)
    print(model,did,round(time.time()-t),'s in',u.get('promptTokenCount'),'out',u.get('candidatesTokenCount'),'think',u.get('thoughtsTokenCount'),[len(p) for p in parts],flush=True)
th=[threading.Thread(target=run,args=(m,d)) for m in ('gemini-4-hydrogen','gemini-4-neon') for d in src]
[x.start() for x in th]; [x.join() for x in th]
