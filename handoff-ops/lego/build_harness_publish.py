import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
# Тест-обвязка PUBLISH: dry_run ЗАШИТ true, site пустой — записать в WP/Baserow она не может
w=WF('LEGO · test harness publish (только dry-run)',timeout=600)
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1b8',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-publish','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('dry_run','={{ true }}','boolean'),('table_id','dry','string'),('row_id','0','string'),('story','={{ $json.body.input.story }}','object'),('cta','={{ $json.body.input.cta }}','object'),
  ('lang','={{ $json.body.input.lang }}','string'),('image','={{ $json.body.input.image }}','string')],keep=False))
w.add(execwf('Run module','DTk6Kl20d4gqW0do'))
w.chain('Webhook','Input','Run module')
if __name__=='__main__': print(deploy(w,key='harness_publish'))
