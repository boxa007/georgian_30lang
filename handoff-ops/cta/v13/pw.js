const { chromium } = require('playwright');
const fs = require('fs'); const { execFileSync } = require('child_process');
const D = '/home/user/ops/cta/v13/', OUT = '/home/user/ops/live_dry/cta_1_3/';
const R = JSON.parse(fs.readFileSync(D + 'stub_responses.json'));
const POST = 'https://www.facebook.com/testpage/posts/1000', PAGE = 'https://www.facebook.com/testpage';
const cases = [];
for (const lang of ['ru', 'ka', 'hu']) for (const mode of ['comments', 'page']) cases.push({ name: lang + '-' + mode, fb: 'ru', post: mode === 'comments' ? POST : '', page: PAGE, resp: R[lang + '-' + mode], status: 200 });
cases.push({ name: 'fallback-ru-api500-comments', fb: 'ru', post: POST, page: PAGE, resp: {}, status: 500 });
cases.push({ name: 'fallback-hu-api500-page', fb: 'hu', post: '', page: PAGE, resp: {}, status: 500 });
cases.push({ name: 'fallback-off-api500', fb: 'off', post: '', page: PAGE, resp: {}, status: 500, expectGone: true });
cases.push({ name: 'mode-none', fb: 'ru', post: '', page: PAGE, resp: { ok: false, v: 2, mode: 'none' }, status: 200, expectGone: true });
(async () => {
  const b = await chromium.launch(); let fails = 0; const rep = [];
  for (const c of cases) {
    const html = execFileSync('php', [D + 'render.php', c.fb, c.post, c.page, 'Test story'], { encoding: 'utf8' });
    if (/<br/i.test(html)) { console.log('BR FOUND in', c.name); fails++; }
    fs.writeFileSync(D + 'www/' + c.name + '.html', html);
    for (const vp of [{ w: 390, h: 1400, tag: 'mob' }, { w: 760, h: 1400, tag: 'desk' }]) {
      const p = await b.newPage({ viewport: { width: vp.w, height: vp.h } });
      let sent = null; const hits = [];
      await p.route('https://kuts.air2.top/webhook/cta-get', async (rt) => { sent = JSON.parse(rt.request().postData()); await rt.fulfill({ status: c.status, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': '*' }, body: JSON.stringify(c.resp) }); });
      await p.route('https://kuts.air2.top/webhook/cta-hit**', async (rt) => { hits.push(rt.request().url()); await rt.fulfill({ status: 200, body: '' }); });
      await p.goto('http://127.0.0.1:8799/' + c.name + '.html');
      await p.waitForTimeout(1500);
      const info = await p.evaluate(() => {
        const box = document.querySelector('.fbcta'); if (!box) return { gone: true };
        const vis = (s) => { const e = box.querySelector(s); return e && e.offsetParent !== null && getComputedStyle(e).display !== 'none' ? e.textContent.trim() : null; };
        const over = [...box.querySelectorAll('*')].filter(e => e.offsetParent !== null && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflow !== 'visible').map(e => e.className);
        const r = box.getBoundingClientRect();
        return { lang: box.getAttribute('lang'), cls: box.className, hidden: box.hidden, title: vis('.fbcta-title'), sub: vis('.fbcta-sub'), body: vis('.fbcta-body'), q: vis('.fbcta-q'), hint: vis('.fbcta-hint'), or: vis('.fbcta-or'), disc: vis('.fbcta-disc'),
          btn: vis('.fbcta-btn'), href: box.querySelector('.fbcta-btn').href, foot: vis('.fbcta-foot'), cmts: vis('.fbcta-cmts'), items: box.querySelectorAll('.fbcta-item').length, counts: vis('.fbcta-counts'),
          overflow: over, boxRight: r.right, docW: document.documentElement.clientWidth, br: box.innerHTML.includes('<br'), beforeBack: !!(box.compareDocumentPosition([...document.querySelectorAll('div[style*="max-width:640px;margin:40px auto 0"]')].pop()) & Node.DOCUMENT_POSITION_FOLLOWING) };
      });
      const errs = [];
      if (c.expectGone) { if (!info.gone) errs.push('block should be removed'); }
      else {
        const ui = (c.resp && c.resp.ui) || null;
        if (info.gone || info.hidden) errs.push('block not shown');
        if (c.status === 200) {
          if (info.lang !== c.resp.lang) errs.push('lang attr ' + info.lang);
          if (info.title !== c.resp.title) errs.push('title');
          if (info.sub !== ui.from) errs.push('from');
          if (!info.btn || !info.btn.includes(ui.btn)) errs.push('btn');
          if (c.resp.mode === 'page') { if (info.items || info.counts || info.q) errs.push('page shows comments/counts'); if (info.href !== PAGE) errs.push('href ' + info.href); if (info.or !== ui.hint) errs.push('page hint'); }
          else { if (info.items !== 3) errs.push('items ' + info.items); if (info.href !== POST) errs.push('href'); if (info.cmts !== ui.cmts) errs.push('cmts'); if (info.q !== ui.q) errs.push('q'); }
        } else if (!info.title || !info.btn) errs.push('fallback empty');
        if (info.overflow.length) errs.push('overflow ' + info.overflow.join(','));
        if (info.boxRight > info.docW + 1) errs.push('box wider than viewport');
        if (info.br) errs.push('<br> in block');
        if (!info.beforeBack) errs.push('not before «Missed the beginning»');
        await p.locator('.fbcta').screenshot({ path: OUT + c.name + '_' + vp.tag + '.png' });
      }
      if (!sent || sent.v !== 2 || sent.fb_page !== c.page || sent.fb_post !== c.post) errs.push('request ' + JSON.stringify(sent).slice(0, 120));
      if (!c.expectGone && !info.gone) { await p.click('.fbcta-btn').catch(() => {}); await p.waitForTimeout(400); if (!hits.some(h => /e=click/.test(h) && /x=2/.test(h))) errs.push('no click hit'); }
      if (errs.length) fails++;
      rep.push({ case: c.name, vp: vp.tag, ok: !errs.length, errs, title: info.title, btn: info.btn, lang: info.lang });
      console.log((errs.length ? 'FAIL ' : 'ok   ') + c.name + ' ' + vp.tag + ' ' + (errs.join('; ')) + ' | ' + (info.lang || '') + ' | ' + (info.btn || '') + ' | ' + (info.title || ''));
      await p.close();
    }
  }
  fs.writeFileSync(OUT + 'report.json', JSON.stringify(rep, null, 1));
  console.log('TOTAL FAILS', fails); await b.close(); process.exit(fails ? 1 : 0);
})();
