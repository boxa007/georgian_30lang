
const q = (s) => (s === null || s === undefined) ? 'NULL' : "'" + String(s).replace(/'/g, "''") + "'";
const val = (v) => { while (Array.isArray(v)) v = v[0]; return (v && typeof v === 'object') ? (v.value ?? '') : (v ?? ''); };
const on = (v) => { v = val(v); return v === true || /^(true|1|да|yes|y|вкл|on|\+)$/i.test(String(v).trim()); };
const rows = [];
for (const it of $input.all()) for (const r of (it.json.results || [])) {
  const nr = parseInt(val(r.nr)); const lang = String(val(r.lang) || '').trim().toLowerCase();
  const title = String(val(r.title) || '').trim(), body = String(val(r.body) || '').trim();
  if (!nr || !lang || !title || !body) continue;
  rows.push(`(${q(lang)},${nr},${q(title)},${q(body)},${on(r.active) ? 'true' : 'false'})`);
}
if (!rows.length) return [{ json: { sql: 'select 0 as n' } }];
return [{ json: { sql: `with src(lang,nr,title,body,active) as (values ${rows.join(',')}),
up as (insert into cta_variants(lang,nr,title,body,active) select * from src
  on conflict (lang,nr) do update set title=excluded.title, body=excluded.body, active=excluded.active returning 1),
del as (delete from cta_variants v where not exists (select 1 from src where src.lang=v.lang and src.nr=v.nr) returning 1)
select (select count(*) from up)::int as upserted, (select count(*) from del)::int as removed` } }];
