import sys,json,subprocess
sys.path.insert(0,'/home/user/ops')
from llm import LLM,text
from pgq import pg
D='/home/user/ops/cta/v13/'
langs=json.loads(subprocess.check_output(['node',D+'uibody.js','langs']))
dic=json.load(open(D+'dict.json'))
ru1=pg("select title,body from cta_variants where nr=1 and lang='ru'")[0]
have={(r['lang'],r['mode']) for r in pg("select lang,mode from cta_ui") if "lang" in r}
tot=0; rows=[]; log=[]
with LLM() as L:
  for lang in langs:
    for mode in ['comments','page']:
      if (lang,mode) in have: continue
      ok=None
      for attempt in range(2):
        b=json.loads(subprocess.check_output(['node',D+'uibody.js','body',lang,mode]))
        r=L.call(b); u=r.get('usage',{}); c=u.get('input_tokens',0)*0.1e-6+u.get('output_tokens',0)*0.5e-6; tot+=c
        try: j=json.loads(text(r)); ui=j.get('ui',j)
        except Exception: ui=None
        if ui is None: continue
        src='llm'
        if mode=='comments' and lang in dic:
            ui=dict(ui); ui.update(dic[lang]); src='dict+llm'
            if lang=='ru': ui['title']=ru1['title']; ui['body']=ru1['body']; src='dict'
        ok=json.loads(subprocess.run(['node',D+'uibody.js','check',lang,mode],input=json.dumps(ui),capture_output=True,text=True).stdout)
        if ok: break
        log.append((lang,mode,'invalid',json.dumps(ui,ensure_ascii=False)[:400]))
      print(lang,mode,'OK' if ok else 'FAIL',round(c,5))
      if ok: rows.append((lang,mode,ok,src))
vals=','.join("('%s','%s','%s'::jsonb,'%s')"%(l,m,json.dumps(u,ensure_ascii=False).replace("'","''"),s) for l,m,u,s in rows)
if vals: print(pg("insert into cta_ui(lang,mode,labels,src) values "+vals+" on conflict do nothing returning lang"))
print('total $%.4f'%tot); json.dump(log,open(D+'prefill_log.json','w'),ensure_ascii=False,indent=1)
for x in log: print(x)
