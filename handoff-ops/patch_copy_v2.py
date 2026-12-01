import sys,json,re,time,copy
sys.path.insert(0,'/home/user/ops')
from n8n import req
import importlib,disc_nodes; importlib.reload(disc_nodes)
ID='b9crSDPva1ILFdk2'
w=req('GET','/api/v1/workflows/'+ID)
json.dump(w,open(f'/home/user/ops/backups/{ID}_{int(time.time())}_prev2.json','w'),ensure_ascii=False)
nd={n['name']:n for n in w['nodes']}
# 1) Select CTA Variant1: drop the 'original' (like + «Да») category
c=nd['Select CTA Variant1']['parameters']['jsCode']
if "name: 'original'" in c:
    a=c.index("  {\n    name: 'original'"); b=c.index("  {\n    name: 'neutral'")
    assert a<b; c=c[:a]+c[b:]
assert "name: 'original'" not in c
nd['Select CTA Variant1']['parameters']['jsCode']=c
# 2) Render Story Prompt: neutral cta_part2 template, no 'original' rule
asg=nd['Render Story Prompt']['parameters']['assignments']['assignments']; done=0
for x in asg:
    v=x.get('value') or ''
    if 'CTA_PART2 (шаблон)' in v and 'лайк' in v.lower():
        o1="- Если категория «original», сохрани все 4 смысловых шага: благодарность, где продолжение, что делать если комментарий не виден, призыв поставить лайк и написать подтверждающее слово (перевести «Да» на язык вывода).\n"
        o2="«❤️ Спасибо, что дочитали! Если готовы узнать финал, поставьте лайк и напишите «Да» 👇»"
        assert v.count(o1)==1 and v.count(o2)==1,(v.count(o1),v.count(o2))
        v=v.replace(o1,'').replace(o2,"«Продолжение истории — ниже 👇»")
        assert 'лайк' not in v.lower() and '«Да»' not in v
        x['value']=v; done+=1
assert done in (0,1)
# 3) discussion nodes: new prompt + post-ending safety net
nd['Discussion Input']['parameters']['jsCode']=disc_nodes.INPUT_JS
nd['Assemble Outputs2']['parameters']['jsCode']=disc_nodes.MERGE_JS
nd['Discussion Check']['parameters']['jsCode']=disc_nodes.CHECK_JS
# 4) blank line between «ЧАСТЬ 3 — ФИНАЛ» and the link
p=nd['BR Row DONE']['parameters']['jsonBody']
o="comment_text + '\\n' + $('Download"
n="comment_text + '\\n\\n' + $('Download"
if o in p: p=p.replace(o,n)
assert n in p
nd['BR Row DONE']['parameters']['jsonBody']=p
st={k:v for k,v in w['settings'].items() if k in('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
r=req('PUT','/api/v1/workflows/'+ID,{'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':st})
print('updated',r['updatedAt'],'active',r['active'])
