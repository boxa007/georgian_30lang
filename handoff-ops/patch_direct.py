import sys,json,glob,copy
sys.path.insert(0,'/home/user/ops')
from n8n import req

CLAIMED_IDS = r"""// Claimed rows that are NOT in this pass's 200-row window: look them up one by one,
// so finished rows are released at once on any table size (not after stuck_minutes).
const cfg = $('Config').first().json;
const oc = $('Open claims').first().json;
const fr = $('Fetch rows').first().json || {};
const listed = new Set((Array.isArray(fr.results) ? fr.results : []).map((r) => Number(r.id)));
const ids = (Array.isArray(oc.claims) ? oc.claims : []).map((c) => Number(c.row_id)).filter((id) => Number.isFinite(id) && !listed.has(id));
const uniq = [...new Set(ids)].slice(0, 60);
if (!uniq.length) return [{ json: { need: false }, pairedItem: { item: 0 } }];
return uniq.map((id) => ({ json: { need: true, id, url: `https://kuts.air2.top:8443/api/database/rows/table/${cfg.table_id}/${id}/?user_field_names=true` }, pairedItem: { item: 0 } }));
"""

MERGE = r"""// One item again: the Open claims result + `direct` = status of claimed rows outside the window.
const base = $('Open claims').first().json;
const direct = {};
let ran = false;
try { ran = $('Fetch claimed').isExecuted; } catch (e) {}
if (ran) {
  const src = $('Claimed ids').all();
  const got = $('Fetch claimed').all();
  const val = (v) => Array.isArray(v) ? (v[0] && v[0].value !== undefined ? v[0].value : '') : (v && typeof v === 'object' ? (v.value || '') : (v === null || v === undefined ? '' : v));
  got.forEach((it, i) => {
    const s = src[i] && src[i].json; if (!s || !s.need) return;
    const id = Number(s.id); const j = it.json || {};
    if (j.id !== undefined && Number(j.id) === id) direct[id] = { found: true, status: String(val(j.status)), error: String(val(j.error)) };
    else if (/ROW_DOES_NOT_EXIST|does not exist/i.test(JSON.stringify(j).slice(0, 2000))) direct[id] = { found: false };
    // anything else (timeout, 5xx): unknown -> Plan keeps the old behaviour for that row
  });
}
return [{ json: { ...base, direct }, pairedItem: { item: 0 } }];
"""

OLD = """    if (!row) {
      // The list is sorted by id and holds the first 200 pending rows. A claimed row that is missing from it
      // and lies below the edge of that window is not pending any more, i.e. finished.
      if (!listTruncated || (sortedById && id < maxListedId)) out.release.push({ id, outcome: 'gone' });"""
NEW = """    const d = direct[id];
    if (!row && d && d.found === false) {
      out.release.push({ id, outcome: 'gone' });                          // row deleted
    } else if (!row && d && d.found) {
      // outside the 200-row window: judged by its own status, read directly (works on any table size)
      const st = low(d.status);
      const dProc = !!claimStatus && st.includes(claimStatus);
      const dBusy = busy.some((b) => b && st.includes(b));
      const dErr = skipErr.some((e) => e && String(d.error || '').toUpperCase().includes(e));
      if ((dBusy && !dProc) || dErr) out.release.push({ id, outcome: st || 'final' });
      else if (!dProc && st === '' && /^RETRY/i.test(String(d.error || '')) && age >= 5) out.release.push({ id, outcome: 'retry' });
      else if (age > Number(P.stuck_minutes)) {
        if (dProc) out.recover.push({ id, restore: P.recover_status || '' });
        else out.release.push({ id, outcome: 'timeout' });
      } else { kept.add(id); if (dProc) keptDirectProc += 1; }
    } else if (!row) {
      // The list is sorted by id and holds the first 200 pending rows. A claimed row that is missing from it
      // and lies below the edge of that window is not pending any more, i.e. finished.
      if (!listTruncated || (sortedById && id < maxListedId)) out.release.push({ id, outcome: 'gone' });"""
