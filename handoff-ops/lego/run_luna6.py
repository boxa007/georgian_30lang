import sys,json,urllib.request,ast,time; sys.path.insert(0,'/home/user/ops'); from n8n import B
d=json.load(open('/home/user/ops/src_rows.json'))
rows=[ast.literal_eval(i['row']) if isinstance(i['row'],str) else i['row'] for i in d]
row=[r for r in rows if r['id']==2545][0]
t0=time.time()
r=urllib.request.Request(B+'/webhook/lego-std-test-luna6',data=json.dumps({'row':row}).encode(),headers={'Content-Type':'application/json'},method='POST')
try: x=json.loads(urllib.request.urlopen(r,timeout=900).read())
except Exception as e: x={'http_error':str(e)[:400]}
json.dump(x,open('/home/user/ops/lego/test_luna6_2545.json','w'),ensure_ascii=False)
s=x.get('story') or {}
print(round(time.time()-t0),'s ok=',x.get('ok'),json.dumps(x.get('meta',x),ensure_ascii=False)[:600]); print({k:len(str(v)) for k,v in s.items()})
