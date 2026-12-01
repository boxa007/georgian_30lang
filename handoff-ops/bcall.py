import sys
sys.path.insert(0,'/home/user/ops')
from n8n import req as _r
def req(method,path,body=None):
    return _r(method,'/api/v1/'+path.lstrip('/'),body)
