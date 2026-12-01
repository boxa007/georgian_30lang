// Plan: applies the registry rules (required fields, statuses, filters are DATA in the
// `pipelines` row) to the rows of the requested table. No topic-specific logic lives here.
//
// In-flight accounting is based on our own `claims` table, NOT on the Baserow status: a worker
// moves a row through stage statuses (imgready, wpready, ...) while it is still running, so the
// status alone cannot tell "waiting" from "being processed".
const P = $('Config').item.json;
const fetched = $('Fetch rows').item.json;
const cnt = $('Count claimed').item.json;
const sitesRes = $('Fetch websites').item.json;
const claims = Array.isArray($json.claims) ? $json.claims : [];

// пустую строку пишем как '' (пустой $q$$q$ ломал запрос)
const lit = (s) => { const t = String(s === null || s === undefined ? '' : s).replace(/\$/g, ''); return t === '' ? "''" : '$q$' + t + '$q$'; };
const norm = (u) => String(u || '').trim().replace(/\/+$/, '').toLowerCase();
const low = (v) => String(v || '').trim().toLowerCase();
const claimStatus = low(P.claim_status);

const out = {
  type: P.type, table_id: P.table_id, pipeline_id: P.id, worker_url: P.worker_url, run_id: P.run_id,
  pass: P.pass, max_pass: P.max_pass, dry_run: !!P.dry_run, live: !P.dry_run,
  nb: P.nb || '', recover_status: P.recover_status || '', claim_status: P.claim_status,
  error: null, more: false, processing: 0, inflight: 0, ready: 0, capacity: 0,
  dispatch: [], recover: [], observe: [], release: [],
};

