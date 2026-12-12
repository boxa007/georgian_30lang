import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
import json
ids=json.load(open('/home/user/ops/lego/std_ids.json'))
w=WF('LEGO · test harness text.luna6.mp',timeout=1800)
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1c9',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-mp','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('row','={{ $json.body.row }}','object')],keep=False))
w.add(execwf('Run module',ids['text.luna6.mp']))
w.chain('Webhook','Input','Run module')
if __name__=='__main__':
    print(deploy(w,key='harness_mp'))
