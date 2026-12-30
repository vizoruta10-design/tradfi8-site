/* Курси валют TradFi8 (TRADFI8-312, розширено в TRADFI8-332 за зразком minfin.com.ua):
   віджет «Курс сьогодні», таблиці НБУ й банків, найвигідніший курс, зміна за 7/30/365 днів, конвертер і крос-курси,
   графік до 5 років, банківські метали, архів НБУ за датою, криптовалюти.
   Дані: знімок JSON (гілка kursy-data або /data/ на сайті, беремо новіший) + «живі» відкриті API просто з браузера:
   НБУ (bank.gov.ua), monobank (api.monobank.ua, з кешем 5 хв через ліміт), CoinGecko (лише там, де є таблиця крипти).
   Без ключів, cookie й трекерів. */
(function () {
  'use strict';
  var REMOTE = 'https://raw.githubusercontent.com/vizoruta10-design/tradfi8-site/kursy-data/';
  var LOCAL = '/data/';
  var NBU = 'https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json';
  var MAIN_SET = ['USD', 'EUR', 'PLN', 'GBP', 'CHF', 'CZK', 'CAD', 'JPY', 'CNY', 'TRY'];
  var HIST = ['USD', 'EUR', 'PLN', 'GBP', 'CHF'];
  var METALS = ['XAU', 'XAG', 'XPT', 'XPD'];
  var CROSS = {985: 'PLN', 826: 'GBP', 756: 'CHF', 203: 'CZK', 124: 'CAD', 392: 'JPY'};
  var COINS = ['bitcoin', 'ethereum', 'tether', 'ripple', 'binancecoin', 'solana', 'usd-coin', 'tron', 'dogecoin', 'cardano']; // 10 найбільших відомих монет (TRADFI8-1031)
  var OZ = 31.1034768;

  function $$(sel, root) { return [].slice.call((root || document).querySelectorAll(sel)); }
  function getJSON(url) {
    return fetch(url, {cache: 'no-cache'}).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  // Кеш у localStorage (спільний для вкладок і переходів між сторінками): API курсів віддає 429 при частих запитах.
  // Запити в межах сторінки об'єднуються; якщо API недоступне чи 429 — показуємо останні збережені цифри.
  var inflight = {};
  function cached(key, ttlMs, url) {
    var c = null;
    try { c = JSON.parse(localStorage.getItem(key) || 'null'); } catch (e) { /* приватний режим — без кешу */ }
    if (c && Date.now() - c.t < ttlMs) return Promise.resolve(c.d);
    if (inflight[key]) return inflight[key];
    inflight[key] = getJSON(url).then(function (d) {
      try { localStorage.setItem(key, JSON.stringify({t: Date.now(), d: d})); } catch (e) { /* немає місця */ }
      return d;
    }, function (err) {
      if (c && Date.now() - c.t < 24 * 60 * 60 * 1000) return c.d;
      throw err;
    });
    return inflight[key];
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
  function ymd(d) { return d.toISOString().slice(0, 10); }
  function kyivToday() {
    try { return new Intl.DateTimeFormat('en-CA', {timeZone: 'Europe/Kyiv'}).format(new Date()); } catch (e) { return ymd(new Date()); }
  }
  function kyivNowIso() {
    try {
      var p = {};
      new Intl.DateTimeFormat('en-CA', {timeZone: 'Europe/Kyiv', year: 'numeric', month: '2-digit', day: '2-digit',
        hour: '2-digit', minute: '2-digit', hourCycle: 'h23'}).formatToParts(new Date()).forEach(function (x) { p[x.type] = x.value; });
      return p.year + '-' + p.month + '-' + p.day + 'T' + p.hour + ':' + p.minute;
    } catch (e) { return new Date().toISOString(); }
  }
  function addDays(iso, k) { var d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + k); return ymd(d); }
  function delta(rate, prev) {
    if (prev == null || rate == null) return '';
    var d = rate - prev;
    if (Math.abs(d) < 1e-9) return '<span class="fx0">0,00</span>';
    var up = d > 0;
    return '<span class="' + (up ? 'fxup' : 'fxdn') + '">' + (up ? '▲ +' : '▼ −') + n(Math.abs(d), Math.abs(d) < 0.01 ? 4 : 2) + '</span>';
  }
  function pct(x, inverse) {
    if (x == null || isNaN(x)) return '—';
    if (Math.abs(x) < 0.005) return '<span class="fx0">0,00%</span>';
    var up = x > 0, cls = (up !== !!inverse) ? 'fxup' : 'fxdn';
    return '<span class="' + cls + '">' + (up ? '+' : '−') + n(Math.abs(x), 2) + '%</span>';
  }
  function nbuRow(D, cc) { return (D.nbu.rates || []).filter(function (x) { return x.cc === cc; })[0]; }
  function nbuRate(D, cc) { if (cc === 'UAH') return 1; var r = nbuRow(D, cc); return r ? r.rate : null; }
  function bestOf(D, cc) {
    var q = (D.banks || []).filter(function (b) { return b.rates && b.rates[cc] && !b.stale; });
    if (!q.length) return null;
    var hb = q[0], ls = q[0];
    q.forEach(function (b) { if (b.rates[cc].buy > hb.rates[cc].buy) hb = b; if (b.rates[cc].sell < ls.rates[cc].sell) ls = b; });
    return {buy: hb, sell: ls};
  }
  function recalcAvg(D) {
    D.avg = {};
    ['USD', 'EUR'].forEach(function (cc) {
      var q = (D.banks || []).filter(function (b) { return b.rates && b.rates[cc] && !b.stale; }).map(function (b) { return b.rates[cc]; });
      if (q.length) D.avg[cc] = {
        buy: q.reduce(function (s, x) { return s + x.buy; }, 0) / q.length,
        sell: q.reduce(function (s, x) { return s + x.sell; }, 0) / q.length, n: q.length};
    });
  }

  /* ---------- «Живі» дані з відкритих API ---------- */
  function nbuDay(iso) {
    return getJSON(NBU + '&date=' + iso.replace(/-/g, '')).then(function (rows) {
      var m = {};
      (rows || []).forEach(function (r) { if (r.cc) m[r.cc] = r; });
      return m;
    });
  }
  // Якщо знімок застарів (інший день у Києві) — беремо курс НБУ на сьогодні, попередній встановлений і курс на завтра.
  function liveNBU(D) {
    var today = kyivToday();
    var latest = getJSON(NBU).catch(function () { return null; });
    var need = D.nbu.date < today;
    var cur = need ? nbuDay(today).catch(function () { return null; }) : Promise.resolve(null);
    return Promise.all([cur, latest]).then(function (x) {
      var c = x[0], lt = x[1], changed = false;
      var chain = Promise.resolve();
      if (c && c.USD) {
        var prevDate = today, prev = c;
        var step = function (i) {
          if (i >= 5) return Promise.resolve();
          prevDate = addDays(prevDate, -1);
          return nbuDay(prevDate).then(function (p) { prev = p; if (!p.USD || p.USD.rate === c.USD.rate) return step(i + 1); });
        };
        chain = step(0).catch(function () { /* без попереднього — без зміни */ }).then(function () {
          function row(cc, old) {
            var r = c[cc];
            return {cc: cc, name: (old && old.name) || r.txt, rate: r.rate, prev: prev[cc] ? prev[cc].rate : null, next: null};
          }
          var known = {};
          D.nbu.rates = (D.nbu.rates || []).filter(function (r) { return c[r.cc]; }).map(function (r) { known[r.cc] = 1; return row(r.cc, r); });
          Object.keys(c).forEach(function (cc) { if (!known[cc] && METALS.indexOf(cc) < 0) D.nbu.rates.push(row(cc)); });
          D.nbu.metals = METALS.filter(function (cc) { return c[cc]; }).map(function (cc) {
            var old = (D.nbu.metals || []).filter(function (m) { return m.cc === cc; })[0];
            return row(cc, old);
          });
          D.nbu.date = today; D.nbu.prev_date = prevDate; D.nbu.next_date = null; delete D.nbu.stale;
          changed = true;
        });
      }
      return chain.then(function () {
        if (lt && lt.length) {
          var p = lt[0].exchangedate.split('.'), ld = p[2] + '-' + p[1] + '-' + p[0];
          if (ld > D.nbu.date) {
            var m = {};
            lt.forEach(function (r) { m[r.cc] = r.rate; });
            D.nbu.next_date = ld;
            (D.nbu.rates || []).concat(D.nbu.metals || []).forEach(function (r) { r.next = m[r.cc] != null ? m[r.cc] : null; });
            changed = true;
          }
        }
        return changed;
      });
    }).catch(function () { return false; });
  }
  function liveMono(D) {
    return cached('tf8-mono', 5 * 60 * 1000, 'https://api.monobank.ua/bank/currency').then(function (rows) {
      var rates = {}, cross = {}, ts = 0;
      rows.forEach(function (r) {
        if (r.currencyCodeB !== 980) return;
        var cc = r.currencyCodeA === 840 ? 'USD' : r.currencyCodeA === 978 ? 'EUR' : null;
        if (cc && r.rateBuy) { rates[cc] = {buy: r.rateBuy, sell: r.rateSell}; ts = Math.max(ts, r.date || 0); }
        else if (CROSS[r.currencyCodeA] && r.rateCross) cross[CROSS[r.currencyCodeA]] = r.rateCross;
      });
      if (!rates.USD) return false;
      var b = (D.banks || []).filter(function (x) { return x.id === 'mono'; })[0];
      if (!b) { b = {id: 'mono', name: 'monobank', kind: 'безготівковий (картка)', source: 'https://api.monobank.ua'}; (D.banks = D.banks || []).push(b); }
      b.rates = rates; b.cross = cross; delete b.stale;
      b.updated = ts ? new Date(ts * 1000).toISOString() : b.updated;
      recalcAvg(D);
      return true;
    }).catch(function () { return false; });
  }
  function liveCrypto(D) {
    var url = 'https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=' + COINS.join(',') + '&price_change_percentage=24h,7d,30d,1y';
    return cached('tf8-cg', 2 * 60 * 1000, url).then(function (rows) {
      if (!rows || !rows.length) return false;
      rows.sort(function (a, b) { return (b.market_cap || 0) - (a.market_cap || 0); });
      D.crypto = rows.map(function (r) {
        return {id: r.id, sym: String(r.symbol).toUpperCase(), name: r.name, usd: r.current_price, cap: r.market_cap,
          ch24: r.price_change_percentage_24h_in_currency, ch7: r.price_change_percentage_7d_in_currency,
          ch30: r.price_change_percentage_30d_in_currency, ch365: r.price_change_percentage_1y_in_currency};
      });
      D.crypto_updated = kyivNowIso();
      return true;
    }).catch(function () { return false; });
  }

  /* ---------- Віджет «Курс сьогодні» ---------- */
  function widget(el, D) {
    var rows = ['USD', 'EUR'].map(function (cc) {
      var r = nbuRow(D, cc) || {};
      var a = (D.avg || {})[cc] || {};
      return '<tr><th scope="row">' + (cc === 'USD' ? '$ USD' : '€ EUR') + '</th><td><b>' + n(r.rate, 2) + '</b> ' + delta(r.rate, r.prev) +
        '</td><td>' + n(a.buy, 2) + ' / ' + n(a.sell, 2) + '</td></tr>';
    }).join('');
    el.innerHTML = '<div class="fxw-h"><b>Курс сьогодні</b><span>НБУ на ' + dmy(D.nbu.date) + ' · оновлено ' + hm(D.updated) + '</span></div>' +
      '<table class="fxw-t"><thead><tr><th scope="col">Валюта</th><th scope="col">НБУ</th><th scope="col">Банки: купівля / продаж</th></tr></thead><tbody>' + rows + '</tbody></table>' +
      '<a class="fxw-a" href="/kursy-valyut/">Усі курси, конвертер і графік →</a>';
  }

  /* ---------- Таблиці сторінок ---------- */
  function nbuTable(el, D) {
    var set = el.getAttribute('data-fx-nbu'), list = D.nbu.rates || [];
    if (set === 'main') list = MAIN_SET.map(function (cc) { return nbuRow(D, cc); }).filter(Boolean);
    else if (set && set !== 'all') list = list.filter(function (r) { return set.split(',').indexOf(r.cc) >= 0; });
    el.innerHTML = list.map(function (r) {
      var nx = r.next != null && D.nbu.next_date ? '<td>' + n(r.next) + '</td>' : '';
      return '<tr><th scope="row">' + esc(r.cc) + ' <small>' + esc(r.name) + '</small></th><td><b>' + n(r.rate) + '</b></td><td>' + delta(r.rate, r.prev) + '</td>' + nx + '</tr>';
    }).join('');
    var h = el.closest('table').querySelector('[data-fx-next-h]');
    if (h) { h.hidden = !D.nbu.next_date; if (D.nbu.next_date) h.textContent = 'На ' + dmy(D.nbu.next_date); }
  }
  function bankTable(el, D) {
    var ccs = (el.getAttribute('data-cc') || 'USD,EUR').split(',');
    var best = {};
    ccs.forEach(function (cc) { best[cc] = bestOf(D, cc); });
    var rows = (D.banks || []).map(function (b) {
      var cells = ccs.map(function (cc) {
        var q = (b.rates || {})[cc] || {}, bb = best[cc];
        return '<td' + (bb && bb.buy === b ? ' class="fxbest"' : '') + '>' + n(q.buy, 2) + '</td><td' + (bb && bb.sell === b ? ' class="fxbest"' : '') + '>' + n(q.sell, 2) + '</td>';
      }).join('');
      return '<tr><th scope="row">' + esc(b.name) + ' <small>' + esc(b.kind) + (b.stale ? ', дані застарілі' : '') + '</small></th>' + cells + '</tr>';
    });
    var avg = ccs.map(function (cc) { var a = (D.avg || {})[cc] || {}; return '<td><b>' + n(a.buy, 2) + '</b></td><td><b>' + n(a.sell, 2) + '</b></td>'; }).join('');
    rows.push('<tr class="fxavg"><th scope="row">Середній курс <small>за джерелами вище</small></th>' + avg + '</tr>');
    el.innerHTML = rows.join('');
  }
  function bestList(el, D) {
    el.innerHTML = (el.getAttribute('data-cc') || 'USD,EUR').split(',').map(function (cc) {
      var b = bestOf(D, cc), a = (D.avg || {})[cc];
      if (!b || !a) return '';
      return '<li><b>' + cc + ':</b> продати найвигідніше — ' + n(b.buy.rates[cc].buy, 2) + ' ₴ (' + esc(b.buy.name) + ', ' + esc(b.buy.kind) + '); купити — ' +
        n(b.sell.rates[cc].sell, 2) + ' ₴ (' + esc(b.sell.name) + ', ' + esc(b.sell.kind) + '); спред середнього курсу — ' + n(a.sell - a.buy, 2) + ' ₴</li>';
    }).join('');
  }
  function crossTable(el, D) {
    var cc = el.getAttribute('data-cc'), b = (D.banks || []).filter(function (x) { return x.id === 'mono'; })[0];
    var v = b && b.cross ? b.cross[cc] : null, r = nbuRate(D, cc);
    el.innerHTML = '<tr><th scope="row">monobank <small>крос-курс для операцій карткою</small></th><td><b>' + (v ? n(v, 4) : '—') + '</b>' +
      (v && r ? ' (' + pct((v - r) / r * 100) + ' до НБУ)' : '') + '</td></tr>';
  }
  // Середній готівковий курс усіх банків (НБУ, kursf) і обсяги обміну населення (TRADFI8-332).
  function mln(x) { return x == null ? '—' : n(x / 1e6, 1) + ' млн $'; }
  function cashTable(el, D) {
    var c = D.nbu_cash || {}, R = c.rates || {};
    el.innerHTML = (el.getAttribute('data-cc') || HIST.join(',')).split(',').map(function (cc) {
      var q = R[cc];
      if (!q) return '';
      var row = nbuRow(D, cc);
      return '<tr><th scope="row">' + cc + ' <small>' + esc(row ? row.name : cc) + '</small></th><td><b>' + n(q.buy, 2) + '</b></td><td><b>' + n(q.sell, 2) + '</b></td><td>' +
        n(q.sell - q.buy, 2) + '</td><td>' + n(row ? row.rate : null, 2) + '</td></tr>';
    }).join('');
    $$('[data-fx-cashdate]').forEach(function (s) { s.textContent = dmy(c.date); });
  }
  function peopleLine(el, D) {
    var c = D.nbu_cash || {}, p = c.people || {};
    if (!p.cash_bought) { el.textContent = ''; return; }
    var bal = (p.cash_bought || 0) - (p.cash_sold || 0);
    el.innerHTML = 'За ' + dmy(c.date) + ' населення купило в банках готівкової валюти на <b>' + mln(p.cash_bought) + '</b>, продало — на <b>' + mln(p.cash_sold) +
      '</b> (у доларовому еквіваленті); ' + (bal >= 0 ? 'купівля переважала' : 'продаж переважав') + ' на ' + mln(Math.abs(bal)) +
      '. Разом із безготівковими операціями: купили на ' + mln(p.all_bought) + ', продали на ' + mln(p.all_sold) + '.';
  }
  function metalsTable(el, D) {
    el.innerHTML = (D.nbu.metals || []).map(function (r) {
      return '<tr><th scope="row">' + esc(r.name) + ' <small>' + r.cc + '</small></th><td><b>' + n(r.rate, 2) + '</b></td><td>' + n(r.rate / OZ, 2) + '</td><td>' + delta(r.rate, r.prev) + '</td></tr>';
    }).join('');
  }
  // Якщо є свіжі дані CoinMarketCap (crypto_cmc.json у гілці kursy-data) — показуємо їх як є, з підписом
  // «Data provided by CoinMarketCap.com» (умова CMC) і без змішування з іншими джерелами; інакше — CoinGecko.
  var CMC = null;
  var FNG = {'extreme fear': 'крайній страх', 'fear': 'страх', 'neutral': 'нейтрально', 'greed': 'жадібність', 'extreme greed': 'крайня жадібність'};
  function cmcFresh() { return !!(CMC && CMC.coins && CMC.coins.length && (Date.now() - Date.parse(CMC.updated)) < 3 * 3600 * 1000); }
  function cryptoTable(el, D) {
    var lim = +el.getAttribute('data-limit') || 0, usd = nbuRate(D, 'USD'), cmc = cmcFresh();
    var list = (cmc ? CMC.coins : (D.crypto || [])).slice(0, lim || undefined);
    var lastH = el.closest('table').querySelectorAll('thead th')[6];
    if (lastH) lastH.textContent = cmc ? '90 днів' : 'Рік';
    el.innerHTML = list.map(function (c) {
      return '<tr><th scope="row">' + esc(c.name) + ' <small>' + esc(c.sym) + '</small></th><td><b>' + n(c.usd, 2) + '</b></td><td>' + (usd ? n(c.usd * usd, 2) : '—') +
        '</td><td>' + pct(c.ch24, true) + '</td><td class="hide-s">' + pct(c.ch7, true) + '</td><td class="hide-s">' + pct(c.ch30, true) + '</td><td class="hide-s">' + pct(cmc ? c.ch90 : c.ch365, true) +
        '</td><td class="hide-s">' + (c.cap ? n(c.cap / 1e9, 1) + ' млрд $' : '—') + '</td></tr>';
    }).join('');
    var upd = cmc ? CMC.updated : D.crypto_updated;
    $$('[data-fx-crupd]').forEach(function (s) { s.textContent = dmy(upd) + ' о ' + hm(upd); });
    $$('[data-fx-crsrc]').forEach(function (s) {
      s.innerHTML = cmc ? 'Data provided by <a href="https://coinmarketcap.com/" rel="noopener">CoinMarketCap.com</a>'
        : 'Ціни — з відкритого API <a href="https://www.coingecko.com/" rel="noopener">CoinGecko</a>';
    });
    $$('[data-fx-market]').forEach(function (m) {
      var k = cmc ? (CMC.market || {}) : {};
      var parts = [];
      if (k.cap) parts.push('<div><span>Капіталізація ринку</span><b>' + n(k.cap / 1e12, 2) + ' трлн $</b>' + (k.cap_ch24 != null ? ' ' + pct(k.cap_ch24, true) : '') + '</div>');
      if (k.btc_dom) parts.push('<div><span>Частка біткоїна</span><b>' + n(k.btc_dom, 1) + '%</b></div>');
      if (k.fng != null) parts.push('<div><span>Індекс страху й жадібності</span><b>' + esc(k.fng) + ' / 100</b> ' + esc(FNG[String(k.fng_label || '').toLowerCase()] || k.fng_label || '') + '</div>');
      m.innerHTML = parts.join('');
      m.hidden = !parts.length;
    });
  }
  function matrixTable(el, D) {
    var ccs = ['UAH'].concat(HIST);
    el.innerHTML = ccs.map(function (a) {
      return '<tr><th scope="row">1 ' + a + '</th>' + ccs.map(function (b) {
        var ra = nbuRate(D, a), rb = nbuRate(D, b);
        return '<td>' + (a === b ? '—' : (ra && rb ? n(ra / rb, 4) : '—')) + '</td>';
      }).join('') + '</tr>';
    }).join('');
  }
  function quickTable(el, D) {
    el.innerHTML = [1, 10, 50, 100, 500, 1000, 5000].map(function (x) {
      return '<tr><th scope="row">' + n(x, 0) + '</th>' + HIST.map(function (cc) { var r = nbuRate(D, cc); return '<td>' + (r ? n(x * r, 2) + ' ₴' : '—') + '</td>'; }).join('') + '</tr>';
    }).join('');
  }
  function changesTable(el, H, D) {
    el.innerHTML = (el.getAttribute('data-cc') || HIST.join(',')).split(',').map(function (cc) {
      var pts = H[cc] || [];
      if (!pts.length) return '';
      var last = pts[pts.length - 1], cur = last[1], lastD = last[0];
      var live = D && nbuRow(D, cc);
      if (live && D.nbu.date > lastD) { cur = live.rate; lastD = D.nbu.date; }
      var cells = [7, 30, 365].map(function (k) {
        var t = addDays(lastD, -k), base = null;
        for (var i = 0; i < pts.length && pts[i][0] <= t; i++) base = pts[i][1];
        return '<td>' + (base ? pct((cur - base) / base * 100) : '—') + '</td>';
      }).join('');
      var name = live ? live.name : cc;
      return '<tr><th scope="row">' + cc + ' <small>' + esc(name) + '</small></th><td><b>' + n(cur) + '</b></td>' + cells + '</tr>';
    }).join('');
  }
  function stamp(D) {
    $$('[data-fx-updated]').forEach(function (el) { el.textContent = dmy(D.updated) + ' о ' + hm(D.updated) + ' (Київ)'; });
    $$('[data-fx-nbudate]').forEach(function (el) { el.textContent = dmy(D.nbu.date); });
  }

  /* ---------- Конвертер ---------- */
  var conv = null;
  function converter(box) {
    var amt = box.querySelector('#fx-amt'), from = box.querySelector('#fx-from'), to = box.querySelector('#fx-to'),
        mode = box.querySelector('#fx-mode'), out = box.querySelector('#fx-out'), note = box.querySelector('#fx-cnote'),
        swap = box.querySelector('#fx-swap'), D = null, filled = false;
    function fill(sel, def) {
      var v = filled ? sel.value : def;
      var list = [{cc: 'UAH', name: 'Гривня'}].concat(D.nbu.rates || []);
      sel.innerHTML = list.map(function (r) { return '<option value="' + r.cc + '">' + r.cc + ' — ' + esc(r.name) + '</option>'; }).join('');
      sel.value = v;
    }
    // Скільки гривень за 1 одиницю валюти: продаєте валюту — курс купівлі банку, купуєте — курс продажу.
    function uahPer(cc, side) {
      if (cc === 'UAH') return 1;
      if (mode.value === 'bank') { var a = (D.avg || {})[cc]; return a ? a[side] : null; }
      if (mode.value === 'best') { var b = bestOf(D, cc); return b ? b[side].rates[cc][side] : null; }
      return nbuRate(D, cc);
    }
    function calc() {
      if (!D) return;
      var x = parseFloat(String(amt.value).replace(',', '.')) || 0, f = from.value, t = to.value;
      var r1 = uahPer(f, 'buy'), r2 = uahPer(t, 'sell');
      if (r1 == null || r2 == null) {
        out.textContent = '—';
        note.textContent = 'Курс купівлі й продажу банків є лише для USD і EUR. Для інших валют оберіть курс НБУ.';
        return;
      }
      out.textContent = n(x * r1 / r2, 2) + ' ' + t;
      if (mode.value === 'nbu') note.textContent = 'Офіційний курс НБУ на ' + dmy(D.nbu.date) + ' (1 ' + f + ' = ' + n(r1 / r2, 4) + ' ' + t + '). Банки міняють за власним курсом.';
      else note.textContent = (mode.value === 'best' ? 'Найвигідніший курс серед банків у таблиці' : 'Середній курс банків') +
        ': продаєте валюту — за курсом купівлі, купуєте — за курсом продажу. У вашому банку курс може відрізнятися.';
    }
    [amt, from, to, mode].forEach(function (e) { e.addEventListener('input', calc); e.addEventListener('change', calc); });
    swap.addEventListener('click', function () { var v = from.value; from.value = to.value; to.value = v; calc(); });
    return function (data) {
      D = data;
      fill(from, from.getAttribute('data-def') || 'USD'); fill(to, 'UAH'); filled = true;
      calc();
    };
  }

  /* ---------- Графік ---------- */
  function chart(box, H, getLong) {
    var svg = box.querySelector('svg'), info = box.querySelector('.fxc-info'), cc = box.getAttribute('data-cc') || 'USD', days = 30, L = null;
    function draw() {
      var src = days > 366 ? L : H;
      if (!src) { info.textContent = 'Завантажуємо історію курсу…'; return; }
      var pts = src[cc] || [];
      if (!pts.length) return;
      var from = addDays(pts[pts.length - 1][0], -days);
      pts = pts.filter(function (p) { return p[0] >= from; });
      var W = 640, Hh = 240, pl = 8, pr = 8, pt = 22, pb = 22;
      var vals = pts.map(function (p) { return p[1]; }), mn = Math.min.apply(null, vals), mx = Math.max.apply(null, vals);
      var lo = mn, hi = mx, pad = (mx - mn) * 0.08 || 0.1; mn -= pad; mx += pad;
      var X = function (i) { return pl + i * (W - pl - pr) / Math.max(1, pts.length - 1); },
          Y = function (v) { return pt + (mx - v) * (Hh - pt - pb) / (mx - mn); };
      var line = pts.map(function (p, i) { return (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(p[1]).toFixed(1); }).join(' ');
      var area = line + ' L' + X(pts.length - 1).toFixed(1) + ' ' + (Hh - pb) + ' L' + X(0).toFixed(1) + ' ' + (Hh - pb) + ' Z';
      var first = pts[0][1], end = pts[pts.length - 1][1], ch = (end - first) / first * 100;
      svg.innerHTML = '<path d="' + area + '" fill="#0a84ff" opacity=".10"/><path d="' + line + '" fill="none" stroke="#0a84ff" stroke-width="2.5" stroke-linejoin="round"/>' +
        '<text x="' + pl + '" y="14" font-size="12" fill="#6e6e73">макс. ' + n(hi, 2) + '</text>' +
        '<text x="' + (W - pr) + '" y="14" font-size="12" fill="#6e6e73" text-anchor="end">мін. ' + n(lo, 2) + '</text>' +
        '<text x="' + pl + '" y="' + (Hh - 6) + '" font-size="12" fill="#6e6e73">' + dmy(pts[0][0]) + '</text>' +
        '<text x="' + (W - pr) + '" y="' + (Hh - 6) + '" font-size="12" fill="#6e6e73" text-anchor="end">' + dmy(pts[pts.length - 1][0]) + '</text>' +
        '<line id="fxc-cur" x1="0" x2="0" y1="' + pt + '" y2="' + (Hh - pb) + '" stroke="#1d1d1f" stroke-width="1" opacity="0"/>';
      var label = days > 366 ? Math.round(days / 365) + ' р.' : days + ' дн.';
      var summary = 'За ' + label + ': <b>' + n(first, 2) + ' → ' + n(end, 2) + ' ₴</b> (' + (ch >= 0 ? '+' : '−') + n(Math.abs(ch), 2) + '%) · мінімум ' + n(lo, 2) + ' · максимум ' + n(hi, 2);
      svg.setAttribute('aria-label', 'Курс ' + cc + ' за НБУ за ' + label + ': з ' + n(first) + ' до ' + n(end) + ' грн');
      info.innerHTML = summary;
      var cur = svg.querySelector('#fxc-cur');
      svg.onpointermove = function (e) {
        var r = svg.getBoundingClientRect(), x = (e.clientX - r.left) * W / r.width;
        var i = Math.max(0, Math.min(pts.length - 1, Math.round((x - pl) * (pts.length - 1) / (W - pl - pr))));
        cur.setAttribute('x1', X(i)); cur.setAttribute('x2', X(i)); cur.setAttribute('opacity', '.35');
        info.innerHTML = dmy(pts[i][0]) + ': <b>' + n(pts[i][1], 4) + ' ₴</b> за 1 ' + cc + ' · ' + summary;
      };
      svg.onpointerleave = function () { cur.setAttribute('opacity', '0'); info.innerHTML = summary; };
    }
    function press(attr, b) { $$('[' + attr + ']', box).forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }); }
    $$('[data-days]', box).forEach(function (b) {
      b.addEventListener('click', function () {
        days = +b.getAttribute('data-days'); press('data-days', b);
        if (days > 366 && !L) getLong().then(function (x) { L = x; draw(); });
        draw();
      });
    });
    $$('[data-ccy]', box).forEach(function (b) {
      b.addEventListener('click', function () { cc = b.getAttribute('data-ccy'); press('data-ccy', b); draw(); });
    });
    draw();
  }

  /* ---------- Архів НБУ за датою ---------- */
  function archive(form, getD) {
    var inp = form.querySelector('#fx-adate'), tb = document.querySelector('[data-fx-archive]'), note = document.getElementById('fx-anote');
    var today = kyivToday();
    inp.max = today;
    if (!inp.value) inp.value = addDays(today, -365);
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var d = inp.value;
      if (!d) return;
      note.textContent = 'Завантажуємо курс НБУ на ' + dmy(d) + '…';
      nbuDay(d).then(function (m) {
        var D = getD();
        var ccs = MAIN_SET.concat(METALS.slice(0, 1));
        var rows = ccs.filter(function (cc) { return m[cc]; }).map(function (cc) {
          var then = m[cc].rate, now = D ? nbuRate(D, cc) || ((D.nbu.metals || []).filter(function (x) { return x.cc === cc; })[0] || {}).rate : null;
          return '<tr><th scope="row">' + cc + ' <small>' + esc(m[cc].txt) + '</small></th><td><b>' + n(then) + '</b></td><td>' + n(now) + '</td><td>' + (now ? pct((now - then) / then * 100) : '—') + '</td></tr>';
        });
        if (!rows.length) { note.textContent = 'На ' + dmy(d) + ' НБУ не повернув курсів. Спробуйте іншу дату.'; return; }
        tb.innerHTML = rows.join('');
        tb.closest('table').hidden = false;
        note.textContent = 'Офіційний курс НБУ на ' + dmy(d) + ' з API Національного банку. «Зміна відтоді» — наскільки валюта подорожчала (червоний) чи подешевшала (зелений) до сьогодні.';
      }).catch(function () { note.textContent = 'Не вдалося отримати дані НБУ. Спробуйте пізніше або відкрийте сайт НБУ.'; });
    });
  }

  /* ---------- Запуск ---------- */
  var widgets = $$('[data-fxw]'), page = document.getElementById('fx-page');
  if (!widgets.length && !page) return;
  var DATA = null, HISTORY = null;
  function render(D) {
    DATA = D;
    widgets.forEach(function (el) { widget(el, D); });
    if (!page) return;
    stamp(D);
    $$('[data-fx-nbu]').forEach(function (el) { nbuTable(el, D); });
    $$('[data-fx-banks]').forEach(function (el) { bankTable(el, D); });
    $$('[data-fx-best]').forEach(function (el) { bestList(el, D); });
    $$('[data-fx-cross]').forEach(function (el) { crossTable(el, D); });
    $$('[data-fx-metals]').forEach(function (el) { metalsTable(el, D); });
    $$('[data-fx-cash]').forEach(function (el) { cashTable(el, D); });
    $$('[data-fx-people]').forEach(function (el) { peopleLine(el, D); });
    $$('[data-fx-crypto]').forEach(function (el) { cryptoTable(el, D); });
    $$('[data-fx-matrix]').forEach(function (el) { matrixTable(el, D); });
    $$('[data-fx-quick]').forEach(function (el) { quickTable(el, D); });
    if (HISTORY) $$('[data-fx-chg]').forEach(function (el) { changesTable(el, HISTORY, D); });
    var box = document.getElementById('fx-conv');
    if (box) { conv = conv || converter(box); conv(D); }
  }
  newest('rates.json', 'updated').then(function (D) {
    if (!D) return;
    render(D);
    var jobs = [liveNBU(D), liveMono(D)];
    if (document.querySelector('[data-fx-crypto]')) {
      jobs.push(getJSON(REMOTE + 'crypto_cmc.json').then(function (x) { CMC = x; return cmcFresh(); }, function () { return false; })
        .then(function (fresh) { return fresh ? true : liveCrypto(D); }));
    }
    jobs.forEach(function (j) { j.then(function (changed) { if (changed) render(D); }); });
  });
  var form = document.getElementById('fx-archive');
  if (form) archive(form, function () { return DATA; });
  var needH = document.getElementById('fx-chart') || document.querySelector('[data-fx-chg]');
  if (needH) newest('nbu_history.json', 'updated').then(function (H) {
    if (!H) return;
    HISTORY = H;
    $$('[data-fx-chg]').forEach(function (el) { changesTable(el, H, DATA); });
    var ch = document.getElementById('fx-chart');
    if (ch) chart(ch, H, function () { return newest('nbu_history_long.json', 'updated').then(function (x) { return x || H; }); });
  });
})();
