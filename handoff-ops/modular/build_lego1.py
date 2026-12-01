# LEGO этап 1: модули TEXT (text.v56, text.luna6) + оркестратор-скелет.
# Только НОВЫЕ workflow «LEGO · …». Источники b9cr / oWsr читаются GET-ом, не меняются.
# Запуск: python3 build_lego1.py  (повторный запуск: бэкап + PUT своих workflow по id из lego_ids.json)
import sys,json,copy,uuid,os,time
sys.path.insert(0,'/home/user/ops'); sys.path.insert(0,'/home/user/ops/fbr/v2')
from n8n import req
from common import code,subtrig,check
D='/home/user/ops/modular'; IDS=D+'/lego_ids.json'
import gen5
TEXT_KEEP=[k for k in gen5.KEEP[:gen5.KEEP.index('Assemble Base')]]   # Row Source … Quality Fail
LUNA_NEW=['Two Items','Two Drafts','Any draft?','Facts Pre','Choose Draft','Final Apply','Fact Editor','Fact Apply','Edit changed?','Keep Judge','Keep Apply','Story Writer B','Pick Input','Two drafts?','Pick Judge','Pick Apply','Plan Split','Language OK?','Story Writer Fallback 5.6','Shape Fallback','Plan Split Fallback','Logic Input','Logic Editor','Editor Apply']
SKIP={'Restore Story'}   # повторная публикация из story_json — не часть генерации текста
FIELDS=['headline','hero_name','part1','part2','part3','part4','cta_part1','cta_part2','part2_label','part3_label','part4_label','final_badge','final_title','final_lead','final_quote','final_button','final_note']

IN_JS="""// LEGO вход: {row} (строка Baserow как в генераторе). t0 — для meta.duration_s
const j = $input.first().json || {};
const row = j.row || j.body?.row || null;
if (!row || typeof row !== 'object') throw new Error('LEGO text: нет входа {row}');
return [{ json: { t0: Date.now(), row } }];"""
EF46_JS="// как в генераторе: Edit Fields4 читает nanobanana отсюда\nreturn [{json:{...$input.first().json.row, nanobanana:''}, pairedItem:{item:0}}];"
def out_js(mod,default_model):
    return f"""// LEGO выход по контракту: {{ok, story, meta}}
const s = $json || {{}};
const F = {json.dumps(FIELDS)};
const story = {{}};
for (const f of F) story[f] = (s[f] === undefined || s[f] === null) ? '' : s[f];
const need = ['headline','part1','part2','part3','part4'];
const empty = need.filter(f => !String(story[f] || '').trim());
let t0 = 0; try {{ t0 = $('LEGO In').first().json.t0; }} catch (e) {{}}
return [{{ json: {{
  ok: empty.length === 0,
  story,
  meta: {{
    module: '{mod}',
    model: s.writer_model || s._model || '{default_model}',
    duration_s: t0 ? Math.round((Date.now() - t0) / 100) / 10 : null,
    error: empty.length ? ('пустые поля: ' + empty.join(', ')) : null,
    lang_key: s.lang_key || null,
    check_attempt: s.check_attempt ?? null,
    parse_mode: s.parse_mode || null
  }}
}} }}];"""
def fail_js(mod,default_model):
    return f"""// LEGO выход при ошибке (вместо Decide Fail Status генератора)
const j = $json || {{}};
let msg = j.error;
if (msg && typeof msg === 'object') msg = msg.message || JSON.stringify(msg);
msg = String(msg || j.message || j.check_issues && JSON.stringify(j.check_issues) || 'неизвестная ошибка').slice(0, 800);
let t0 = 0; try {{ t0 = $('LEGO In').first().json.t0; }} catch (e) {{}}
return [{{ json: {{ ok: false, story: null, meta: {{ module: '{mod}', model: '{default_model}', duration_s: t0 ? Math.round((Date.now() - t0) / 100) / 10 : null, error: msg, failed_at: $prevNode?.name || null }} }} }}];"""

