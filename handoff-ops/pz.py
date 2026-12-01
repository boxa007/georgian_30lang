import sys,json,urllib.request,urllib.error
sys.path.insert(0,'/home/user/ops')
from n8n import req
_key=None
def key():
    global _key
    if _key is None:
        w=req('GET','/api/v1/workflows/pVc9xZEZuspOHNnT')
        _key=[n for n in w['nodes'] if n['name']=='Get Posts'][0]['parameters']['headerParameters']['parameters'][0]['value']
    return _key
def pz(method,path):
    r=urllib.request.Request('https://postiz.profigent.ai/api/public/v1'+path,method=method,headers={'Authorization':key()})
    try:
        with urllib.request.urlopen(r,timeout=90) as f:
            t=f.read().decode(); return json.loads(t) if t else None
    except urllib.error.HTTPError as e: raise RuntimeError(f'{e.code} {e.read().decode()[:300]}')
