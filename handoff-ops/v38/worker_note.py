import json,uuid,sys
sys.path.insert(0,'/home/user/ops')
from n8n import req
from pgq import pg
ids=json.load(open('/home/user/ops/v38/ids.json'))
w=req('GET','/api/v1/workflows/'+ids['worker']); N={n['name']:n for n in w['nodes']}; con=w['connections']
if 'Пометка 3.8' not in N:
    src=N['Restore row (dry)']; pos=N['Result']['position']
    cond=copy=None
    iff={'id':str(uuid.uuid4()),'name':'Старый метод был?','type':'n8n-nodes-base.if','typeVersion':2.2,'position':[pos[0]-440,pos[1]+240],'parameters':{'conditions':{'options':{'caseSensitive':True,'typeValidation':'loose','version':2},'combinator':'and','conditions':[{'id':str(uuid.uuid4()),'leftValue':"={{ !!$('CTA Prep').first().json.story.fallback_note }}",'rightValue':'','operator':{'type':'boolean','operation':'true','singleValue':True}}]},'options':{}}}
    note=json.loads(json.dumps(src)); note.update(id=str(uuid.uuid4()),name='Пометка 3.8',position=[pos[0]-220,pos[1]+240],onError='continueRegularOutput')
    note['parameters']['jsonBody']="={{ JSON.stringify({ error: $('CTA Prep').first().json.story.fallback_note }) }}"
    w['nodes']+=[iff,note]
    moved=0
    for name,c in con.items():
        for outs in c['main']:
            for t in outs or []:
                if t['node']=='Result' and name in('Restore row (dry)','Dry run?'): t['node']=iff['name']; moved+=1
    assert moved==2
    con[iff['name']]={'main':[[{'node':'Пометка 3.8','type':'main','index':0}],[{'node':'Result','type':'main','index':0}]]}
    con['Пометка 3.8']={'main':[[{'node':'Result','type':'main','index':0}]]}
st={k:v for k,v in w['settings'].items() if k in('executionOrder','errorWorkflow','executionTimeout','timezone','callerPolicy')}
req('PUT','/api/v1/workflows/'+ids['worker'],{'name':w['name'],'nodes':w['nodes'],'connections':con,'settings':st})
print('worker active',req('GET','/api/v1/workflows/'+ids['worker'])['active'])
# строки без URL тоже берём
print(pg("update lego_pipelines set required_fields=(select required_fields from lego_pipelines where name='lego-3.6-da'), api_filters=replace(api_filters,'&filter__URL__not_empty=','') where name like 'lego-3.8%' returning name"))
