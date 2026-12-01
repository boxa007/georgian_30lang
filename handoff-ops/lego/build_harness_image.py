import sys; sys.path.insert(0,'/home/user/ops/lego')
from lib import *
# Тест-обвязка IMAGE ТОЛЬКО для проверки маршрутизации и валидации: image_url/text зашиты пустыми, до Replicate дойти нельзя
w=WF('LEGO · test harness image (без генерации)')
w.add({'name':'Webhook','type':'n8n-nodes-base.webhook','typeVersion':2,'webhookId':'7d2c0000-0000-4000-8000-00000000a1b7',
  'parameters':{'httpMethod':'POST','path':'lego-std-test-image','responseMode':'lastNode','responseData':'firstEntryJson','options':{}}})
w.add(setn('Input',[('mode','={{ $json.body.input.mode }}','string'),('ratio','={{ $json.body.input.ratio }}','string'),('row_id','test_0','string'),('image_url','','string'),('text','','string'),('prompts_table','','string')],keep=False))
w.add(execwf('Run module','PvoCzJjWUY2e4ccv'))
w.chain('Webhook','Input','Run module')
if __name__=='__main__': print(deploy(w,key='harness_image'))
