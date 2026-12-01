import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
ids=json.load(open('/home/user/ops/lego/std_ids.json')) if False else __import__('json').load(open('/home/user/ops/lego/std_ids.json'))
# Тест-обвязка воркера: publish=dry и tableId зашиты («dry0» — несуществующая таблица, запись статуса уйдёт в 404, прод не затрагивается)
w=WF('LEGO · test harness worker (dry, без записи в прод)',1500)
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1e1',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-worker','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('type','={{ $json.body.type }}','string'),('tableId','dry0','string'),('row','0','string'),('publish','dry','string'),('quality','','string'),
  ('site','={{ $json.body.site }}','object'),('row_data','={{ $json.body.row_data }}','object')],keep=False))
w.add(execwf('Run worker',ids['worker']))
w.chain('Webhook','Input','Run worker')
if __name__=='__main__': print(deploy(w,key='harness_worker'))