def build_text(src,mod,extra,default_model):
    w=req('GET','/api/v1/workflows/'+src)
    nd={n['name']:copy.deepcopy(n) for n in w['nodes']}
    KEEP=[k for k in TEXT_KEEP if k in nd and k not in SKIP]+[k for k in extra if k in nd]
    nodes=[]
    for k in KEEP:
        n=nd[k]
        if 'webhookId' in n: n['webhookId']=str(uuid.uuid4())   # не делить webhookId (Wait) с исходником
        nodes.append(n)
    conns={}
    for k,v in w['connections'].items():
        if k not in KEEP: continue
        outs=[]
        for o in v.get('main',[]):
            lst=[]
            for c in (o or []):
                if c['node'] in KEEP: lst.append(c)
                elif c['node']=='Decide Fail Status': lst.append({'node':'LEGO Fail','type':'main','index':0})
                elif c['node']=='Assemble Base': lst.append({'node':'LEGO Out','type':'main','index':0})
            outs.append(lst)
        conns[k]={'main':outs}
    nodes+=[subtrig('Start',-800,0),
            code('LEGO In',IN_JS,-600,0),
            code('Edit Fields46',EF46_JS,-400,0),
            code('LEGO Out',out_js(mod,default_model),9000,0),
            code('LEGO Fail',fail_js(mod,default_model),9000,400),
            {'name':'Sticky LEGO','type':'n8n-nodes-base.stickyNote','typeVersion':1,'position':[-820,-300],
             'parameters':{'width':520,'height':220,'content':f'## LEGO · {mod}\nКопия узлов текста из {src} (логика не менялась).\nВход: {{row}} → выход {{ok, story, meta}}.\nБез Assemble Base / блока споров / вёрстки / публикации.\nВызывать только через Execute Workflow.'}}]
    conns['Start']={'main':[[{'node':'LEGO In','type':'main','index':0}]]}
    conns['LEGO In']={'main':[[{'node':'Edit Fields46','type':'main','index':0}]]}
    conns['Edit Fields46']={'main':[[{'node':'Row Source','type':'main','index':0}]]}
    # как в gen5/luna6_dry: Row Source → Edit Fields4 → Edit Fields1 (картинки/Limit генератора пропущены)
    conns['Row Source']={'main':[[{'node':'Edit Fields4','type':'main','index':0}],[{'node':'LEGO Fail','type':'main','index':0}]]}
    conns['Edit Fields4']={'main':[[{'node':'Edit Fields1','type':'main','index':0}]]}
    return {'name':f'LEGO · {mod}','nodes':nodes,'connections':conns,
            'settings':{'executionOrder':'v1','executionTimeout':1200,'callerPolicy':'workflowsFromSameOwner'}},KEEP,w['updatedAt']