OLD2 = "  const kept = new Set();\n"
NEW2 = "  const kept = new Set();\n  const direct = ($json.direct && typeof $json.direct === 'object') ? $json.direct : {};\n  let keptDirectProc = 0;\n"
OLD3 = "  let keptProcessing = 0;\n"
NEW3 = "  let keptProcessing = keptDirectProc;\n"

def patch(w):
    names={n['name'] for n in w['nodes']}
    assert 'Claimed ids' not in names, 'already patched'
    oc=[n for n in w['nodes'] if n['name']=='Open claims'][0]
    fr=[n for n in w['nodes'] if n['name']=='Fetch rows'][0]
    x,y=oc['position']
    plan=[n for n in w['nodes'] if n['name']=='Plan'][0]
    c=plan['parameters']['jsCode']
    for o,nw in [(OLD,NEW),(OLD2,NEW2),(OLD3,NEW3)]:
        assert c.count(o)==1,('anchor',o[:60]); c=c.replace(o,nw)
    plan['parameters']['jsCode']=c
    w['nodes']+= [
     {'parameters':{'jsCode':CLAIMED_IDS},'name':'Claimed ids','type':'n8n-nodes-base.code','typeVersion':2,'position':[x+120,y+220]},
     {'parameters':{'conditions':{'options':{'caseSensitive':True,'leftValue':'','typeValidation':'loose'},'conditions':[{'id':'need1','leftValue':'={{ $json.need }}','rightValue':True,'operator':{'type':'boolean','operation':'true','singleValue':True}}],'combinator':'and'},'looseTypeValidation':True,'options':{}},
      'name':'Need direct?','type':'n8n-nodes-base.if','typeVersion':2.2,'position':[x+320,y+220]},
     {'parameters':{'method':'GET','url':'={{ $json.url }}','authentication':'genericCredentialType','genericAuthType':'httpHeaderAuth','options':{'timeout':10000,'response':{'response':{'neverError':True}}}},
      'name':'Fetch claimed','type':'n8n-nodes-base.httpRequest','typeVersion':4.2,'onError':'continueRegularOutput','position':[x+520,y+160],'credentials':copy.deepcopy(fr['credentials'])},
     {'parameters':{'jsCode':MERGE},'name':'Claimed status','type':'n8n-nodes-base.code','typeVersion':2,'position':[x+720,y+220]},
    ]
    cn=w['connections']
    cn['Open claims']={'main':[[{'node':'Claimed ids','type':'main','index':0}]]}
    cn['Claimed ids']={'main':[[{'node':'Need direct?','type':'main','index':0}]]}
    cn['Need direct?']={'main':[[{'node':'Fetch claimed','type':'main','index':0}],[{'node':'Claimed status','type':'main','index':0}]]}
    cn['Fetch claimed']={'main':[[{'node':'Claimed status','type':'main','index':0}]]}
    cn['Claimed status']={'main':[[{'node':'Plan','type':'main','index':0}]]}
    return w

def put(wid,w):
    body={k:w[k] for k in ('name','nodes','connections','settings')}
    body['settings']={k:v for k,v in body['settings'].items() if k in ('executionOrder','saveDataSuccessExecution','saveDataErrorExecution','saveManualExecutions','executionTimeout','errorWorkflow','timezone','callerPolicy','saveExecutionProgress')}
    return req('PUT',f'/api/v1/workflows/{wid}',body)

if __name__=='__main__':
    wid=sys.argv[1]; mode=sys.argv[2]
    cur=req('GET',f'/api/v1/workflows/{wid}')
    bk=json.load(open(sorted(glob.glob(f'/home/user/ops/backups/{wid}_*'))[-1]))
    assert cur['updatedAt']==bk['updatedAt'], 'changed since backup!'
    w=patch(cur)
    if mode=='apply':
        r=put(wid,w); print('ok',r['updatedAt'],r['active'])
    else: print('dry ok', len(w['nodes']))
