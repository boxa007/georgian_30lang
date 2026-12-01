import sys,json,copy,re; sys.path.insert(0,'/home/user/ops/lego'); sys.path.insert(0,'/home/user/ops')
from lib import *
import build_text as BT
from n8n import req
LIVE=req('GET','/api/v1/workflows/oWsrehUhpezu7SMu')   # актуальная v20f; модуль пересобирается при любом изменении
json.dump(LIVE,open('/home/user/ops/lego/src/oWsr_live.json','w'),ensure_ascii=False)
N={n['name']:n for n in LIVE['nodes']}
F6=['plan']+BT.F
MIN=BT.MIN
SCHEMA6=json.dumps({'type':'object','properties':{k:({'type':'string','minLength':MIN[k]} if k in MIN else {'type':'string'}) for k in F6},'required':F6,'additionalProperties':False})
REMOVE={'Prompt','Story Writer','Retry limit?','Wait limit','Completed?','Msg writer','Parse story'}

def keepnode(name):
    n=copy.deepcopy(N[name]); 
    for k in ('id','webhookId','position'): n.pop(k,None)
    return n
def norm(name):
    return setn(name,[('output',"={{ ($json.output||[]).map(o => (o && o.type==='message') ? ({...o, content:(o.content||[]).map(c => (c && c.text!==null && typeof c.text==='object') ? ({...c, text:JSON.stringify(c.text)}) : c)}) : o) }}",'array')])
def fb_ai(name):
    return openai(name,'={{ $json.fbody.model }}','={{ $json.fbody.input[0].content }}','={{ $json.fbody.input[1].content }}',
      schema='={{ JSON.stringify($json.fbody.text.format.schema) }}',schema_name='facts',max_tokens='={{ $json.fbody.max_output_tokens }}',
      effort="={{ $json.fbody.reasoning?.effort || 'medium' }}",err='continueRegularOutput',tries=2,timeout=300000)
RP="$('Render Story Prompt').first().json"