ORCH_CFG_JS="""// читает тип из тела запроса и строит SQL к lego_pipelines (только чтение)
const b = $json.body || {};
const name = String(b.type || '').trim();
if (!name) throw new Error('нужно поле type (имя строки lego_pipelines)');
if (!b.row || typeof b.row !== 'object') throw new Error('нужно поле row (строка Baserow)');
const q = "'" + name.replace(/'/g, "''") + "'";
return [{ json: { sql: 'select name, text_module_wf_id, cta_mode, image_module, image_ratio, format, publish, note from lego_pipelines where name = ' + q + ' limit 1', type: name } }];"""
ORCH_PREP_JS="""// конфиг типа + строка → вход модуля TEXT
const cfg = $input.first().json;
if (!cfg || !cfg.text_module_wf_id) throw new Error('тип не найден в lego_pipelines или пуст text_module_wf_id: ' + $('Cfg SQL').first().json.type);
return [{ json: { row: $('Webhook').first().json.body.row, cfg } }];"""
ORCH_RES_JS="""// ответ теста: конфиг типа + результат модуля TEXT
const t = $('TEXT module').first().json || {};
return [{ json: { type: $('Prep').first().json.cfg.name, cfg: $('Prep').first().json.cfg, text: t, ok: t.ok === true } }];"""
def build_orch():
    PG={'postgres':{'id':'r1ms6ufD2FlUoEjy','name':'Dispatcher DB (postgres)'}}
    nodes=[
     {'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':str(uuid.uuid4()),
      'parameters':{'httpMethod':'POST','path':'lego-orch-test','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}},
     code('Cfg SQL',ORCH_CFG_JS,220,0),
     {'name':'Read lego_pipelines','type':'n8n-nodes-base.postgres','typeVersion':2.5,'position':[440,0],'credentials':PG,
      'parameters':{'operation':'executeQuery','query':'={{ $json.sql }}','options':{}},'alwaysOutputData':True},
     code('Prep',ORCH_PREP_JS,660,0),
     {'name':'TEXT module','type':'n8n-nodes-base.executeWorkflow','typeVersion':1.2,'position':[880,0],'onError':'continueRegularOutput',
      'parameters':{'source':'database','workflowId':{'__rl':True,'value':'={{ $json.cfg.text_module_wf_id }}','mode':'id'},'mode':'once','options':{'waitForSubWorkflow':True}}},
    ]
    x=1100
    for nm,txt in [('CTA (stub)','CTA: следующий этап (cta_mode из lego_pipelines). Сейчас — заглушка, данные проходят насквозь.'),
                   ('IMAGE (stub)','IMAGE: следующий этап (image_module, image_ratio). Сейчас — заглушка.'),
                   ('LAYOUT (stub)','LAYOUT: следующий этап (format) + layout_test. Сейчас — заглушка.'),
                   ('PUBLISH (stub)','PUBLISH: следующий этап (publish). Сейчас — заглушка, НИЧЕГО не публикует.')]:
        nodes.append({'name':nm,'type':'n8n-nodes-base.noOp','typeVersion':1,'position':[x,0],'notes':txt,'notesInFlow':True,'parameters':{}}); x+=220
    nodes.append(code('Result',ORCH_RES_JS,x,0))
    nodes.append({'name':'Sticky','type':'n8n-nodes-base.stickyNote','typeVersion':1,'position':[0,-320],'parameters':{'width':700,'height':260,
      'content':'## LEGO · orchestrator (test)\nТолько для тестов. POST /webhook/lego-orch-test {type, row}\n→ lego_pipelines(name=type) → Execute Workflow text_module_wf_id (ждёт) → JSON.\nCTA / IMAGE / LAYOUT / PUBLISH — заглушки, следующий этап.\nНичего не пишет в WP/FB/Baserow.'}})
    order=['Webhook','Cfg SQL','Read lego_pipelines','Prep','TEXT module','CTA (stub)','IMAGE (stub)','LAYOUT (stub)','PUBLISH (stub)','Result']
    conns={a:{'main':[[{'node':b,'type':'main','index':0}]]} for a,b in zip(order,order[1:])}
    return {'name':'LEGO · orchestrator (test)','nodes':nodes,'connections':conns,'settings':{'executionOrder':'v1','executionTimeout':1500}}

def upsert(key,wf,ids):
    check(wf['nodes'])
    if key in ids:
        wid=ids[key]; cur=req('GET','/api/v1/workflows/'+wid)
        assert cur['name'].startswith('LEGO · '), cur['name']
        json.dump(cur,open(f"/home/user/ops/backups/{wid}_{int(time.time())}_lego_pre.json",'w'),ensure_ascii=False)
        req('PUT','/api/v1/workflows/'+wid,wf)
    else:
        wid=req('POST','/api/v1/workflows',wf)['id']; ids[key]=wid
    json.dump(ids,open(IDS,'w'),indent=1)
    return wid

if __name__=='__main__':
    ids=json.load(open(IDS)) if os.path.exists(IDS) else {}
    info={}
    wf,K,u=build_text('b9crSDPva1ILFdk2','text.v56',[],'gpt-5.6-luna'); info['v56']=(len(K),u)
    upsert('text.v56',wf,ids)
    wf,K,u=build_text('oWsrehUhpezu7SMu','text.luna6',LUNA_NEW,'gpt-6-luna'); info['luna6']=(len(K),u)
    upsert('text.luna6',wf,ids)
    wf=build_orch(); wid=upsert('orchestrator',wf,ids)
    for k in ['text.v56','text.luna6','orchestrator']:
        try: req('POST',f"/api/v1/workflows/{ids[k]}/activate"); print(k,ids[k],'active')
        except Exception as e: print(k,ids[k],'activate fail',str(e)[:200])
    print(info)
