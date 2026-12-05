/* Курси валют TradFi8 (TRADFI8-312): віджет «Курс сьогодні», таблиці, конвертер і графік.
   Дані — статичний JSON, який збирає GitHub Action з офіційних API (НБУ, ПриватБанк, monobank).
   Свіжі дані — у гілці kursy-data, знімок — у /data/ на сайті; беремо новіший. Без ключів і cookie. */
(function () {
  'use strict';
  var REMOTE = 'https://raw.githubusercontent.com/vizoruta10-design/tradfi8-site/kursy-data/';
  var LOCAL = '/data/';

  function getJSON(url) {
    return fetch(url, {cache: 'no-cache'}).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  function newest(name, key) {
    var a = getJSON(REMOTE + name).catch(function () { return null; });
    var b = getJSON(LOCAL + name).catch(function () { return null; });
    return Promise.all([a, b]).then(function (x) {
      var r = x[0], l = x[1];
      if (r && l) return (r[key] || '') >= (l[key] || '') ? r : l;
      return r || l;
    });
  }
  function n(x, d) {
    if (x == null || isNaN(x)) return '—';
    return Number(x).toLocaleString('uk-UA', {minimumFractionDigits: d == null ? 2 : d, maximumFractionDigits: d == null ? 4 : d});
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function dmy(iso) { if (!iso) return ''; var p = iso.slice(0, 10).split('-'); return p[2] + '.' + p[1] + '.' + p[0]; }
  function hm(iso) { return iso ? iso.slice(11, 16) : ''; }
  function delta(rate, prev) {
    if (prev == null || rate == null) return '';
    var d = rate - prev;
    if (Math.abs(d) < 1e-9) return '<span class="fx0">0,00</span>';
    var up = d > 0;
    return '<span class="' + (up ? 'fxup' : 'fxdn') + '">' + (up ? '▲ +' : '▼ −') + n(Math.abs(d), Math.abs(d) < 0.01 ? 4 : 2) + '</span>';
  }
  function nbuRate(D, cc) {
    var r = (D.nbu.rates || []).filter(function (x) { return x.cc === cc; })[0];
    return r ? r.rate : null;
  }

  /* ---------- Віджет «Курс сьогодні» ---------- */
  function widget(el, D) {
    var rows = ['USD', 'EUR'].map(function (cc) {
      var r = (D.nbu.rates || []).filter(function (x) { return x.cc === cc; })[0] || {};
      var a = (D.avg || {})[cc] || {};
      return '<tr><th scope="row">' + (cc === 'USD' ? '$ USD' : '€ EUR') + '</th><td><b>' + n(r.rate, 2) + '</b> ' + delta(r.rate, r.prev) +
        '</td><td>' + n(a.buy, 2) + ' / ' + n(a.sell, 2) + '</td></tr>';
    }).join('');
    el.innerHTML = '<div class="fxw-h"><b>Курс сьогодні</b><span>НБУ на ' + dmy(D.nbu.date) + ' · оновлено ' + hm(D.updated) + '</span></div>' +
      '<table class="fxw-t"><thead><tr><th scope="col">Валюта</th><th scope="col">НБУ</th><th scope="col">Банки: купівля / продаж</th></tr></thead><tbody>' + rows + '</tbody></table>' +
      '<a class="fxw-a" href="/kursy-valyut/">Усі курси, конвертер і графік →</a>';
  }

  /* ---------- Сторінка /kursy-valyut/ ---------- */
  function nbuTable(el, D) {
    var only = el.getAttribute('data-cc');
    el.innerHTML = (D.nbu.rates || []).filter(function (r) { return !only || r.cc === only; }).map(function (r) {
      var nx = r.next != null && D.nbu.next_date ? '<td>' + n(r.next) + '</td>' : '';
      return '<tr><th scope="row">' + esc(r.cc) + ' <small>' + esc(r.name) + '</small></th><td><b>' + n(r.rate) + '</b></td><td>' + delta(r.rate, r.prev) + '</td>' + nx + '</tr>';
    }).join('');
    var h = document.getElementById('fx-next-h');
    if (h) h.hidden = !D.nbu.next_date;
    if (h && D.nbu.next_date) h.textContent = 'На ' + dmy(D.nbu.next_date);
  }
  function bankTable(el, D) {
    var ccs = (el.getAttribute('data-cc') || 'USD,EUR').split(',');
    var rows = (D.banks || []).map(function (b) {
      var cells = ccs.map(function (cc) { var q = b.rates[cc] || {}; return '<td>' + n(q.buy, 2) + '</td><td>' + n(q.sell, 2) + '</td>'; }).join('');
      return '<tr><th scope="row">' + esc(b.name) + ' <small>' + esc(b.kind) + (b.stale ? ', дані застарілі' : '') + '</small></th>' + cells + '</tr>';
    });
    var avg = ccs.map(function (cc) { var a = (D.avg || {})[cc] || {}; return '<td><b>' + n(a.buy, 2) + '</b></td><td><b>' + n(a.sell, 2) + '</b></td>'; }).join('');
    rows.push('<tr class="fxavg"><th scope="row">Середній курс <small>за джерелами вище</small></th>' + avg + '</tr>');
    el.innerHTML = rows.join('');
  }
  function stamp(D) {
    [].forEach.call(document.querySelectorAll('[data-fx-updated]'), function (el) {
      el.textContent = dmy(D.updated) + ' о ' + hm(D.updated) + ' (Київ)';
    });
    [].forEach.call(document.querySelectorAll('[data-fx-nbudate]'), function (el) { el.textContent = dmy(D.nbu.date); });
  }

  /* ---------- Конвертер ---------- */
  function converter(box, D) {
    var amt = box.querySelector('#fx-amt'), from = box.querySelector('#fx-from'), to = box.querySelector('#fx-to'),
        mode = box.querySelector('#fx-mode'), out = box.querySelector('#fx-out'), note = box.querySelector('#fx-cnote'),
        swap = box.querySelector('#fx-swap');
    var list = [{cc: 'UAH', name: 'Гривня'}].concat(D.nbu.rates || []);
    function fill(sel, def) {
      var v = sel.value || def;
      sel.innerHTML = list.map(function (r) { return '<option value="' + r.cc + '">' + r.cc + ' — ' + esc(r.name) + '</option>'; }).join('');
      sel.value = v;
    }
    fill(from, from.getAttribute('data-def') || 'USD'); fill(to, 'UAH');
    // Скільки гривень за 1 одиницю валюти: для купівлі валюти в банку — курс продажу, для продажу — курс купівлі.
    function uahPer(cc, side) {
      if (cc === 'UAH') return 1;
      if (mode.value === 'bank') { var a = (D.avg || {})[cc]; return a ? a[side] : null; }
      return nbuRate(D, cc);
    }
    function calc() {
      var x = parseFloat(String(amt.value).replace(',', '.')) || 0, f = from.value, t = to.value;
      var r1 = uahPer(f, 'buy'), r2 = uahPer(t, 'sell');
      if (r1 == null || r2 == null) {
        out.textContent = '—';
        note.textContent = 'Банківський курс є лише для USD і EUR. Для інших валют оберіть курс НБУ.';
        return;
      }
      var res = x * r1 / r2;
      out.textContent = n(res, 2) + ' ' + t;
      note.textContent = mode.value === 'bank'
        ? 'Середній курс банків: продаєте валюту — за курсом купівлі, купуєте — за курсом продажу. У вашому банку курс може відрізнятися.'
        : 'Офіційний курс НБУ на ' + dmy(D.nbu.date) + '. Банки міняють за власним курсом.';
    }
    [amt, from, to, mode].forEach(function (e) { e.addEventListener('input', calc); e.addEventListener('change', calc); });
    swap.addEventListener('click', function () { var v = from.value; from.value = to.value; to.value = v; calc(); });
    calc();
  }

  /* ---------- Графік ---------- */
  function chart(box, H) {
    var svg = box.querySelector('svg'), info = box.querySelector('.fxc-info'), cc = box.getAttribute('data-cc') || 'USD', days = 30;
    function draw() {
      var pts = (H[cc] || []);
      if (!pts.length) return;
      var last = pts[pts.length - 1][0], d0 = new Date(last); d0.setDate(d0.getDate() - days);
      var from = d0.toISOString().slice(0, 10);
      pts = pts.filter(function (p) { return p[0] >= from; });
      var W = 640, Hh = 240, pl = 8, pr = 8, pt = 16, pb = 22;
      var vals = pts.map(function (p) { return p[1]; }), mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals);
      var pad = (mx - mn) * 0.08 || 0.1; mn -= pad; mx += pad;
      var X = function (i) { return pl + i * (W - pl - pr) / Math.max(1, pts.length - 1); },
          Y = function (v) { return pt + (mx - v) * (Hh - pt - pb) / (mx - mn); };
      var line = pts.map(function (p, i) { return (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(p[1]).toFixed(1); }).join(' ');
      var area = line + ' L' + X(pts.length - 1).toFixed(1) + ' ' + (Hh - pb) + ' L' + X(0).toFixed(1) + ' ' + (Hh - pb) + ' Z';
      var first = pts[0][1], end = pts[pts.length - 1][1], ch = (end - first) / first * 100;
      var hi = Math.max.apply(null, vals), lo = Math.min.apply(null, vals);
      svg.innerHTML = '<path d="' + area + '" fill="#0a84ff" opacity=".10"/><path d="' + line + '" fill="none" stroke="#0a84ff" stroke-width="2.5" stroke-linejoin="round"/>' +
        '<text x="' + pl + '" y="' + (Hh - 6) + '" font-size="12" fill="#6e6e73">' + dmy(pts[0][0]) + '</text>' +
        '<text x="' + (W - pr) + '" y="' + (Hh - 6) + '" font-size="12" fill="#6e6e73" text-anchor="end">' + dmy(pts[pts.length - 1][0]) + '</text>';
      svg.setAttribute('aria-label', 'Курс ' + cc + ' за НБУ за ' + days + ' днів: з ' + n(first) + ' до ' + n(end) + ' грн');
      info.innerHTML = 'За ' + days + ' днів: <b>' + n(first, 2) + ' → ' + n(end, 2) + ' ₴</b> (' + (ch >= 0 ? '+' : '−') + n(Math.abs(ch), 2) + '%) · мінімум ' + n(lo, 2) + ' · максимум ' + n(hi, 2);
    }
    [].forEach.call(box.querySelectorAll('[data-days]'), function (b) {
      b.addEventListener('click', function () {
        days = +b.getAttribute('data-days');
        [].forEach.call(box.querySelectorAll('[data-days]'), function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        draw();
      });
    });
    [].forEach.call(box.querySelectorAll('[data-ccy]'), function (b) {
      b.addEventListener('click', function () {
        cc = b.getAttribute('data-ccy');
        [].forEach.call(box.querySelectorAll('[data-ccy]'), function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
        draw();
      });
    });
    draw();
  }

  var widgets = document.querySelectorAll('[data-fxw]'), page = document.getElementById('fx-page');
  if (!widgets.length && !page) return;
  newest('rates.json', 'updated').then(function (D) {
    if (!D) return;
    [].forEach.call(widgets, function (el) { widget(el, D); });
    if (!page) return;
    stamp(D);
    [].forEach.call(document.querySelectorAll('[data-fx-nbu]'), function (el) { nbuTable(el, D); });
    [].forEach.call(document.querySelectorAll('[data-fx-banks]'), function (el) { bankTable(el, D); });
    var conv = document.getElementById('fx-conv');
    if (conv) converter(conv, D);
  });
  var ch = document.getElementById('fx-chart');
  if (ch) newest('nbu_history.json', 'updated').then(function (H) { if (H) chart(ch, H); });
})();
