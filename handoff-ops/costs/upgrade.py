"""Расширяет workflow расходов: LEGO + Sergey, подзапуски на 3 уровня, ключ из credential self, перенос сегодняшних сумм."""
import json,sys,uuid,copy,os,datetime
sys.path.insert(0,'/home/user/ops')
from n8n import req
c=json.load(open('costs/wf.json')); w=req('GET',f"/api/v1/workflows/{c['id']}")
ws=json.load(open('/tmp/fb/allwf.json'))
ids=json.load(open('/tmp/fb/sel.json'))
ids+=[x['id'] for x in ws if x['active'] and (x['name'].startswith('LEGO · worker') or x['name'].startswith('Sergey 3.0')) and x['id'] not in ids]
# момент, с которого начинался разовый пересчёт: всё раньше уже в today.json
t=os.stat('/tmp/claude-0/-home-user-deepseek/7eb82811-c111-5673-8edd-5872cf099c88/tasks/bj5i6vzuw.output')
start=getattr(t,'st_birthtime',None) or t.st_ctime
SINCE=sys.argv[1]
N={n['name']:n for n in w['nodes']}
cred={'n8nApi':{'id':'GFN6W9BpYwiDbvJ8','name':'self'}}
def apiauth(n):
    n['parameters']['authentication']='predefinedCredentialType'; n['parameters']['nodeCredentialType']='n8nApi'
    n['parameters'].pop('genericAuthType',None); n['credentials']=cred
for k in('Список запусков','Запуск с данными','Данные этапов'): apiauth(N[k])
N['Пайплайны']['parameters']['jsCode']=f'return {json.dumps(ids)}.map(id=>({{json:{{id}}}}));'
js=N['Новые запуски']['parameters']['jsCode']
import re
js=re.sub(r"e\.startedAt>='[^']*'",f"e.startedAt>='{SINCE}'",js).replace('slice(0,10)','slice(0,25)')
N['Новые запуски']['parameters']['jsCode']=js
# уровни подзапусков: 1..3
def subs_js(prev_data,prev_map,level):
    src = "const map=$('Новые запуски').all().map(i=>({parent:i.json.id,id:i.json.id}));" if level==1 else f"const map=$('{prev_map}').all().map(i=>i.json);"
    return src+f'''
const data=$('{prev_data}').all(); const out=[];
data.forEach((it,k)=>{{ const m=map[k]; if(!m||m.skip) return; const rd=it.json.data?.resultData?.runData||{{}};
  for(const runs of Object.values(rd)) for(const r of runs){{ const s=r.metadata?.subExecution; if(s) out.push({{json:{{parent:m.parent,id:String(s.executionId)}}}}); }} }});
// заглушка, чтобы цепочка не обрывалась, когда подзапусков нет
return out.length?out:[{{json:{{parent:map[0].parent,id:map[0].id,skip:true}}}}];'''
base=copy.deepcopy(N['Данные этапов'])
keep=[n for n in w['nodes'] if n['name'] not in('Этапы и подзапуски','Данные этапов') and not n['name'].startswith(('Подзапуски ','Данные подзапусков '))]
chain=[]; prev_data,prev_map='Запуск с данными',None; x0=N['Запуск с данными']['position'][0]
for lv in (1,2,3):
    cn=copy.deepcopy(N['Новые запуски']); cn.update(name=f'Подзапуски {lv}',id=str(uuid.uuid4()),position=[x0+lv*440-220,0]); cn['parameters']={'jsCode':subs_js(prev_data,prev_map,lv)}
    hn=copy.deepcopy(base); hn.update(name=f'Данные подзапусков {lv}',id=str(uuid.uuid4()),position=[x0+lv*440,0])
    keep+= [cn,hn]; chain+=[cn['name'],hn['name']]; prev_data,prev_map=hn['name'],cn['name']
for n in keep:
    if n['name'] in('Посчитать','Таблицы','Поля таблицы','Что записать','Записать в строку'): n['position']=[n['position'][0]+900,0]
calc=next(n for n in keep if n['name']=='Посчитать')['parameters']
j=calc['jsCode']
a=j.index("const map=$('Этапы и подзапуски')"); b=j.index('const touched=')
j=j[:a]+'''const groups={};
const add=(parent,own,e)=>{ (groups[parent]=groups[parent]||[]).push({own,e}); };
const roots=$('Новые запуски').all().map(i=>i.json.id);
$('Запуск с данными').all().forEach((it,k)=>add(roots[k],true,it.json));
for(const lv of [1,2,3]){ const map=$('Подзапуски '+lv).all().map(i=>i.json);
  $('Данные подзапусков '+lv).all().forEach((it,k)=>{ const m=map[k]; if(m&&!m.skip) add(m.parent,false,it.json); }); }
'''+j[b:]
j=j.replace("'gpt-6.1-sol':[2,0.1,2.5,10]","'gpt-6.1-sol':[2,0.1,2.5,10],'gpt-6.2-sol':[2,0.1,2.5,10]")
calc['jsCode']=j
con={k:v for k,v in w['connections'].items() if k not in('Этапы и подзапуски','Данные этапов','Запуск с данными')}
seq=['Запуск с данными']+chain+['Посчитать']
for p,q in zip(seq,seq[1:]): con[p]={'main':[[{'node':q,'type':'main','index':0}]]}
calc['jsCode']=calc['jsCode'].replace('Date.now()-t>30*864e5','Date.now()-t>5*864e5')
rows=json.load(open('costs/today.json'))
state={'global':{'done':{},'rows':{f"{r['table']}:{r['row']}":{k:r[k] for k in('text','image','runs','unknown')} for r in rows}}}
req('PUT',f"/api/v1/workflows/{c['id']}",{'name':w['name'],'nodes':keep,'connections':con,'settings':{'executionOrder':'v1','timezone':'Europe/Istanbul'},'staticData':state})
a=req('GET',f"/api/v1/workflows/{c['id']}")
sd=a.get('staticData') or {}; sd=json.loads(sd) if isinstance(sd,str) else sd
print('pipelines',len(ids),'nodes',len(a['nodes']),'seeded rows',len((sd.get('global') or {}).get('rows',{})))
print('activate',req('POST',f"/api/v1/workflows/{c['id']}/activate",{}).get('active'))
