import json,urllib.request,urllib.parse
B='https://kuts.air2.top'
def req(method,path,body=None,timeout=120):
    data=json.dumps(body).encode() if body is not None else None
    r=urllib.request.Request(B+path,data=data,method=method,headers={'Content-Type':'application/json','X-N8N-API-KEY':'x'})
    with urllib.request.urlopen(r,timeout=timeout) as f:
        t=f.read().decode()
        return json.loads(t) if t else None
