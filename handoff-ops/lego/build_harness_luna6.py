import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
# Тест-обвязка ТОЛЬКО для LEGO · text.luna6 [std] (ничего не публикует)
w=WF('LEGO · test harness text.luna6',timeout=1500)
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1b5',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-luna6','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('row','={{ $json.body.row }}','object')],keep=False))
w.add(execwf('Run module','5dOvUkfzzD3mSOkR'))
w.chain('Webhook','Input','Run module')
if __name__=='__main__':
    print(deploy(w,key='harness_luna6'))
