/* Forth74's website: the menu on a narrow screen, the search box, a copy
   button on each listing, and the place in "On this page". */
(function () {
  'use strict';
  var script = document.currentScript;
  var root = script ? script.src.replace(/assets\/site\.js(\?.*)?$/, '') : '';

  /* ------------------------------------------------------------- menu */
  var body = document.body;
  var button = document.querySelector('.menu');
  function setMenu(open) {
    body.classList.toggle('menu-open', open);
    if (button) button.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  if (button) {
    button.addEventListener('click', function () { setMenu(!body.classList.contains('menu-open')); });
  }
  document.addEventListener('click', function (e) {
    if (!body.classList.contains('menu-open')) return;
    var side = document.getElementById('sidebar');
    if (side && !side.contains(e.target) && e.target !== button && !button.contains(e.target)) setMenu(false);
    if (side && e.target.closest && e.target.closest('#sidebar a')) setMenu(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { setMenu(false); closeResults(); }
  });
  var current = document.querySelector('.sidebar li.current');
  if (current && current.scrollIntoView) {
    var side = document.getElementById('sidebar');
    if (side && current.offsetTop > side.clientHeight * 0.6) side.scrollTop = current.offsetTop - 80;
  }

  /* ------------------------------------------------------ copy buttons */
  function plain(pre) {
    if (!pre.classList.contains('session')) return pre.innerText;
    // a session: only what is typed, without the display's answers
    var copy = pre.cloneNode(true);
    copy.querySelectorAll('.o, .copy').forEach(function (n) { n.remove(); });
    return copy.innerText.split('\n').map(function (l) { return l.replace(/\s+$/, ''); })
      .filter(function (l) { return l.length; }).join('\n');
  }
  document.querySelectorAll('pre.forth, pre.asm, pre.session, pre.text').forEach(function (pre) {
    if (!navigator.clipboard) return;
    var b = document.createElement('button');
    b.className = 'copy';
    b.type = 'button';
    b.textContent = 'Copy';
    b.addEventListener('click', function () {
      var t = plain(pre).replace(/Copy$/, '').replace(/\s+$/, '');
      navigator.clipboard.writeText(t).then(function () {
        b.textContent = 'Copied';
        setTimeout(function () { b.textContent = 'Copy'; }, 1400);
      });
    });
    pre.appendChild(b);
  });

  /* --------------------------------------------- tables that scroll */
  document.querySelectorAll('.text table').forEach(function (t) {
    if (t.parentNode.classList.contains('tablewrap')) return;
    var w = document.createElement('div');
    w.className = 'tablewrap';
    t.parentNode.insertBefore(w, t);
    w.appendChild(t);
  });

  /* ---------------------------------------------------- on this page */
  var links = Array.prototype.slice.call(document.querySelectorAll('.onpage a'));
  if (links.length && 'IntersectionObserver' in window) {
    var byId = {};
    links.forEach(function (a) { byId[decodeURIComponent(a.hash.slice(1))] = a; });
    var seen = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { seen[en.target.id] = en.isIntersecting; });
      var first = null;
      links.forEach(function (a) {
        var id = decodeURIComponent(a.hash.slice(1));
        if (!first && seen[id]) first = a;
      });
      if (first) {
        links.forEach(function (a) { a.classList.toggle('here', a === first); });
      }
    }, { rootMargin: '-60px 0px -55% 0px' });
    Object.keys(byId).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) io.observe(el);
    });
  }

  /* ----------------------------------------------------------- search */
  var q = document.getElementById('q');
  var box = document.getElementById('results');
  var index = null, loading = false, sel = -1;
  function closeResults() { if (box) { box.classList.remove('open'); sel = -1; } }
  function load(then) {
    if (index) return then();
    if (loading) return;
    loading = true;
    fetch(root + 'assets/search.json').then(function (r) { return r.json(); }).then(function (d) {
      index = d.map(function (e) {
        e.lt = e.t.toLowerCase();
        e.lx = (e.x || '').toLowerCase();
        e.ls = (e.s || '').toLowerCase();
        return e;
      });
      then();
    }).catch(function () {
      loading = false;
      box.innerHTML = '<div class="none">The search needs the site to be served over http(s).</div>';
      box.classList.add('open');
    });
  }
  function escapeHtml(s) {
    return s.replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; });
  }
  function mark(s, terms) {
    var h = escapeHtml(s);
    terms.forEach(function (t) {
      if (!t) return;
      var re = new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'ig');
      h = h.replace(re, '<mark>$1</mark>');
    });
    return h;
  }
  function score(e, query, terms) {
    var s = 0;
    if (e.w) {                      // a word of the glossary: its name counts most
      if (e.lt === query) s += 1000;
      else if (e.lt.indexOf(query) === 0) s += 300;
      else if (e.lt.indexOf(query) >= 0) s += 120;
    }
    for (var i = 0; i < terms.length; i++) {
      var t = terms[i], hit = false;
      if (e.lt === t) { s += 200; hit = true; }
      else if (e.lt.indexOf(t) === 0) { s += 90; hit = true; }
      else if (e.lt.indexOf(t) >= 0) { s += 50; hit = true; }
      if (e.lx.indexOf(t) >= 0) { s += 12; hit = true; }
      if (e.ls.indexOf(t) >= 0) { s += 6; hit = true; }
      if (!hit) return 0;
    }
    if (!e.w) s += 5;
    return s;
  }
  function search() {
    var query = q.value.trim().toLowerCase();
    if (!query) { closeResults(); return; }
    load(function () {
      var terms = query.split(/\s+/);
      var hits = [];
      for (var i = 0; i < index.length; i++) {
        var s = score(index[i], query, terms);
        if (s) hits.push([s, i]);
      }
      hits.sort(function (a, b) { return b[0] - a[0] || a[1] - b[1]; });
      hits = hits.slice(0, 14);
      if (!hits.length) {
        box.innerHTML = '<div class="none">Nothing found for “' + escapeHtml(q.value) + '”.</div>';
      } else {
        box.innerHTML = hits.map(function (h) {
          var e = index[h[1]];
          var title = e.w ? '<code>' + mark(e.t, [query]) + '</code>' : mark((e.n ? e.n + ' ' : '') + e.t, terms);
          return '<a href="' + root + e.u + '"><span class="r-t">' + title + '</span> <span class="r-s">' +
            escapeHtml(e.s || '') + '</span>' + (e.x ? '<span class="r-x">' + mark(e.x, terms) + '</span>' : '') + '</a>';
        }).join('');
      }
      sel = -1;
      box.classList.add('open');
    });
  }
  if (q && box) {
    var timer = null;
    q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(search, 90); });
    q.addEventListener('focus', function () { load(function () {}); if (q.value.trim()) search(); });
    q.addEventListener('keydown', function (e) {
      var items = box.querySelectorAll('a');
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        if (!items.length) return;
        e.preventDefault();
        sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length;
        items.forEach(function (a, i) { a.classList.toggle('sel', i === sel); });
        items[sel].scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter') {
        var a = items[sel >= 0 ? sel : 0];
        if (a) { e.preventDefault(); window.location.href = a.href; }
      }
    });
    document.addEventListener('click', function (e) {
      if (!e.target.closest || !e.target.closest('.search')) closeResults();
    });
  }
})();
