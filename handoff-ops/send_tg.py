import sys,json,urllib.request
u=json.load(open('/home/user/ops/ops_tg.json'))['url']
t=sys.stdin.read()
r=urllib.request.Request(u,data=json.dumps({'text':t}).encode(),headers={'Content-Type':'application/json'},method='POST')
print(urllib.request.urlopen(r,timeout=30).status)