def build():
    w=BT.build('LEGO · text.luna6 [std]','text.luna6','gpt-6-luna')
    # переименовать In → Edit Fields4 (так его читают Code-ноды v20f)
    s=json.dumps(w.nodes,ensure_ascii=False).replace("$('In')","$('Edit Fields4')").replace('"name": "In"','"name": "Edit Fields4"')
    w.nodes=json.loads(s)
    c=json.dumps(w.conn,ensure_ascii=False).replace('"In"','"Edit Fields4"'); w.conn=json.loads(c)
    # убрать однопроходного писателя v56
    w.nodes=[n for n in w.nodes if n['name'] not in REMOVE]
    w.conn={a:{'main':[[t for t in o if t['node'] not in REMOVE] for o in v['main']]} for a,v in w.conn.items() if a not in REMOVE}
    w.conn['Input OK?']['main'][0]=[]
    # промпт v20f (Set из живой связки, ссылки на CTA-сид и Edit Fields4 приведены)
    rp=keepnode('Render Story Prompt')
    for a in rp['parameters']['assignments']['assignments']: a['value']=BT.fixref(a['value']).replace("$('In')","$('Edit Fields4')")
    w.add(rp)
    w.add(openai('Story Writer 3 Parts2','gpt-6-luna',"={{ $json.system_prompt }}","={{ $json.user_prompt }}",schema=SCHEMA6,schema_name='story_parts',max_tokens=32000,err='continueRegularOutput',tries=2,timeout=600000))
    w.add(norm('Norm writer'))
    for k in ['Two Drafts','Any draft?','Choose Draft','Language OK?','Need 2nd?','Draft B','Valid B?','Choose Final']: w.add(keepnode(k))
    w.add(fb_ai('Facts Pre')); w.add(norm('Norm facts'))
    w.add(openai('Writer B2','gpt-6-luna',"={{ "+RP+".system_prompt }}","={{ "+RP+".user_prompt }}",schema=SCHEMA6,schema_name='story_parts',max_tokens=32000,err='continueRegularOutput',tries=2,timeout=600000))
    w.add(norm('Norm writer B'))
    w.add(fb_ai('Facts B')); w.add(norm('Norm facts B'))
    w.add(openai('Story Writer Fallback 5.6','gpt-5.6-luna',"={{ "+RP+".system_prompt }}","={{ "+RP+".user_prompt }}",schema=SCHEMA6,schema_name='story_parts',max_tokens=16000,err='continueErrorOutput',tries=5,timeout=600000))
    w.add(norm('Norm fallback'))
    for k in ['Shape Fallback','Plan Split Fallback','Seam Lint']:
        n=keepnode(k); w.add(n)
    w.add(setn('Parse story',[('s','={{ JSON.parse($json.message.content) }}','object')],keep=False,err='continueErrorOutput'))
    # Code-ноды v20f остаются Code: добавить пометку-обоснование
    WHY={'Two Drafts':'разбор двух черновиков, отбраковка (обрыв, короткие части, чужие буквы), сборка запросов проверки фактов и выбора начала',
     'Choose Draft':'сведение ответов проверки фактов в выбор черновика/правок (подсчёт грубых ошибок, цитаты-правки)','Draft B':'разбор второго черновика и сборка запроса фактов',
     'Choose Final':'выбор лучшего из двух черновиков по взвешенным ошибкам и подмена цитат','Seam Lint':'линтер швов текста: регулярные чистки кавычек/тире/пустых реплик по всему тексту',
     'Shape Fallback':'приведение ответа запасного писателя к message.content (оставлен как в v20f)','Plan Split Fallback':'отделение плана и расчёт доли чужих письменностей по алфавитам'}
    for n in w.nodes:
        if n['type'].endswith('.code') and n['name'] in WHY:
            JS_LOG.append((n['name'],WHY[n['name']])); n['parameters']['jsCode']='// JS-ИСКЛЮЧЕНИЕ: '+WHY[n['name']]+'\n'+n['parameters']['jsCode']
    for n in w.nodes: n['id']=n.get('id') or str(uuid.uuid4())
    ok=lambda a,b,o=0: w.link(a,b,o)
    ok('Input OK?','Render Story Prompt',0)
    ok('Render Story Prompt','Story Writer 3 Parts2')
    ok('Story Writer 3 Parts2','Norm writer'); ok('Story Writer 3 Parts2','Norm writer',1); ok('Norm writer','Two Drafts'); ok('Two Drafts','Any draft?')
    ok('Any draft?','Facts Pre',0); ok('Any draft?','Story Writer Fallback 5.6',1)
    ok('Facts Pre','Norm facts'); ok('Norm facts','Choose Draft'); ok('Choose Draft','Language OK?',0); ok('Choose Draft','Fail',1)
    ok('Language OK?','Need 2nd?',0); ok('Language OK?','Story Writer Fallback 5.6',1)
    ok('Need 2nd?','Writer B2',0); ok('Need 2nd?','Seam Lint',1)
    ok('Writer B2','Norm writer B'); ok('Norm writer B','Draft B'); ok('Draft B','Valid B?')
    ok('Valid B?','Facts B',0); ok('Valid B?','Seam Lint',1)
    ok('Facts B','Norm facts B'); ok('Norm facts B','Choose Final'); ok('Choose Final','Seam Lint',0); ok('Choose Final','Fail',1)
    ok('Story Writer Fallback 5.6','Norm fallback',0); ok('Story Writer Fallback 5.6','Fail',1)
    ok('Norm fallback','Shape Fallback'); ok('Shape Fallback','Plan Split Fallback',0); ok('Shape Fallback','Fail',1)
    ok('Plan Split Fallback','Seam Lint',0); ok('Plan Split Fallback','Fail',1)
    ok('Seam Lint','Parse story',0); ok('Seam Lint','Fail',1)
    ok('Parse story','Story',0); ok('Parse story','Fail',1)
    # ссылки только на существующие ноды
    names={n['name'] for n in w.nodes}
    for n in w.nodes:
        bad=[r for r in re.findall(r"\$\('([^']+)'\)",json.dumps(n['parameters'],ensure_ascii=False)) if r not in names]
        assert not bad,(n['name'],bad)
    return w
if __name__=='__main__':
    w=build()
    for n in w.nodes: assert n['name'] in {x['name'] for x in w.nodes}
    print(deploy(w,key='text.luna6'))
