# Port the discussion block («Одни скажут / Другие возразят», no «лайк/Да») from b9crSDPva1ILFdk2 into another generator, in place.
import sys,json,copy,uuid,time
sys.path.insert(0,'/home/user/ops')
from n8n import req
import importlib,disc_nodes; importlib.reload(disc_nodes)
from disc_nodes import build_nodes,CONN
def port(ID,apply=False):
    w=req('GET','/api/v1/workflows/'+ID); upd=w['updatedAt']
    json.dump(w,open(f'/home/user/ops/backups/{ID}_{int(time.time())}_predisc.json','w'),ensure_ascii=False)
    nodes=w['nodes']; conns=w['connections']; nd={n['name']:n for n in nodes}
    assert 'Discussion Input' not in nd, 'already ported'
    base=nd['Assemble Outputs2']; x,y=base['position']; base['name']='Assemble Base'
    for k,v in conns.items():
        for out in v.get('main',[]):
            for c in (out or []):
                if c['node']=='Assemble Outputs2': c['node']='Assemble Base'
    old=conns.pop('Assemble Outputs2'); err=old['main'][1] if len(old['main'])>1 else []
    conns['Assemble Base']={'main':[[{'node':'Discussion Input','type':'main','index':0}],err]}
    new=build_nodes(x,y,{'id':'LxJl5BNYD3w1oDoL','name':'Sergey_api'})
    for n in new: n['id']=str(uuid.uuid4())
    nodes+=new; conns.update(copy.deepcopy(CONN))
    conns['Assemble Outputs2']={'main':[old['main'][0],err]}
    nd={n['name']:n for n in nodes}
    # Select CTA Variant1: drop 'original' (like + «Да»)
    c=nd['Select CTA Variant1']['parameters']['jsCode']
    a=c.index("  {\n    name: 'original'"); b=c.index("  {\n    name: 'neutral'"); assert a<b
    nd['Select CTA Variant1']['parameters']['jsCode']=c[:a]+c[b:]
    # Render Story Prompt: neutral cta_part2
    done=0
    for it in nd['Render Story Prompt']['parameters']['assignments']['assignments']:
        v=it.get('value') or ''
        if 'CTA_PART2 (шаблон)' in v and 'лайк' in v.lower():
            o1="- Если категория «original», сохрани все 4 смысловых шага: благодарность, где продолжение, что делать если комментарий не виден, призыв поставить лайк и написать подтверждающее слово (перевести «Да» на язык вывода).\n"
            o2="«❤️ Спасибо, что дочитали! Если готовы узнать финал, поставьте лайк и напишите «Да» 👇»"
            assert v.count(o1)==1 and v.count(o2)==1,(v.count(o1),v.count(o2))
            v=v.replace(o1,'').replace(o2,"«Продолжение истории — ниже 👇»")
            assert 'лайк' not in v.lower() and '«Да»' not in v
            it['value']=v; done+=1
    assert done==1
    p=nd['BR Row DONE']['parameters']['jsonBody']
    o="comment_text + '\\n' + $('Download"; n2="comment_text + '\\n\\n' + $('Download"
    assert o in p; nd['BR Row DONE']['parameters']['jsonBody']=p.replace(o,n2)
    st={k:v for k,v in w['settings'].items() if k in('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
    if not apply: print('dry ok',ID,len(nodes)); return
    assert req('GET','/api/v1/workflows/'+ID)['updatedAt']==upd,'changed meanwhile'
    r=req('PUT','/api/v1/workflows/'+ID,{'name':w['name'],'nodes':nodes,'connections':conns,'settings':st})
    print('updated',ID,r['updatedAt'],'active',r['active'])
if __name__=='__main__':
    for i in sys.argv[2:]: port(i,sys.argv[1]=='apply')
