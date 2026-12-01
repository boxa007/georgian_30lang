// Claimed rows that are NOT in this pass's 200-row window: look them up one by one,
// so finished rows are released at once on any table size (not after stuck_minutes).
const cfg = $('Config').first().json;
const oc = $('Open claims').first().json;
const fr = $('Fetch rows').first().json || {};
const listed = new Set((Array.isArray(fr.results) ? fr.results : []).map((r) => Number(r.id)));
const ids = (Array.isArray(oc.claims) ? oc.claims : []).map((c) => Number(c.row_id)).filter((id) => Number.isFinite(id) && !listed.has(id));
const uniq = [...new Set(ids)].slice(0, 60);
if (!uniq.length) return [{ json: { need: false }, pairedItem: { item: 0 } }];
return uniq.map((id) => ({ json: { need: true, id, url: `https://kuts.air2.top:8443/api/database/rows/table/${cfg.table_id}/${id}/?user_field_names=true` }, pairedItem: { item: 0 } }));