const rowsOk = fetched && Array.isArray(fetched.results);
const cntOk = cnt && typeof cnt.count === 'number';
if (!rowsOk || !cntOk) {
  out.error = 'baserow read failed: ' + JSON.stringify((fetched && fetched.error) || (cnt && cnt.error) || 'no results').slice(0, 200);
} else {
  const rows = fetched.results;
  out.processing = cnt.count;                                   // all rows with the claim status, from the API
  const listTruncated = typeof fetched.count === 'number' && fetched.count > rows.length;
  out.list_truncated = listTruncated;

  if (P.needs_site && !(sitesRes && Array.isArray(sitesRes.results))) out.error = 'websites read failed';
  const sites = {};
  if (P.needs_site && sitesRes && Array.isArray(sitesRes.results)) {
    sitesRes.results.forEach((i) => { const k = norm(i.Name); if (k) sites[k] = i; });
  }
  const clean = (row) => {
    const o = {};
    for (const [k, v] of Object.entries(row)) {
      if (k === 'order') continue;
      if (typeof v === 'string' && v.includes('/webhook/')) continue;
      o[k] = v;
    }
    return o;
  };
  const busy = (P.busy_statuses || []).map(low);
  const known = (P.known_statuses || []).map(low);
  const skipErr = (P.skip_error_contains || []).map((s) => String(s).toUpperCase());
  const required = P.required_fields || [];

  // 1) classify every row of the list
  const info = new Map();                       // id -> { r, status, processing, terminal, eligible, site, prev }
  rows.forEach((item) => {
    const r = { ...item };
    if (r.row_number === undefined || r.row_number === null || r.row_number === '') r.row_number = r.id;
    if (!r['text-orig'] && r.text_original) r['text-orig'] = r.text_original;
    for (const k of Object.keys(r)) {
      if (Array.isArray(r[k])) r[k] = r[k][0] && r[k][0].value !== undefined ? r[k][0].value : '';
    }
    const status = low(r.status);
    const error = String(r.error || '').toUpperCase();
    const isProcessing = !!claimStatus && status.includes(claimStatus);
    const isBusy = busy.some((b) => b && status.includes(b));
    const isErr = skipErr.some((e) => e && error.includes(e));
    const heavy = P.heavy_fields || [];
    const hasRequired = required.every((f) => heavy.includes(f) || r[f]);
    let site = null;
    let siteOk = true;
    if (P.needs_site) { site = sites[norm(r.website)]; siteOk = !!site; }
    const eligible = hasRequired && !isBusy && known.includes(status) && !isErr && siteOk;
    // a row we were working on that is now in a final state (done / failed / broken)
    const terminal = (isBusy && !isProcessing) || isErr;   // the claim status itself is not final
    info.set(Number(r.id), { r, status, isProcessing, terminal, eligible, site, prev: String(item.status === undefined || item.status === null ? '' : item.status) });
  });

  const maxListedId = rows.length ? Math.max(...rows.map((x) => Number(x.id))) : 0;
  // the window rule below is only valid when the API returned the rows in ascending id order
  const sortedById = rows.every((x, i) => i === 0 || Number(x.id) > Number(rows[i - 1].id));

  // 2) walk our open claims: keep (in flight), release (finished / timed out), recover (stuck in claim status)
  const kept = new Set();
  const direct = ($json.direct && typeof $json.direct === 'object') ? $json.direct : {};
  let keptDirectProc = 0;
  const claimed = new Set(claims.map((c) => Number(c.row_id)));
  claims.forEach((c) => {
    const id = Number(c.row_id);
    const row = info.get(id);
    const age = Number(c.age_min);
    const d = direct[id];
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
      if (!listTruncated || (sortedById && id < maxListedId)) out.release.push({ id, outcome: 'gone' });
      else if (age > Number(P.stuck_minutes)) out.release.push({ id, outcome: 'timeout' });   // beyond the window: cannot tell, free it after the timeout
      else kept.add(id);
    } else if (row.terminal) {
      out.release.push({ id, outcome: row.status || 'final' });
    } else if (!row.isProcessing && row.status === '' && /^RETRY/i.test(String(row.r.error || '')) && age >= 5) {
      // the worker gave the row back for a retry (empty status + RETRY): free the slot now, not after stuck_minutes
      out.release.push({ id, outcome: 'retry' });
    } else if (age > Number(P.stuck_minutes)) {
      if (row.isProcessing) out.recover.push({ id, restore: P.recover_status || '' });   // stuck in the claim status: put back
      else out.release.push({ id, outcome: 'timeout' });                                 // stuck between stages: just free it
    } else {
      kept.add(id);                                                       // still in flight
    }
  });

  // 3) rows in the claim status that nobody claimed (set by a worker or an old dispatcher): count them, track them
  let keptProcessing = keptDirectProc;
  kept.forEach((id) => { const r = info.get(id); if (r && r.isProcessing) keptProcessing += 1; });
  const unclaimedProcessing = Math.max(0, out.processing - keptProcessing);
  info.forEach((row, id) => { if (row.isProcessing && !claimed.has(id)) out.observe.push(id); });

  // 4) capacity = parallel - everything in flight
  out.inflight = kept.size + unclaimedProcessing;
  // live share from the queue runner (jobs.alloc), else the parallel the run started with
  let livePar = NaN;
  try { if ($('Acquire run (internal)').isExecuted) livePar = Number($('Acquire run (internal)').first().json.alloc); } catch (e) {}
  const par = Number.isFinite(livePar) && livePar > 0 ? livePar : Number(P.parallel);
  out.parallel_live = par;
  out.capacity = Math.max(0, par - out.inflight);
  if (P.global_free !== undefined) out.capacity = Math.min(out.capacity, Math.max(0, Number(P.global_free)));   // global ceiling 40

  // 5) candidates: eligible and not in flight; same order as the legacy dispatcher
  // rows that already failed 3 times in 24 h (retry/timeout): mark FAILED instead of handing them out again
  const exhausted = new Set((Array.isArray($json.exhausted) ? $json.exhausted : []).map(Number));
  const ready = [];
  info.forEach((row, id) => {
    if (!row.eligible || kept.has(id)) return;
    if (exhausted.has(id)) { out.recover.push({ id, restore: 'FAILED' }); return; }
    ready.push({ id, ...row });
  });
  out.ready = ready.length;
  ready.slice(0, Math.min(out.capacity, Number(P.max_rows))).forEach((x) => {
    const body = { tableId: String(P.table_id), row: x.r.row_number, nb: P.nb || '' };
    if (P.quality) body.quality = P.quality;
    if (P.needs_site && x.site) body.site = { Name: x.site.Name, Token: x.site.Token, cat_id: x.site.cat_id || '' };
    out.dispatch.push({ id: Number(x.r.row_number), prev: x.prev, body });
  });
}

