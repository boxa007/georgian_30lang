import json,re,time,sys,subprocess
from n8n import req
PP="const pp = (t, st) => String(t || '').split(/\\n+/).map(x => x.trim()).filter(Boolean).map(x => '<p style=\"' + st + '\">' + esc(x) + '</p>').join('\\n'); // абзацы без <br>"
R=[
 (re.compile(r"\.map\(p => '<p>' \+ p\.trim\(\)\.replace\(/\\n/g, '<br>'\) \+ '</p>'\)"), lambda m: ".map(p => '<p>' + p.trim() + '</p>')"),
 # Build Interlink HTML: nl2br inside <p style> -> separate <p>
 (re.compile(r"""'<p style="([^"]*)">' \+ nl2br\(([^()]*)\) \+ '</p>'"""), lambda m: "pp(%s, '%s')"%(m.group(2),m.group(1))),
 (re.compile(r"const nl2br = \(t\) => esc\(t\)\.replace\(/\\n/g, '<br>'\);"), lambda m: "const nl2br = (t) => esc(t).replace(/\\s*\\n+\\s*/g, ' '); // <br> не используем\n"+PP),
 # Article Pages
 (re.compile(r"const pHtml = \(t\) => '<p>' \+ esc\(t\)\.replace\(/\\n/g, '<br>'\) \+ '</p>';"), lambda m: "const pHtml = (t) => String(t || '').split(/\\n+/).map(x => x.trim()).filter(Boolean).map(x => '<p>' + esc(x) + '</p>').join('\\n'); // абзацы без <br>"),
 (re.compile(r"""\.map\(s => '<p style="' \+ EN_P \+ '">' \+ esc\(s\)\.replace\(/\\n/g, '<br>'\) \+ '</p>'\)\.join\('\\n'\);"""), lambda m: """.map(s => String(s || '').split(/\\n+/).map(x => x.trim()).filter(Boolean).map(x => '<p style="' + EN_P + '">' + esc(x) + '</p>').join('\\n')).join('\\n');"""),
 (re.compile(r"esc\(line1\) \+ '<br>' \+ esc\(line2\)"), lambda m: """'<span style="display:block">' + esc(line1) + '</span><span style="display:block">' + esc(line2) + '</span>'"""),
]
ids=[];cur=None
while True:
    r=req('GET','/api/v1/workflows?limit=100'+('&cursor='+cur if cur else ''))
    ids+=[(w['id'],w['name']) for w in r['data'] if w['active']]; cur=r.get('nextCursor')
    if not cur: break
apply='--apply' in sys.argv
for wid,name in ids:
    w=req('GET','/api/v1/workflows/'+wid); changed=[]
    for n in w['nodes']:
        s=n['parameters'].get('jsCode') or ''
        if '<br' not in s: continue
        o=s
        for pat,fn in R: s=pat.sub(fn,s)
        if s!=o:
            open('/tmp/x.js','w').write('async function f(){'+s+'\n}')
            ok=subprocess.run(['node','--check','/tmp/x.js'],capture_output=True).returncode==0
            assert ok,(wid,n['name'])
            n['parameters']['jsCode']=s; left=[l.strip()[:90] for l in s.splitlines() if "<br" in l and '(без <br>)' not in l and 'без <br>' not in l and '<br> не' not in l]
            changed.append((n['name'],left))
    if not changed: continue
    print(wid,name[:50],changed)
    if apply:
        json.dump(req('GET','/api/v1/workflows/'+wid),open(f'backups/{wid}_{int(time.time())}_pre_brfix2.json','w'),ensure_ascii=False)
        st={k:v for k,v in w['settings'].items() if k in('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
        for i in range(3):
            try: r=req('PUT','/api/v1/workflows/'+wid,{'name':w['name'],'nodes':w['nodes'],'connections':w['connections'],'settings':st}); print('  updated',r['active']); break
            except Exception as e: print('  retry',e); time.sleep(3)
