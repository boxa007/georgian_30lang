import base64,sys
sys.path.insert(0,'/home/user/ops')
from pssh import sh
def q(sql):
    """Read-only SQL in the Postiz database (psql inside the postiz-postgres container)."""
    b=base64.b64encode(sql.encode()).decode()
    return sh(f"echo {b} | base64 -d | sudo -n docker exec -i postiz-postgres sh -c 'psql -v ON_ERROR_STOP=1 -U \"$POSTGRES_USER\" -d \"$POSTGRES_DB\" -A -F \"|\" -c \"begin read only;\" -f -'")
if __name__=='__main__': print(q(sys.argv[1]))
