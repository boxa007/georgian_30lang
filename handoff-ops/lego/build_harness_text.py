import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
# Тест-обвязка ТОЛЬКО для LEGO · text.v56 [std] (ничего не публикует, прод не трогает)
w=WF('LEGO · test harness text.v56',timeout=1500)
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1b3',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-text','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('row','={{ $json.body.row }}','object')],keep=False))
w.add(execwf('Run module','hoSJRUcSr5F1TBvk'))
w.chain('Webhook','Input','Run module')
if __name__=='__main__':
    print(deploy(w,key='harness_text'))
