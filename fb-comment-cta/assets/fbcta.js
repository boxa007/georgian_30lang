/* FB Comment CTA 1.3: fills the block from n8n (cta-get, v:2) in the language of the article, logs copy/click to cta-hit. */
(function () {
  'use strict';
  function hit(d, ev, nr, hasPost, setId) {
    try {
      var u = d.api + '/cta-hit?e=' + ev + '&u=' + encodeURIComponent(d.url) + '&v=' + (nr || 0) + '&l=' + encodeURIComponent(d.lang) + '&s=' + encodeURIComponent(d.site) +
        '&p=' + (hasPost ? 1 : 0) + '&c=' + (setId || 0) + '&m=' + encodeURIComponent(d.mode || '') + '&x=2';
      if (window.fetch) { fetch(u, { method: 'GET', mode: 'no-cors', keepalive: true }).catch(function () {}); } else { (new Image()).src = u; }
    } catch (e) {}
  }
  function copyText(txt) {
    if (navigator.clipboard && window.isSecureContext) { return navigator.clipboard.writeText(txt); }
    return new Promise(function (ok, bad) {
      var ta = document.createElement('textarea'); ta.value = txt; ta.setAttribute('readonly', '');
      ta.style.position = 'fixed'; ta.style.top = '-1000px'; document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy') ? ok() : bad(); } catch (e) { bad(e); } document.body.removeChild(ta);
    });
  }
  function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; return e; }
  function $(box, s) { return box.querySelector(s); }
  function setText(box, s, t) { var x = $(box, s); if (x) x.textContent = t || ''; }
  function hide(box, s) { var x = $(box, s); if (x) x.style.display = 'none'; }
  var COPY_SVG = '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M8 3h9a3 3 0 0 1 3 3v9a3 3 0 0 1-3 3H8a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3zm0 2a1 1 0 0 0-1 1v9a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1H8zM3 8a1 1 0 0 1 1 1v9a2 2 0 0 0 2 2h9a1 1 0 1 1 0 2H6a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1z"/></svg>';

  /* r: API answer (v:2) — mode 'comments' (Facebook post) or 'page' (only a Facebook page), all texts in the article's language. */
  function fill(box, d, r) {
    var mode = r.mode === 'page' ? 'page' : 'comments';
    var post = d.fbPost || r.fb_post_url || '', page = d.fbPage || r.fb_page_url || '';
    if (mode === 'comments' && !post) mode = page ? 'page' : 'comments';
    var link = mode === 'page' ? (page || post) : post;
    if (!link) { box.parentNode && box.parentNode.removeChild(box); return; }
    var u = r.ui || {};
    d.lang = r.lang || d.lang; d.mode = mode;
    var hasPost = !!post;
    box.setAttribute('lang', d.lang);
    box.classList.add('fbcta-' + mode);
    setText(box, '.fbcta-title', r.title);
    setText(box, '.fbcta-sub', u.from);
    setText(box, '.fbcta-body', r.body);
    setText(box, '.fbcta-foot', u.foot);
    var btn = $(box, '.fbcta-btn'); btn.href = link;
    var copied = false;
    if (mode === 'page') {
      /* Only a Facebook page: no comments, just ask to open the page and like it. */
      ['.fbcta-q', '.fbcta-hint', '.fbcta-list', '.fbcta-counts'].forEach(function (s) { hide(box, s); });
      setText(box, '.fbcta-or', u.hint); setText(box, '.fbcta-disc', u.disc);
      btn.textContent = '👍 ' + (u.btn || '');
      btn.addEventListener('click', function () { hit(d, 'click', r.nr, hasPost, 0); });
    } else {
      setText(box, '.fbcta-q', u.q); setText(box, '.fbcta-hint-t', u.hint); setText(box, '.fbcta-or', u.or);
      setText(box, '.fbcta-disc', u.disc); setText(box, '.fbcta-cmts', u.cmts);
      btn.textContent = '💬 ' + (u.btn || '');
      var list = $(box, '.fbcta-list');
      var comments = (r.comments || []).slice(0, 3);
      if (!comments.length) {
        /* No ready comments for this article yet: just ask to go to Facebook, like and comment. */
        hide(box, '.fbcta-hint'); hide(box, '.fbcta-list'); hide(box, '.fbcta-q');
        if (u.nocomm) setText(box, '.fbcta-or', u.nocomm);
      }
      comments.forEach(function (c) {
        var row = el('div', 'fbcta-item'); var p = el('span', 'fbcta-text', c);
        var b = el('button', 'fbcta-copy'); b.type = 'button'; b.title = u.copy || ''; b.setAttribute('aria-label', u.copy || ''); b.innerHTML = COPY_SVG;
        var act = function () {
          copyText(c).then(function () {
            box.querySelectorAll('.fbcta-item').forEach(function (x) { x.classList.remove('is-copied'); });
            row.classList.add('is-copied'); row.setAttribute('data-done', u.copied || '✓');
          }, function () {});
          copied = true;
          hit(d, 'copy', r.nr, hasPost); // copying alone does not use up the comments
        };
        b.addEventListener('click', act); p.addEventListener('click', act);
        row.appendChild(p); row.appendChild(b); list.appendChild(row);
      });
      btn.addEventListener('click', function () { hit(d, 'click', r.nr, hasPost, copied ? r.set_id : 0); }); // a set is used up only if it was copied AND the reader went to Facebook
    }
    box.classList.remove('fbcta-wait'); box.hidden = false;
  }

  /* API did not answer: show the block in the site's fallback language (or remove it when the fallback is switched off). */
  function fallback(box, d) {
    if (!d.fallback) { box.parentNode && box.parentNode.removeChild(box); return; }
    var t = d.t || {}, mode = d.fbPost ? 'comments' : 'page';
    var pick = d.variants && d.variants.length ? d.variants[Math.floor(Math.random() * d.variants.length)] : null;
    fill(box, d, mode === 'page'
      ? { mode: 'page', lang: d.fallback, nr: 0, title: t.p_title, body: t.p_body, ui: { from: t.from, foot: t.foot, btn: t.p_btn, hint: t.p_hint, disc: t.p_disc } }
      : { mode: 'comments', lang: d.fallback, nr: pick ? pick.nr : 0, title: pick ? pick.title : t.p_title, body: pick ? pick.body : '', comments: [],
          ui: { from: t.from, q: t.q, hint: t.hint, or: t.or, nocomm: t.nocomm, disc: t.disc, btn: t.btn, foot: t.foot, copied: t.copied, copy: t.copy, cmts: t.cmts } });
  }

  function load(box) {
    var d; try { d = JSON.parse(box.getAttribute('data-fbcta')); } catch (e) { return; }
    box.removeAttribute('data-fbcta');
    var done = false;
    var ctl = window.AbortController ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctl) ctl.abort(); if (!done) { done = true; fallback(box, d); } }, 15000);
    fetch(d.api + '/cta-get', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: ctl ? ctl.signal : undefined,
      body: JSON.stringify({ v: 2, plugin: d.ver, url: d.url, site: d.site, lang: d.lang, lang_hint: d.lang, title: d.title, text: d.text, ua: navigator.userAgent, fb_post: d.fbPost, fb_page: d.fbPage, nr: 0 })
    }).then(function (res) { return res.ok ? res.json() : null; })
      .then(function (r) {
        clearTimeout(timer); if (done) return; done = true;
        if (r && r.ok && r.v >= 2) fill(box, d, r);
        else if (r && r.ok === false && r.mode === 'none') { box.parentNode && box.parentNode.removeChild(box); }
        else fallback(box, d);
      })
      .catch(function () { clearTimeout(timer); if (done) return; done = true; fallback(box, d); });
  }

  function place(box) {
    /* Block printed in the footer (theme without standard loop): move it right before «Missed the beginning?». */
    if (!box.hasAttribute('data-move')) return;
    var all = document.querySelectorAll('div[style*="max-width:640px;margin:40px auto 0"]');
    var target = all.length ? all[all.length - 1] : null;
    if (target && target.parentNode) { target.parentNode.insertBefore(box, target); }
    box.removeAttribute('data-move');
  }

  function init() {
    var inContent = document.querySelector('.fbcta:not([data-move])');
    document.querySelectorAll('.fbcta[data-move]').forEach(function (b) {
      if (inContent) { b.parentNode.removeChild(b); } else { place(b); inContent = b; }
    });
    var extra = document.querySelectorAll('.fbcta');
    for (var i = 1; i < extra.length; i++) { extra[i].parentNode.removeChild(extra[i]); }
    var boxes = document.querySelectorAll('.fbcta[data-fbcta]');
    if (!boxes.length) return;
    if (!('IntersectionObserver' in window)) { boxes.forEach(load); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { io.unobserve(en.target); load(en.target); } });
    }, { rootMargin: '900px 0px' });
    boxes.forEach(function (b) { b.hidden = false; b.classList.add('fbcta-wait'); io.observe(b); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