// keep calling ourselves while this call has work in flight or just handed out, and runs for real
out.more = out.live && !out.error && (out.dispatch.length > 0 || out.inflight > 0) && (out.pass + 1) < out.max_pass;
const enc = encodeURIComponent;
out.next_url = 'http://localhost:5678/webhook/dispatch-v2?type=' + enc(out.type) + '&tableId=' + out.table_id
  + '&parallel=' + P.parallel + '&limit=' + P.max_rows + '&nb=' + enc(out.nb)
  + '&pass=' + (out.pass + 1) + '&passes=' + out.max_pass + '&run=' + enc(out.run_id);

out.finished = !out.error && !out.dry_run && !out.list_truncated && out.ready === 0 && out.inflight === 0 && out.dispatch.length === 0;
out.job_id = Number(P.job_id);
// SQL is built here from integers and dollar-quoted fixed values only
const pid = Number(P.id), tid = Number(P.table_id);
const ids = (a) => a.map((x) => Number(typeof x === 'object' ? x.id : x));
const note = JSON.stringify({ error: out.error, inflight: out.inflight, dispatch: ids(out.dispatch), recover: ids(out.recover), observe: out.observe, release: ids(out.release) });
// P1: tick ok/total + per-job counters (only a successful read updates them)
const tickOk = !out.error;
const tickTotal = (tickOk && fetched && typeof fetched.count === 'number') ? Number(fetched.count) : null;
const jobWhere = 'id=' + Number(P.job_id);
out.sql_log = 'with t as (insert into lego_tick_log(pipeline_id,table_id,run_id,dry_run,processing,ready,capacity,dispatched,recovered,note,ok,total) values ('
  + [pid, tid, lit(out.run_id), out.dry_run, out.processing, out.ready, out.capacity, out.dispatch.length, out.recover.length, lit(note), tickOk, tickTotal === null ? 'null' : tickTotal].join(',')
  + ') returning id)'
  + (out.dry_run ? '' : ', u as (update lego_jobs set ' + (tickOk
      ? 'total_start=coalesce(total_start,' + tickTotal + '), remaining=' + tickTotal + ', last_ready=' + Number(out.ready) + ', last_inflight=' + Number(out.inflight) + ', last_read_ok_at=now(), read_errors=0'
      : 'read_errors=read_errors+1')
    + " where status='running' and " + jobWhere + ' returning 1)')
  + ' select id from t';
out.sql_claims = out.dispatch.length
  ? 'with ins as (insert into lego_claims(pipeline_id,table_id,row_id,prev_status,source) values '
    + out.dispatch.map((d) => '(' + [pid, tid, d.id, lit(d.prev), '$q$dispatcher$q$'].join(',') + ')').join(',')
    + ' on conflict do nothing returning 1) select count(*) as n from ins'
  : 'select 0 as n';
const parts = [];
if (out.observe.length) {
  parts.push('a as (insert into lego_claims(pipeline_id,table_id,row_id,prev_status,source) values '
    + out.observe.map((id) => '(' + [pid, tid, Number(id), 'null', '$q$observed$q$'].join(',') + ')').join(',') + ' on conflict do nothing returning 1)');
}
const rel = out.release.map((x) => [x.id, x.outcome]).concat(out.recover.map((x) => [x.id, 'recovered']));
if (rel.length) {
  parts.push('b as (update lego_claims c set released_at=now(), outcome=v.o from (values '
    + rel.map((x) => '(' + Number(x[0]) + ',' + lit(x[1]) + ')').join(',')
    + ') v(rid,o) where c.pipeline_id=' + pid + ' and c.table_id=' + tid + ' and c.row_id=v.rid and c.released_at is null returning 1)');
}
out.sql_book = parts.length
  ? 'with ' + parts.join(',') + ' select ' + (out.observe.length ? '(select count(*) from a)' : '0') + ' as observed, '
    + (rel.length ? '(select count(*) from b)' : '0') + ' as released'
  : '';
out.sql_release = 'select 1';
out.sql_done = 'select 1';
return { json: out };