import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
# Тест-обвязка ТОЛЬКО для LEGO · layout [std] (ничего не публикует)
w=WF('LEGO · test harness layout',timeout=600)
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1b6',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-layout','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('story','={{ $json.body.input.story }}','object'),('cta','={{ $json.body.input.cta }}','object'),('lang','={{ $json.body.input.lang }}','string'),('part4_url','={{ $json.body.input.part4_url }}','string'),('part13_url','={{ $json.body.input.part13_url }}','string')],keep=False))
w.add(execwf('Run module','oYfcY9kK92NdGxOz'))
w.chain('Webhook','Input','Run module')
if __name__=='__main__':
    print(deploy(w,key='harness_layout'))
