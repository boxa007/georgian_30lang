import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
# Тест-обвязка ТОЛЬКО для LEGO · cta.da [std] (ничего не публикует, прод не трогает)
w=WF('LEGO · test harness cta.da')
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1b2',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-cta-da','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('story','={{ $json.body.input.story }}','object'),('lang','={{ $json.body.input.lang }}','string'),('mode','={{ $json.body.input.mode }}','string')],keep=False))
w.add(execwf('Run module','ELbH8kWk24CS6S6E'))
w.chain('Webhook','Input','Run module')
if __name__=='__main__':
    print(deploy(w,key='harness_cta_da'))
