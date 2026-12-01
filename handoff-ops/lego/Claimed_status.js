// One item again: the Open claims result + `direct` = status of claimed rows outside the window.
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
