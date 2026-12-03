/* Гра TradFi8 «Фінансова свобода» — власна гра редакції TradFi8.
   Рушій (newGame, nextMonth, act, …) не залежить від сторінки: його можна перевірити в Node
   (_build/hra_sim.js). Інтерфейс запускається, лише якщо на сторінці є #hra.
   Цифри умовні й спрощені: так гра триває 10–20 хвилин, а не 20 років. */
(function (root) {
  'use strict';

  // ---------- Дані ----------
  var DEP_RATE = 0.008;          // депозит: 0,8 % на місяць після податків (умовно)
  var CRISIS_RATE = 0.45;        // «швидкий кредит», коли бракує грошей: 45 % на рік
  var CHILD_COST = 2500;
  var MAX_MONTHS = 240;
  var INFLATION = 0.05;          // раз на рік: ціни +5 %, зарплата й оренда індексуються
  var MAX_DTI = 0.5;             // банк не дає кредит, якщо всі платежі > 50 % доходу

  var PROFS = [
    {id: 'teacher', name: 'Вчитель', icon: '📚', salary: 16000, cash: 15000,
     exp: {'Житло й комуналка': 4000, 'Їжа': 5000, 'Транспорт': 1200, 'Інше': 2800}, loans: []},
    {id: 'nurse', name: 'Медсестра', icon: '🩺', salary: 15000, cash: 10000,
     exp: {'Житло й комуналка': 3800, 'Їжа': 4800, 'Транспорт': 1000, 'Інше': 2200},
     loans: [{name: 'Кредитна картка', balance: 20000, rate: 0.40, payment: 1200}]},
    {id: 'seller', name: 'Продавець-консультант', icon: '🛍️', salary: 14000, cash: 5000,
     exp: {'Житло й комуналка': 3500, 'Їжа': 4500, 'Транспорт': 900, 'Інше': 2100},
     loans: [{name: 'Розстрочка на смартфон', balance: 12000, rate: 0.25, payment: 1100}]},
    {id: 'accountant', name: 'Бухгалтер', icon: '🧮', salary: 28000, cash: 40000,
     exp: {'Житло й комуналка': 6500, 'Їжа': 7000, 'Транспорт': 2000, 'Інше': 4000}, loans: []},
    {id: 'driver', name: 'Водій-далекобійник', icon: '🚚', salary: 35000, cash: 20000,
     exp: {'Житло й комуналка': 6000, 'Їжа': 8000, 'Транспорт': 2500, 'Інше': 5000},
     loans: [{name: 'Кредит на авто', balance: 250000, rate: 0.20, payment: 7000}]},
    {id: 'sales', name: 'Менеджер з продажів', icon: '📈', salary: 32000, cash: 15000,
     exp: {'Житло (оренда)': 9000, 'Їжа': 7000, 'Транспорт': 2000, 'Інше': 4000},
     loans: [{name: 'Кредитна картка', balance: 50000, rate: 0.40, payment: 3000}]},
    {id: 'doctor', name: 'Лікар', icon: '⚕️', salary: 40000, cash: 30000,
     exp: {'Житло й комуналка': 8000, 'Їжа': 8000, 'Транспорт': 3000, 'Інше': 7000},
     loans: [{name: 'Іпотека', balance: 700000, rate: 0.10, payment: 7500}]},
    {id: 'dev', name: 'IT-розробник', icon: '💻', salary: 90000, cash: 60000,
     exp: {'Житло (оренда)': 20000, 'Їжа': 12000, 'Транспорт': 3000, 'Інше': 10000},
     loans: [{name: 'Кредит на авто', balance: 600000, rate: 0.18, payment: 18000}]}
  ];

  // Угоди: cost — скільки платите зараз, income — грошовий потік на місяць,
  // value/debt — ринкова ціна й борг (для нерухомості з іпотекою).
  var DEALS = [
    {id: 'coffee', type: 'biz', name: 'Кавовий автомат біля університету', cost: 45000, income: 1500,
     text: 'Власник продає робочий автомат разом із місцем. Студенти п’ють каву щодня.'},
    {id: 'online', type: 'biz', name: 'Власний онлайн-курс', cost: 20000, income: 700,
     text: 'Записати курс про те, що ви добре вмієте. Платформа продає його без вашої участі.'},
    {id: 'taxi', type: 'biz', name: 'Вживане авто в оренду таксистові', cost: 140000, income: 4200,
     text: 'Водій орендує авто й щомісяця платить фіксовану суму. Ремонт — на вас.'},
    {id: 'garage', type: 'realty', name: 'Гараж під оренду', cost: 150000, income: 2000, value: 150000, debt: 0,
     text: 'Гараж у спальному районі. Орендарі знаходяться швидко.'},
    {id: 'parking', type: 'realty', name: 'Паркомісце в новобудові', cost: 220000, income: 2600, value: 220000, debt: 0,
     text: 'Підземний паркінг біля метро. Попит стабільний.'},
    {id: 'cafe', type: 'biz', name: 'Частка в кав’ярні знайомого', cost: 80000, income: 2800, risky: true,
     text: 'Знайомий відкриває кав’ярню й шукає партнера. Прибуток високий, але бізнес новий.'},
    {id: 'toys', type: 'biz', name: 'Автомат з іграшками в торговому центрі', cost: 25000, income: 900,
     text: 'Невеликий автомат «витягни іграшку». Оренда місця вже врахована.'},
    {id: 'photo', type: 'biz', name: 'Частка у фотостудії з погодинною орендою', cost: 35000, income: 1250,
     text: 'Фотографи бронюють студію погодинно. Ви — один із трьох співвласників.'},
    {id: 'bikes', type: 'biz', name: 'Два електровелосипеди в оренду кур’єрам', cost: 70000, income: 2500,
     text: 'Кур’єри орендують велосипеди щотижня. Акумулятори з часом доведеться міняти.'},
    {id: 'vending', type: 'biz', name: 'Три автомати з водою', cost: 60000, income: 1900,
     text: 'Автомати з питною водою в житлових комплексах. Обслуговування — раз на тиждень.'},
    {id: 'studio', type: 'realty', big: true, name: 'Квартира-студія під оренду', cost: 300000, income: 5000,
     value: 1400000, debt: 1100000,
     text: 'Студія в новобудові. Внесок 300 000 ₴, решта — іпотека. Оренда покриває платіж і дає +5 000 ₴ на місяць.'},
    {id: 'flat1', type: 'realty', big: true, name: 'Однокімнатна квартира біля університету', cost: 450000, income: 7000,
     value: 1900000, debt: 1450000,
     text: 'Здається студентам. Після платежу за іпотекою лишається +7 000 ₴ на місяць.'},
    {id: 'laundry', type: 'biz', big: true, name: 'Пральня самообслуговування', cost: 600000, income: 14000,
     text: 'Готовий бізнес із клієнтами. Потрібен адміністратор на кілька годин на тиждень.'},
    {id: 'house4', type: 'realty', big: true, name: 'Будинок на 4 квартири', cost: 1200000, income: 24000,
     value: 4500000, debt: 3300000,
     text: 'Чотири квартири, усі здані. Внесок 1 200 000 ₴, решта — іпотека.'},
    {id: 'wash', type: 'biz', big: true, name: 'Автомийка самообслуговування', cost: 1500000, income: 36000,
     text: 'Чотири пости на жвавій вулиці. Продавець переїжджає й віддає бізнес дешевше.'},
    {id: 'store', type: 'realty', big: true, name: 'Склад під оренду', cost: 2500000, income: 60000,
     value: 7000000, debt: 4500000,
     text: 'Склад біля об’їзної дороги, довгий договір з орендарем.'}
  ];

  var DOODADS = [
    ['Зламалася пральна машина', 'Новий ремонт чи нова машина — неважливо, платити треба зараз.', 6500],
    ['Лікування зубів', 'Відкладати лікування — дорожче. Рахунок — сьогодні.', 9000],
    ['Весілля друзів', 'Подарунок, костюм і дорога.', 5000],
    ['Ремонт авто знайомого, яке ви позичили', 'Позичили авто — заплатили за ремонт.', 12000],
    ['Розбили смартфон', 'Без телефону нікуди: купуєте недорогий.', 8000],
    ['Зимовий одяг для всієї родини', 'Сезон прийшов раніше, ніж знижки.', 7000],
    ['Ремонт у ванній після сусідів зверху', 'Сусіди обіцяють компенсувати колись потім.', 11000],
    ['День народження дитини друзів', 'Подарунок і свято.', 2500]
  ];
  // Що покриває страховка (майно й здоров'я): гравець платить лише франшизу 20 %.
  var INSURED = {'Зламалася пральна машина': 1, 'Лікування зубів': 1, 'Ремонт у ванній після сусідів зверху': 1};

  var BADGES = [
    ['asset', '🏁', 'Перший актив', 'Купити перший актив'],
    ['cushion', '🛟', 'Подушка', 'Тримати на депозиті 3 місячні витрати'],
    ['debtfree', '🕊️', 'Без боргів', 'Закрити всі кредити'],
    ['score', '⭐', 'Відмінна історія', 'Кредитний рейтинг 800+'],
    ['lever', '🏗️', 'Розумний борг', 'Купити актив у кредит, який окупає платіж'],
    ['antifraud', '🛡️', 'Шахраям — ні', 'Двічі розпізнати шахраїв'],
    ['nope', '🧘', 'Сила волі', 'П’ять разів відмовитися від спокус'],
    ['million', '💎', 'Мільйонер', 'Чистий капітал 1 000 000 ₴'],
    ['fast', '🚀', 'Швидка свобода', 'Перемогти за 5 років або швидше'],
    ['clean', '✨', 'Без швидких кредитів', 'Перемогти, жодного разу не взявши швидкий кредит']
  ];

  // ---------- Випадковість (з насінням, щоб можна було перевіряти) ----------
  function rng(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function pick(s, arr) { return arr[Math.floor(s.rnd() * arr.length)]; }
  function round(x, step) { return Math.round(x / step) * step; }

  // ---------- Розрахунки ----------
  function passive(s) {
    var p = Math.round(s.deposit * DEP_RATE);
    s.assets.forEach(function (a) { if (!a.vacant) p += a.income * (a.qty || 1); });
    return p;
  }
  function baseExp(s) {
    var e = 0;
    for (var k in s.exp) e += s.exp[k];
    return e + s.kids * CHILD_COST;
  }
  function loanPay(s) { return s.loans.reduce(function (t, l) { return t + l.payment; }, 0); }
  function expenses(s) { return baseExp(s) + loanPay(s); }
  function salaryNow(s) { return s.jobless > 0 ? 0 : s.salary; }
  function flow(s) { return salaryNow(s) + passive(s) - expenses(s); }
  function unsecured(s) {
    return s.loans.reduce(function (t, l) { return t + (l.secured ? 0 : l.balance); }, 0);
  }
  // ---------- Кредитний рейтинг і банк (умовна шкала 300–900) ----------
  function scoreAdd(s, d) { s.score = Math.max(300, Math.min(900, s.score + d)); }
  function scoreLabel(x) { return x >= 800 ? 'відмінний' : x >= 700 ? 'добрий' : x >= 600 ? 'середній' : 'низький'; }
  function bizRate(s) { return s.score >= 800 ? 0.16 : s.score >= 700 ? 0.2 : s.score >= 600 ? 0.26 : 0; }
  function cashRate(s) { var r = bizRate(s); return r ? r + 0.06 : 0; }
  function payment(amount, rate, months) {
    var r = rate / 12, pay = r ? amount * r / (1 - Math.pow(1 + r, -months)) : amount / months;
    return Math.ceil(pay / 50) * 50;
  }
  function dtiRoom(s) {                         // скільки ще можна платити за кредитами на місяць
    if (s.jobless > 0) return 0;
    return Math.max(0, Math.floor((s.salary + passive(s)) * MAX_DTI - loanPay(s)));
  }
  function maxCashLoan(s) {
    var r = cashRate(s), room = dtiRoom(s);
    if (!r || room < 500) return 0;
    var m = r / 12, amt = room * (1 - Math.pow(1 + m, -24)) / m;
    return Math.max(0, Math.min(Math.floor(amt / 1000) * 1000, s.salary * 10));
  }
  function takeLoan(s, amt) {
    amt = Math.floor(amt / 1000) * 1000;
    if (amt < 1000 || amt > maxCashLoan(s)) return false;
    addLoan(s, 'Кредит готівкою', amt, cashRate(s), 24, false);
    s.cash += amt; s.borrowed++;
    log(s, 'узяли кредит готівкою ' + fmt(amt) + ' під ' + Math.round(cashRate(s) * 100) + '%');
    return true;
  }

  function fundValue(s) { return Math.round(s.fundUnits * s.fundPrice); }
  function netWorth(s) {
    var w = s.cash + s.deposit + fundValue(s);
    s.assets.forEach(function (a) {
      w += a.type === 'realty' ? a.value - a.debt : a.cost * (a.qty || 1);
    });
    return w - s.loans.reduce(function (t, l) { return t + l.balance; }, 0);
  }

  function addLoan(s, name, amount, rate, months, secured) {
    s.loans.push({name: name, balance: amount, rate: rate, payment: payment(amount, rate, months), secured: !!secured});
  }
  function log(s, t) { s.log.unshift('Міс. ' + s.month + ': ' + t); if (s.log.length > 30) s.log.pop(); }

  // Якщо готівки бракує, різницю закриває дорогий «швидкий кредит» — як у житті без подушки.
  function cover(s) {
    if (s.cash >= 0) return;
    if (s.deposit > 0) {
      var take = Math.min(s.deposit, -s.cash);
      s.deposit -= take; s.cash += take;
      log(s, 'зняли з депозиту ' + fmt(take) + ', щоб закрити витрати');
      if (s.cash >= 0) return;
    }
    var need = Math.ceil(-s.cash / 1000) * 1000;
    addLoan(s, 'Швидкий кредит', need, CRISIS_RATE, 24, false);
    s.cash += need;
    s.crisisLoans++; s.crisisThisMonth = true;
    scoreAdd(s, -70);
    log(s, 'не вистачило грошей — узяли швидкий кредит ' + fmt(need));
    if (unsecured(s) > Math.max(150000, s.salary * 10)) s.over = 'lose';
  }

  function checkEnd(s) {
    if (s.over) return;
    var p = passive(s), e = expenses(s);
    if (p >= e && e > 0) { s.over = 'win'; log(s, 'пасивний дохід покрив усі витрати — фінансова свобода!'); }
    else if (s.month >= MAX_MONTHS) s.over = 'time';
    checkBadges(s);
  }

  function newGame(profId, seed) {
    var p = PROFS.filter(function (x) { return x.id === profId; })[0] || PROFS[0];
    var s = {
      prof: p.id, profName: p.name, salary: p.salary, cash: p.cash, exp: {}, kids: 0,
      loans: p.loans.map(function (l) { return {name: l.name, balance: l.balance, rate: l.rate, payment: l.payment, secured: /Іпотека|авто/.test(l.name)}; }),
      assets: [], deposit: 0, fundUnits: 0, fundPrice: 1000, jobless: 0, month: 0,
      card: null, over: null, log: [], crisisLoans: 0, frauds: 0, said_no: 0, antifraud: 0,
      score: p.loans.some(function (l) { return l.rate >= 0.4; }) ? 620 : 650, borrowed: 0, lever: 0,
      insured: false, lent: [], hist: [], badges: {}, hadLoans: p.loans.length > 0,
      seed: (seed === undefined ? Math.floor(Math.random() * 1e9) : seed)
    };
    for (var k in p.exp) s.exp[k] = p.exp[k];
    s.rnd = rng(s.seed);
    s.startExp = expenses(s);
    s.hist.push(netWorth(s));
    return s;
  }

  // ---------- Місяць ----------
  function nextMonth(s) {
    if (s.over || s.card) return s.card;
    s.month++;
    s.crisisThisMonth = false;
    var inc = salaryNow(s) + passive(s), out = expenses(s);
    s.cash += inc - out;
    if (s.jobless > 0) s.jobless--;
    // погашення кредитів
    s.loans.forEach(function (l) {
      var interest = l.balance * l.rate / 12;
      l.balance = Math.max(0, Math.round(l.balance - (l.payment - interest)));
    });
    var closed = s.loans.filter(function (l) { return l.balance <= 0; });
    closed.forEach(function (l) { log(s, 'кредит «' + l.name + '» виплачено'); scoreAdd(s, 10); });
    s.loans = s.loans.filter(function (l) { return l.balance > 0; });
    s.assets.forEach(function (a) { a.vacant = false; });
    // ринок акцій: невеликий ріст у середньому, але з коливаннями
    var g = (s.rnd() + s.rnd() + s.rnd() - 1.5) * 0.08;
    s.fundPrice = Math.max(200, Math.round(s.fundPrice * (1 + 0.007 + g)));
    // борги друзів
    s.lent = s.lent.filter(function (d) {
      if (d.due > s.month) return true;
      if (d.back) { s.cash += d.amt; log(s, 'друг повернув борг ' + fmt(d.amt)); }
      else log(s, 'друг так і не повернув ' + fmt(d.amt));
      return false;
    });
    cover(s);
    if (!s.crisisThisMonth) scoreAdd(s, 2);
    s.hist.push(netWorth(s));
    checkBadges(s);
    checkEnd(s);
    if (s.over) return null;
    s.card = s.month % 12 === 0 ? yearCard(s) : drawCard(s);
    return s.card;
  }

  // Раз на рік: інфляція, індексація й підсумок року.
  function yearCard(s) {
    var y = s.month / 12, before = baseExp(s), was = s.hist[Math.max(0, s.hist.length - 13)], now = netWorth(s);
    return {cat: 'Підсумок року ' + y, kind: 'year', title: 'Минув ' + y + '-й рік',
      text: 'Чистий капітал: ' + fmt(now) + ' (' + (now >= was ? '+' : '') + fmt(now - was) + ' за рік). Кредитний рейтинг: ' + s.score + ' (' + scoreLabel(s.score) + '). ' +
            'Ціни за рік зросли на ' + Math.round(INFLATION * 100) + '%: щомісячні витрати стануть більшими приблизно на ' + fmt(before * INFLATION) +
            '. Зарплату й оренду нерухомості теж проіндексують, а дохід бізнесу, ОВДП і платежі за кредитами не зміняться.',
      lesson: 'Інфляція тихо з’їдає гроші, що лежать без руху. Нерухомість і бізнес частково захищають від неї, а фіксований платіж за кредитом з роками «легшає».',
      opts: [opt('Далі', function (st) {
        for (var k in st.exp) if (k !== 'Страховка') st.exp[k] = round(st.exp[k] * (1 + INFLATION), 100);
        if (st.salary) st.salary = round(st.salary * (1 + INFLATION), 500);
        st.assets.forEach(function (a) { if (a.type === 'realty') a.income = round(a.income * (1 + INFLATION), 50); });
        log(st, 'інфляція +' + Math.round(INFLATION * 100) + '%, індексація зарплати й оренди');
      })]};
  }

  function checkBadges(s) {
    var b = s.badges, e = expenses(s);
    if (s.assets.length || s.fundUnits) b.asset = 1;
    if (s.deposit >= e * 3) b.cushion = 1;
    if (s.hadLoans && !s.loans.length) b.debtfree = 1;
    if (s.score >= 800) b.score = 1;
    if (s.lever) b.lever = 1;
    if (s.antifraud >= 2) b.antifraud = 1;
    if (s.said_no >= 5) b.nope = 1;
    if (netWorth(s) >= 1000000) b.million = 1;
    if (s.over === 'win' && s.month <= 60) b.fast = 1;
    if (s.over === 'win' && !s.crisisLoans) b.clean = 1;
  }

  var WEIGHTS = [['small', 34], ['big', 12], ['fund', 6], ['bond', 5], ['doodad', 13], ['tempt', 9],
                 ['life', 9], ['market', 7], ['risk', 4], ['fraud', 4], ['refi', 4], ['insure', 3], ['friend', 3]];

  function drawCard(s) {
    for (var tries = 0; tries < 30; tries++) {
      var total = 0, r, i;
      WEIGHTS.forEach(function (w) { total += w[1]; });
      r = s.rnd() * total;
      for (i = 0; i < WEIGHTS.length; i++) { r -= WEIGHTS[i][1]; if (r < 0) break; }
      var c = CARDS[WEIGHTS[Math.min(i, WEIGHTS.length - 1)][0]](s);
      if (c) return c;
    }
    return CARDS.doodad(s);
  }

  // cost — скільки готівки потрібно для варіанта; доступність перевіряється в момент вибору.
  function opt(label, fn, cost, ok) { return {label: label, fn: fn, cost: cost || 0, ok: ok}; }
  function canPick(s, o) { return s.cash >= o.cost && (!o.ok || o.ok(s)); }

  function buyDeal(d, own) {
    return function (s) {
      s.cash -= own === undefined ? d.cost : own;
      s.assets.push({id: d.id, type: d.type, name: d.name, cost: d.cost, income: d.income,
                     value: d.value || 0, debt: d.debt || 0, risky: !!d.risky});
      log(s, 'купили «' + d.name + '» (+' + fmt(d.income) + '/міс)');
    };
  }

  var CARDS = {
    small: function (s) { return dealCard(s, DEALS.filter(function (d) { return !d.big; })); },
    big: function (s) { return dealCard(s, DEALS.filter(function (d) { return d.big; })); },
    fund: function (s) {
      var price = s.fundPrice, lots = [1, 10, 50];
      return {cat: 'Можливість', kind: 'deal', title: 'Індексний фонд акцій',
        text: 'Фонд, що повторює широкий ринок акцій. Частка зараз коштує ' + fmt(price) + '. Щомісячного доходу не дає, ціна росте й падає. Продати можна будь-коли.',
        lesson: 'Акції — про довгий строк і зростання вартості, а не про щомісячний дохід. Купуйте частками, а не «на всі».',
        opts: lots.map(function (n) {
          return opt('Купити ' + n + ' ' + plural(n, 'частку', 'частки', 'часток') + ' (' + fmt(n * price) + ')', function (st) {
            st.cash -= n * price; st.fundUnits += n; log(st, 'купили ' + n + ' част. фонду по ' + fmt(price));
          }, n * price);
        }).concat([opt('Пропустити', noop)])};
    },
    bond: function (s) {
      var lot = 10000, lots = [1, 5, 20];
      return {cat: 'Можливість', kind: 'deal', title: 'Аукціон ОВДП',
        text: 'Держава позичає під облігації. Лот — 10 000 ₴, дохід у грі — 100 ₴ на місяць з лота (умовно). Надійно, але повільно.',
        lesson: 'ОВДП — один із найнадійніших інструментів у гривні. Дохід менший, ніж у бізнесу, зате ризик теж менший.',
        opts: lots.map(function (n) {
          return opt('Купити ' + n + ' ' + plural(n, 'лот', 'лоти', 'лотів') + ' (' + fmt(n * lot) + ')', function (st) {
            st.cash -= n * lot;
            var b = st.assets.filter(function (a) { return a.id === 'ovdp'; })[0];
            if (b) b.qty += n; else st.assets.push({id: 'ovdp', type: 'bond', name: 'ОВДП', cost: lot, income: 100, qty: n});
            log(st, 'купили ' + n + ' лот. ОВДП');
          }, n * lot);
        }).concat([opt('Пропустити', noop)])};
    },
    doodad: function (s) {
      var d = pick(s, DOODADS), k = Math.min(2, Math.max(0.6, s.salary / 25000));
      d = [d[0], d[1], round(d[2] * k, 500)];
      var ins = s.insured && INSURED[d[0]], pay = ins ? round(d[2] * 0.2, 100) : d[2];
      return {cat: 'Неочікувані витрати', kind: 'bad', title: d[0],
        text: d[1] + ' Сума: ' + fmt(d[2]) + '.' + (ins ? ' Страховка покриває все, крім франшизи 20%: ви платите ' + fmt(pay) + '.' : ''),
        lesson: ins ? 'Страховка не робить багатшим, але не дає великій витраті зруйнувати бюджет.' : 'Такі витрати трапляються щороку. Подушка на 3–6 місяців витрат робить їх просто неприємністю, а не кредитом.',
        opts: [opt('Заплатити ' + fmt(pay), function (st) { st.cash -= pay; log(st, d[0].toLowerCase() + ': −' + fmt(pay) + (ins ? ' (страховка)' : '')); cover(st); })]};
    },
    tempt: function (s) {
      var list = [
        {t: 'Новий смартфон у розстрочку', x: 'Магазин пропонує флагман: 40 000 ₴ частинами на 12 місяців.',
         l: 'Розстрочка — це теж борг: вона на рік забирає частину вашого грошового потоку.',
         yes: function (st) { addLoan(st, 'Розстрочка на смартфон', 40000, 0.2, 12); }},
        {t: 'Відпустка в кредит', x: 'Тур мрії за 50 000 ₴. Банк оформить кредит за 5 хвилин.',
         l: 'Відпочинок краще оплачувати з окремого «конверта», куди відкладаєте заздалегідь.',
         yes: function (st) { addLoan(st, 'Кредит на відпустку', 50000, 0.4, 12); }},
        {t: 'Нове авто в кредит', x: 'Нове авто за 900 000 ₴: внесок не потрібен, кредит на 5 років. Плюс страховка й обслуговування.',
         l: 'Авто для себе — це пасив: воно щомісяця забирає гроші й дешевшає.',
         yes: function (st) { addLoan(st, 'Кредит на нове авто', 900000, 0.18, 60, true); st.exp['Утримання авто'] = (st.exp['Утримання авто'] || 0) + 3500; }},
        {t: 'Переїзд у більшу квартиру', x: 'Простора квартира в центрі. Оренда й комуналка дорожчі на 7 000 ₴ на місяць.',
         l: 'Коли дохід росте, витрати теж хочуть рости. Багатіє той, хто це стримує.',
         yes: function (st) { var k = Object.keys(st.exp)[0]; st.exp[k] += 7000; }},
        {t: 'Підписки й доставка їжі', x: 'Сервіси, стрімінги, доставка щодня. Разом +3 000 ₴ на місяць.',
         l: 'Дрібні щомісячні платежі непомітно з’їдають гроші, які могли б купувати активи.',
         yes: function (st) { st.exp['Інше'] = (st.exp['Інше'] || 0) + 3000; }}
      ];
      var c = pick(s, list);
      return {cat: 'Спокуса', kind: 'tempt', title: c.t, text: c.x, lesson: c.l,
        opts: [opt('Так, беру', function (st) { c.yes(st); log(st, c.t.toLowerCase() + ' — так'); }),
               opt('Ні, дякую', function (st) { st.said_no++; log(st, c.t.toLowerCase() + ' — відмовилися'); })]};
    },
    life: function (s) {
      var r = s.rnd();
      if (r < 0.25) {
        var up = round(s.salary * 0.1, 500);
        return {cat: 'Життя', kind: 'good', title: 'Підвищення зарплати', text: 'Вас помітили: зарплата зростає на ' + fmt(up) + ' на місяць.',
          lesson: 'Найкраще, що можна зробити з підвищенням, — не підвищувати витрати, а купувати активи.',
          opts: [opt('Чудово', function (st) { st.salary += up; log(st, 'підвищення +' + fmt(up)); })]};
      }
      if (r < 0.42) {
        var cost = round(Math.max(10000, s.salary * 0.6), 1000), gain = round(s.salary * 0.15, 500);
        return {cat: 'Життя', kind: 'deal', title: 'Курс підвищення кваліфікації',
          text: 'Навчання за ' + fmt(cost) + ' — і ви претендуєте на посаду з зарплатою більшою на ' + fmt(gain) + '.',
          lesson: 'Вкладення в знання часто дають найвищу «дохідність».',
          opts: [opt('Навчатися (' + fmt(cost) + ')', function (st) { st.cash -= cost; st.salary += gain; log(st, 'курс: −' + fmt(cost) + ', зарплата +' + fmt(gain)); }, cost),
                 opt('Не зараз', noop)]};
      }
      if (r < 0.6) {
        var b = round(s.salary * 0.5, 500);
        return {cat: 'Життя', kind: 'good', title: 'Премія', text: 'Квартал був вдалий: премія ' + fmt(b) + '.',
          lesson: 'Разові гроші — найкращий шанс поповнити подушку або купити актив.',
          opts: [opt('Отримати ' + fmt(b), function (st) { st.cash += b; log(st, 'премія +' + fmt(b)); })]};
      }
      if (r < 0.72 && s.kids < 2) {
        return {cat: 'Життя', kind: 'good', title: 'У родині поповнення! 👶', text: 'Вітаємо! Щомісячні витрати зростають на ' + fmt(CHILD_COST) + '.',
          lesson: 'Діти — найкраща інвестиція в житті, але бюджет варто переглянути заздалегідь.',
          opts: [opt('Ура!', function (st) { st.kids++; log(st, 'народилася дитина'); })]};
      }
      if (s.jobless === 0) {
        return {cat: 'Життя', kind: 'bad', title: 'Скорочення на роботі', text: 'Компанія скорочує штат. Два наступні місяці ви без зарплати, поки шукаєте нову роботу.',
          lesson: 'Саме для цього потрібна фінансова подушка. Пасивний дохід цього місяця нікуди не зникає.',
          opts: [opt('Шукати нову роботу', function (st) { st.jobless = 2; log(st, 'втрата роботи на 2 міс.'); })]};
      }
      return null;
    },
    market: function (s) {
      var own = s.assets.filter(function (a) { return a.type === 'realty' || a.type === 'biz'; });
      if (own.length && s.rnd() < 0.6) {
        var a = pick(s, own), price;
        if (a.type === 'realty') price = round(a.value * (1.1 + s.rnd() * 0.25), 10000);
        else price = round(a.cost * (1.4 + s.rnd() * 0.8), 1000);
        var get = price - a.debt;
        return {cat: 'Ринок', kind: 'deal', title: 'Покупець на «' + a.name + '»',
          text: 'Вам пропонують ' + fmt(price) + (a.debt ? ' (після погашення іпотеки на руки — ' + fmt(get) + ')' : '') + '. Ви втратите дохід +' + fmt(a.income) + '/міс.',
          lesson: 'Продати актив дорожче, ніж купили, і вкласти гроші в більший — так ростуть капітали. Але інколи краще тримати дохід.',
          opts: [opt('Продати', function (st) {
                   st.cash += get; st.assets.splice(st.assets.indexOf(a), 1);
                   log(st, 'продали «' + a.name + '» за ' + fmt(price));
                 }), opt('Залишити собі', noop)]};
      }
      var up = s.rnd() < 0.5, k = up ? 1.2 : 0.75;
      return {cat: 'Ринок', kind: up ? 'good' : 'bad', title: up ? 'Ринок акцій зріс на 20%' : 'Ринок акцій упав на 25%',
        text: (up ? 'Інвестори радіють.' : 'Новини лякають, усі продають.') + ' Частка індексного фонду тепер коштує ' + fmt(Math.round(s.fundPrice * k)) + '.' +
              (s.fundUnits ? ' У вас ' + s.fundUnits + ' част.' : ''),
        lesson: up ? 'Ріст не вічний: не купуйте на емоціях на піку.' : 'Падіння — звична частина ринку. Хто не панікує й докуповує, у довгому строку зазвичай вигравав.',
        opts: [opt('Зрозуміло', function (st) { st.fundPrice = Math.round(st.fundPrice * k); log(st, up ? 'ринок +20%' : 'ринок −25%'); })]};
    },
    risk: function (s) {
      var own = s.assets.filter(function (a) { return a.type === 'realty' || a.type === 'biz'; });
      if (!own.length) return null;
      var a = pick(s, own);
      if (a.risky && s.rnd() < 0.5) {
        return {cat: 'Ризик', kind: 'bad', title: 'Кав’ярня закрилася', text: 'Знайомий не впорався з конкуренцією. Вашу частку в ' + fmt(a.cost) + ' втрачено.',
          lesson: 'Високий дохід майже завжди означає високий ризик. Не кладіть усе в один кошик.',
          opts: [opt('Прикро', function (st) { st.assets.splice(st.assets.indexOf(a), 1); log(st, 'втратили частку в кав’ярні'); })]};
      }
      if (a.type === 'realty') {
        return {cat: 'Ризик', kind: 'bad', title: 'Орендар з’їхав', text: '«' + a.name + '» стоїть порожнє: цього місяця без доходу, плюс косметичний ремонт 5 000 ₴.',
          lesson: 'У нерухомості бувають простої. Закладайте на них запас у розрахунках.',
          opts: [opt('Зробити ремонт (5 000 ₴)', function (st) { a.vacant = true; st.cash -= 5000; log(st, 'простій «' + a.name + '»'); cover(st); })]};
      }
      var fix = round(Math.max(3000, a.cost * 0.12), 500);
      return {cat: 'Ризик', kind: 'bad', title: 'Поломка: «' + a.name + '»', text: 'Потрібен ремонт за ' + fmt(fix) + '.',
        lesson: 'Будь-який бізнес потребує витрат на обслуговування. Це нормально — головне, щоб вони були в розрахунку.',
        opts: [opt('Відремонтувати', function (st) { st.cash -= fix; log(st, 'ремонт «' + a.name + '» −' + fmt(fix)); cover(st); })]};
    },
    fraud: function (s) {
      if (s.rnd() < 0.5) {
        return {cat: 'Шахраї', kind: 'fraud', title: 'Дзвінок зі «служби безпеки банку»',
          text: 'Ввічливий голос каже, що з вашої картки намагаються списати гроші, і просить назвати код із SMS.',
          lesson: 'Справжній банк ніколи не просить коди, паролі чи CVV. Покладіть слухавку й передзвоніть за номером на картці.',
          opts: [opt('Назвати код', function (st) { var l = Math.round(st.cash * 0.6); st.cash -= l; st.frauds++; log(st, 'шахраї списали ' + fmt(l)); }),
                 opt('Покласти слухавку й передзвонити в банк', function (st) { st.antifraud++; log(st, 'розпізнали шахраїв'); })]};
      }
      return {cat: 'Шахраї', kind: 'fraud', title: 'Платформа «3% на день»',
        text: 'Знайомий у месенджері хвалиться: інвестплатформа платить 3% щодня, «гарантовано». Пропонує вкласти половину заощаджень.',
        lesson: '«Гарантований» високий дохід — головна ознака піраміди. Перевіряйте ліцензію регулятора.',
        opts: [opt('Вкласти половину', function (st) { var l = Math.round(st.cash * 0.5); st.cash -= l; st.frauds++; log(st, 'піраміда забрала ' + fmt(l)); }),
               opt('Відмовитися', function (st) { st.antifraud++; log(st, 'не повелися на піраміду'); })]};
    },
    refi: function (s) {
      var r = bizRate(s), old = s.loans.filter(function (l) { return r && l.rate >= 0.3 && l.rate > r + 0.05; });
      if (!old.length) return null;
      var bal = old.reduce(function (t, l) { return t + l.balance; }, 0), was = old.reduce(function (t, l) { return t + l.payment; }, 0),
          pay = payment(bal, r, 36);
      return {cat: 'Банк', kind: 'good', title: 'Рефінансування дорогих кредитів',
        text: 'Банк бачить ваш рейтинг ' + s.score + ' і пропонує об’єднати ' + old.length + ' ' + plural(old.length, 'дорогий кредит', 'дорогі кредити', 'дорогих кредитів') +
              ' (' + fmt(bal) + ') в один під ' + Math.round(r * 100) + '% на 3 роки. Платіж: ' + fmt(pay) + ' замість ' + fmt(was) + ' на місяць.',
        lesson: 'Рефінансування вигідне, коли нова ставка помітно нижча. Порівнюйте не лише платіж, а й переплату: довший строк — більше відсотків.',
        opts: [opt('Рефінансувати', function (st) {
                 old.forEach(function (l) { st.loans.splice(st.loans.indexOf(l), 1); });
                 addLoan(st, 'Рефінансування', bal, r, 36, false);
                 log(st, 'рефінансували ' + fmt(bal) + ' під ' + Math.round(r * 100) + '%');
               }), opt('Ні, дякую', noop)]};
    },
    insure: function (s) {
      if (s.insured) return null;
      var fee = Math.max(400, round(s.salary * 0.03, 100));
      return {cat: 'Захист', kind: 'deal', title: 'Страховка здоров’я й майна',
        text: 'Страхова пропонує поліс за ' + fmt(fee) + ' на місяць. Лікування й поломки вдома вона покриватиме, крім франшизи 20%.',
        lesson: 'Страхують те, що боляче оплатити з кишені. Читайте договір: що покрито, яка франшиза й ліміти.',
        opts: [opt('Оформити (' + fmt(fee) + '/міс)', function (st) { st.insured = true; st.exp['Страховка'] = fee; log(st, 'оформили страховку ' + fmt(fee) + '/міс'); }),
               opt('Не зараз', noop)]};
    },
    friend: function (s) {
      var amt = round(Math.max(5000, s.salary * 0.6), 1000), back = s.rnd() < 0.6, due = s.month + 3 + Math.floor(s.rnd() * 6);
      return {cat: 'Друзі', kind: 'tempt', title: 'Друг просить позичити ' + fmt(amt),
        text: 'Давній друг обіцяє повернути «за кілька місяців». Розписки не буде.',
        lesson: 'Позичайте лише ту суму, яку готові подарувати. Гроші між друзями повертаються далеко не завжди.',
        opts: [opt('Позичити ' + fmt(amt), function (st) { st.cash -= amt; st.lent.push({amt: amt, due: due, back: back}); log(st, 'позичили другу ' + fmt(amt)); }, amt),
               opt('Відмовити ввічливо', noop)]};
    }
  };

  function dealCard(s, list) {
    var d = pick(s, list), yearly = Math.round(d.income * 12 / d.cost * 100);
    var opts = [opt('Купити за ' + fmt(d.cost), buyDeal(d), d.cost)], extra = '';
    // Купити в кредит: внесок 30 %, решта — кредит на 4 роки (лише без іпотеки в угоді).
    var r = bizRate(s);
    if (!d.debt && r) {
      var own = round(d.cost * 0.3, 1000), amt = d.cost - own, pay = payment(amt, r, 48);
      if (pay <= dtiRoom(s)) {
        var net = d.income - pay;
        extra = ' Банк дає кредит на цю угоду: внесок ' + fmt(own) + ', кредит ' + fmt(amt) + ' під ' + Math.round(r * 100) + '% на 4 роки, платіж ' + fmt(pay) + '/міс — ' +
          (net >= 0 ? 'актив сам окупає платіж (+' + fmt(net) + '/міс).' : 'дохід активу не покриває платіж (' + fmt(net) + '/міс).');
        opts.push(opt('Внесок ' + fmt(own) + ' + кредит', function (st) {
          buyDeal(d, own)(st);
          addLoan(st, 'Кредит на «' + d.name + '»', amt, r, 48, true);
          st.borrowed++; if (net >= 0) st.lever++;
        }, own, function (st) { return payment(amt, r, 48) <= dtiRoom(st); }));
      }
    }
    opts.push(opt('Пропустити', noop));
    return {cat: d.big ? 'Велика угода' : 'Мала угода', kind: 'deal', title: d.name,
      text: d.text + ' Ціна для вас: ' + fmt(d.cost) + '. Грошовий потік: +' + fmt(d.income) + ' на місяць (≈' + yearly + '% на рік від вкладених грошей).' + extra,
      lesson: extra ? 'Кредит на актив — «добрий борг», лише якщо дохід активу більший за платіж і ви переживете, якщо актив простоюватиме.'
                    : 'Актив — те, що кладе гроші вам у кишеню. Порівнюйте, скільки він дає на кожну вкладену гривню.',
      opts: opts};
  }
  function noop() {}

  function act(s, i) {
    var c = s.card;
    if (!c || !c.opts[i] || !canPick(s, c.opts[i])) return false;
    c.opts[i].fn(s);
    s.card = null;
    checkEnd(s);
    return true;
  }

  // ---------- Дії гравця між картками ----------
  function toDeposit(s, amt) { amt = Math.min(Math.max(0, Math.floor(amt)), s.cash); s.cash -= amt; s.deposit += amt; return amt; }
  function fromDeposit(s, amt) { amt = Math.min(Math.max(0, Math.floor(amt)), s.deposit); s.deposit -= amt; s.cash += amt; return amt; }
  function payoff(s, i) {
    var l = s.loans[i];
    if (!l || s.cash < l.balance) return false;
    s.cash -= l.balance; s.loans.splice(i, 1);
    scoreAdd(s, 15);
    log(s, 'достроково погасили «' + l.name + '»');
    checkBadges(s);
    checkEnd(s);
    return true;
  }
  // Часткове погашення: борг меншає, платіж зменшується пропорційно (строк той самий).
  function prepay(s, i, amt) {
    var l = s.loans[i];
    amt = Math.min(Math.floor(amt / 1000) * 1000, s.cash);
    if (!l || amt < 1000) return false;
    if (amt >= l.balance) return payoff(s, i);
    var k = (l.balance - amt) / l.balance;
    s.cash -= amt; l.balance -= amt; l.payment = Math.max(50, Math.ceil(l.payment * k / 50) * 50);
    scoreAdd(s, 3);
    log(s, 'внесли ' + fmt(amt) + ' у «' + l.name + '», платіж тепер ' + fmt(l.payment));
    checkEnd(s);
    return true;
  }
  function sellFund(s) {
    if (!s.fundUnits) return 0;
    var v = fundValue(s); s.cash += v; log(s, 'продали ' + s.fundUnits + ' част. фонду за ' + fmt(v)); s.fundUnits = 0; return v;
  }

  // ---------- Формат ----------
  function fmt(x) { return (x < 0 ? '−' : '') + Math.abs(Math.round(x)).toLocaleString('uk-UA').replace(/,/g, ' ') + ' ₴'; }
  function plural(n, a, b, c) {
    var m10 = n % 10, m100 = n % 100;
    if (m10 === 1 && m100 !== 11) return a;
    if (m10 >= 2 && m10 <= 4 && (m100 < 10 || m100 >= 20)) return b;
    return c;
  }
  function years(m) {
    var y = Math.floor(m / 12), r = m % 12, out = [];
    if (y) out.push(y + ' ' + plural(y, 'рік', 'роки', 'років'));
    if (r || !y) out.push(r + ' ' + plural(r, 'місяць', 'місяці', 'місяців'));
    return out.join(' ');
  }

  var API = {canPick: canPick, PROFS: PROFS, DEALS: DEALS, newGame: newGame, nextMonth: nextMonth, act: act,
    toDeposit: toDeposit, fromDeposit: fromDeposit, payoff: payoff, prepay: prepay, sellFund: sellFund,
    takeLoan: takeLoan, maxCashLoan: maxCashLoan, cashRate: cashRate, bizRate: bizRate, BADGES: BADGES,
    passive: passive, expenses: expenses, flow: flow, netWorth: netWorth, fundValue: fundValue,
    fmt: fmt, years: years, DEP_RATE: DEP_RATE};
  if (typeof module !== 'undefined' && module.exports) { module.exports = API; return; }

  // ---------- Інтерфейс ----------
  var box = root.document && root.document.getElementById('hra');
  if (!box) return;
  var S = null, best = {};
  var got = {};
  try { best = JSON.parse(root.localStorage.getItem('tradfi8_hra_best') || '{}'); } catch (e) { best = {}; }
  try { got = JSON.parse(root.localStorage.getItem('tradfi8_hra_badges') || '{}'); } catch (e) { got = {}; }
  function saveBadges() {
    var ch = false;
    for (var k in S.badges) if (!got[k]) { got[k] = 1; ch = true; }
    if (ch) { try { root.localStorage.setItem('tradfi8_hra_badges', JSON.stringify(got)); } catch (e) { /* приватний режим */ } }
  }
  function badgeRow(have) {
    return h('div', {class: 'hbadges'}, BADGES.map(function (b) {
      var on = !!have[b[0]];
      return h('span', {class: 'hbadge' + (on ? ' on' : ''), title: b[2] + ' — ' + b[3], 'aria-label': b[2] + (on ? ' (отримано)' : ' (ще ні)') + ': ' + b[3]},
        [h('span', {'aria-hidden': 'true', text: on ? b[1] : '🔒'}), b[2]]);
    }));
  }
  // Графік чистого капіталу (SVG, без бібліотек).
  function chart(hist) {
    var NS = 'http://www.w3.org/2000/svg', W = 600, H = 120, n = hist.length;
    var mn = Math.min.apply(null, hist.concat([0])), mx = Math.max.apply(null, hist.concat([1])), sp = mx - mn || 1;
    var pts = hist.map(function (v, i) { return (n > 1 ? i / (n - 1) * W : 0).toFixed(1) + ',' + (H - 6 - (v - mn) / sp * (H - 12)).toFixed(1); }).join(' ');
    var svg = root.document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.setAttribute('class', 'hchart'); svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Графік чистого капіталу: від ' + fmt(hist[0]) + ' до ' + fmt(hist[n - 1]));
    var zero = root.document.createElementNS(NS, 'line'), y0 = (H - 6 - (0 - mn) / sp * (H - 12)).toFixed(1);
    zero.setAttribute('x1', '0'); zero.setAttribute('x2', String(W)); zero.setAttribute('y1', y0); zero.setAttribute('y2', y0); zero.setAttribute('class', 'hzero');
    var pl = root.document.createElementNS(NS, 'polyline');
    pl.setAttribute('points', pts); pl.setAttribute('fill', 'none'); pl.setAttribute('class', 'hline');
    svg.appendChild(zero); svg.appendChild(pl);
    return svg;
  }

  function h(tag, attrs, kids) {
    var el = root.document.createElement(tag);
    for (var k in attrs || {}) {
      if (k === 'text') el.textContent = attrs[k];
      else if (k === 'on') el.addEventListener('click', attrs[k]);
      else if (attrs[k] !== false && attrs[k] !== undefined) el.setAttribute(k, attrs[k] === true ? '' : attrs[k]);
    }
    (kids || []).forEach(function (c) { if (c) el.appendChild(typeof c === 'string' ? root.document.createTextNode(c) : c); });
    return el;
  }
  function clear() { while (box.firstChild) box.removeChild(box.firstChild); }

  function startScreen() {
    clear();
    box.appendChild(h('h2', {text: 'Оберіть професію'}));
    box.appendChild(h('p', {class: 'hnote', text: 'Мета — щоб пасивний дохід покрив усі щомісячні витрати. Тоді працювати заради грошей уже не обов’язково.'}));
    var grid = h('div', {class: 'hprofs'});
    PROFS.forEach(function (p) {
      var tmp = newGame(p.id, 1), e = expenses(tmp), b = best[p.id];
      grid.appendChild(h('button', {type: 'button', class: 'hprof', on: function () { S = newGame(p.id); render(); scrollTop(); }}, [
        h('span', {class: 'hic', 'aria-hidden': 'true', text: p.icon}),
        h('b', {text: p.name}),
        h('span', {text: 'Зарплата ' + fmt(p.salary)}),
        h('span', {text: 'Витрати ' + fmt(e)}),
        b ? h('span', {class: 'hbest', text: 'Ваш рекорд: ' + years(b)}) : null
      ]));
    });
    box.appendChild(grid);
    var n = Object.keys(got).length;
    box.appendChild(h('h3', {class: 'hbh', text: 'Досягнення: ' + n + ' з ' + BADGES.length}));
    box.appendChild(badgeRow(got));
  }

  function stat(label, val, cls) { return h('div', {class: 'hstat' + (cls ? ' ' + cls : '')}, [h('b', {text: val}), label]); }

  function render() {
    if (!S) return startScreen();
    if (S.over) return endScreen();
    clear();
    var p = passive(S), e = expenses(S), f = flow(S), pct = Math.min(100, Math.round(p / e * 100));
    box.appendChild(h('div', {class: 'htop'}, [
      h('span', {text: S.profName + ' · місяць ' + S.month + (S.jobless ? ' · без роботи' : '')}),
      h('button', {type: 'button', class: 'hlink', on: function () { if (root.confirm('Почати нову гру?')) { S = null; render(); } }, text: 'Нова гра'})
    ]));
    box.appendChild(h('div', {class: 'hstats'}, [
      stat('готівка', fmt(S.cash)),
      stat('зарплата', fmt(salaryNow(S))),
      stat('витрати на місяць', fmt(e)),
      stat('грошовий потік', (f >= 0 ? '+' : '') + fmt(f), f >= 0 ? 'pos' : 'neg')
    ]));
    box.appendChild(h('div', {class: 'hgoal'}, [
      h('div', {class: 'hgoal-t'}, [h('span', {text: 'Пасивний дохід ' + fmt(p) + ' з ' + fmt(e)}), h('b', {text: pct + '%'})]),
      h('div', {class: 'hbar', role: 'progressbar', 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(pct), 'aria-label': 'Шлях до фінансової свободи'},
        [h('i', {style: 'width:' + pct + '%'})])
    ]));
    if (S.hist.length > 2) box.appendChild(h('div', {class: 'hpanel hcap'}, [
      h('div', {class: 'hgoal-t'}, [h('span', {text: 'Чистий капітал'}), h('b', {text: fmt(netWorth(S))})]), chart(S.hist)]));

    var cardBox = h('div', {class: 'hcard-wrap', 'aria-live': 'polite'});
    if (S.card) {
      var c = S.card;
      cardBox.appendChild(h('div', {class: 'hcard k-' + c.kind}, [
        h('span', {class: 'hcat', text: c.cat}),
        h('h3', {text: c.title}),
        h('p', {text: c.text}),
        h('p', {class: 'hlesson'}, [h('b', {text: 'Урок: '}), c.lesson]),
        h('div', {class: 'hopts'}, c.opts.map(function (o, i) {
          var ok = canPick(S, o);
          return h('button', {type: 'button', class: 'btn' + (i ? ' light' : ''), disabled: !ok, on: function () { act(S, i); render(); },
            text: ok ? o.label : o.label + ' — бракує ' + fmt(o.cost - S.cash)});
        })),
        c.opts.some(function (o) { return !canPick(S, o); }) && S.deposit > 0 ? h('p', {class: 'hnote', text: 'Гроші на депозиті можна зняти нижче й повернутися до картки.'}) : null
      ]));
    } else {
      cardBox.appendChild(h('button', {type: 'button', class: 'btn hnext', on: function () { nextMonth(S); render(); },
        text: 'Наступний місяць → (' + (f >= 0 ? '+' : '') + fmt(f) + ')'}));
    }
    box.appendChild(cardBox);

    // депозит
    var inp = h('input', {type: 'number', inputmode: 'numeric', min: '0', step: '1000', value: String(Math.max(0, Math.floor(S.cash / 1000) * 1000)), 'aria-label': 'Сума, ₴'});
    box.appendChild(h('div', {class: 'hpanel'}, [
      h('h3', {text: 'Депозит: ' + fmt(S.deposit) + ' (+' + fmt(S.deposit * DEP_RATE) + '/міс)'}),
      h('p', {class: 'hnote', text: 'Гроші на депозиті приносять 0,8% на місяць після податків (умовно) і їх можна зняти будь-коли. Тримайте тут подушку.'}),
      h('div', {class: 'hrow'}, [inp,
        h('button', {type: 'button', class: 'btn light', on: function () { toDeposit(S, +inp.value); render(); }, text: 'Покласти'}),
        h('button', {type: 'button', class: 'btn light', on: function () { fromDeposit(S, +inp.value); render(); }, text: 'Зняти'})])
    ]));

    // банк
    var mx = maxCashLoan(S), cr = cashRate(S);
    var linp = h('input', {type: 'number', inputmode: 'numeric', min: '0', step: '1000', max: String(mx), value: String(Math.min(mx, 20000)), 'aria-label': 'Сума кредиту, ₴'});
    var prev = h('p', {class: 'hnote'});
    function preview() {
      var a = Math.floor(+linp.value / 1000) * 1000;
      prev.textContent = a >= 1000 && a <= mx ? 'Платіж: ' + fmt(payment(a, cr, 24)) + '/міс 24 місяці, переплата ≈ ' + fmt(payment(a, cr, 24) * 24 - a) + '.'
        : 'Можна від 1 000 до ' + fmt(mx) + '.';
    }
    linp.addEventListener('input', preview);
    box.appendChild(h('div', {class: 'hpanel'}, [
      h('h3', {text: 'Банк: кредитний рейтинг ' + S.score + ' (' + scoreLabel(S.score) + ')'}),
      h('p', {class: 'hnote', text: mx ? 'Кредит готівкою під ' + Math.round(cr * 100) + '% річних на 2 роки, до ' + fmt(mx) + '. Банк дивиться, щоб усі платежі не перевищували половину доходу. Рейтинг росте, коли ви платите вчасно й гасите кредити, і падає після швидких кредитів.'
        : S.jobless ? 'Без роботи банк кредиту не дає.' : cr ? 'Платежі за кредитами вже забирають половину доходу — новий кредит банк не дасть.' : 'Рейтинг нижчий за 600 — банк відмовляє. Платіть вчасно й не допускайте швидких кредитів.'}),
      mx ? h('div', {class: 'hrow'}, [linp, h('button', {type: 'button', class: 'btn light', on: function () { if (takeLoan(S, +linp.value)) render(); else preview(); }, text: 'Взяти кредит'})]) : null,
      mx ? prev : null
    ]));
    if (mx) preview();

    // активи
    var al = S.assets.map(function (a) {
      return h('li', {}, [h('span', {text: a.name + (a.qty ? ' × ' + a.qty : '') + (a.vacant ? ' (простій)' : '')}), h('b', {text: '+' + fmt(a.income * (a.qty || 1)) + '/міс'})]);
    });
    if (S.fundUnits) al.push(h('li', {}, [h('span', {text: 'Індексний фонд: ' + S.fundUnits + ' част. × ' + fmt(S.fundPrice) + ' = ' + fmt(fundValue(S))}),
      h('button', {type: 'button', class: 'hlink', on: function () { sellFund(S); render(); }, text: 'Продати'})]));
    if (!al.length) al.push(h('li', {class: 'hempty', text: 'Поки що немає. Активи з’являться з угод.'}));
    box.appendChild(h('div', {class: 'hpanel'}, [h('h3', {text: 'Активи — кладуть гроші в кишеню'}), h('ul', {class: 'hlist'}, al)]));

    // пасиви
    var ll = S.loans.map(function (l, i) {
      var full = S.cash >= l.balance, part = Math.floor(S.cash / 1000) * 1000;
      return h('li', {}, [h('span', {text: l.name + ': борг ' + fmt(l.balance) + ', ' + Math.round(l.rate * 100) + '%, ' + fmt(l.payment) + '/міс'}),
        h('button', {type: 'button', class: 'hlink', disabled: !full && part < 1000,
          on: function () { if (full) payoff(S, i); else prepay(S, i, part); render(); },
          text: full ? 'Погасити' : part >= 1000 ? 'Внести ' + fmt(part) : 'Погасити'})]);
    });
    var ex = Object.keys(S.exp).map(function (k) { return h('li', {}, [h('span', {text: k}), h('b', {text: fmt(S.exp[k])})]); });
    if (S.kids) ex.push(h('li', {}, [h('span', {text: 'Діти (' + S.kids + ')'}), h('b', {text: fmt(S.kids * CHILD_COST)})]));
    box.appendChild(h('div', {class: 'hpanel'}, [h('h3', {text: 'Витрати й кредити — забирають гроші'}), h('ul', {class: 'hlist'}, ex.concat(ll))]));

    box.appendChild(h('details', {class: 'hpanel hlog'}, [h('summary', {text: 'Досягнення в цій грі: ' + Object.keys(S.badges).length + ' з ' + BADGES.length}), badgeRow(S.badges)]));
    if (S.log.length) box.appendChild(h('details', {class: 'hpanel hlog'}, [h('summary', {text: 'Журнал гри'}),
      h('ul', {}, S.log.slice(0, 12).map(function (t) { return h('li', {text: t}); }))]));
  }

  function endScreen() {
    clear();
    var win = S.over === 'win';
    if (win && (!best[S.prof] || S.month < best[S.prof])) {
      best[S.prof] = S.month;
      try { root.localStorage.setItem('tradfi8_hra_best', JSON.stringify(best)); } catch (e) { /* приватний режим */ }
    }
    var title = win ? '🎉 Фінансова свобода!' : S.over === 'lose' ? 'Боргова яма' : 'Минуло 20 років';
    var text = win ? 'Професія «' + S.profName + '»: пасивний дохід ' + fmt(passive(S)) + ' покрив витрати ' + fmt(expenses(S)) + ' за ' + years(S.month) + '.'
      : S.over === 'lose' ? 'Борги за швидкими кредитами стали більшими, ніж ви можете обслуговувати. Так буває, коли немає подушки, а витрати ростуть.'
      : 'Пасивний дохід ' + fmt(passive(S)) + ' з потрібних ' + fmt(expenses(S)) + '. Спробуйте купувати активи раніше й менше витрачати на спокуси.';
    saveBadges();
    box.appendChild(h('div', {class: 'hend'}, [
      h('h2', {text: title}), h('p', {text: text}),
      h('div', {class: 'hstats'}, [stat('чистий капітал', fmt(netWorth(S))), stat('активів', String(S.assets.length + (S.fundUnits ? 1 : 0))),
        stat('швидких кредитів', String(S.crisisLoans)), stat('кредитний рейтинг', String(S.score))]),
      S.hist.length > 2 ? h('div', {class: 'hpanel hcap'}, [h('div', {class: 'hgoal-t'}, [h('span', {text: 'Чистий капітал за гру'}), h('b', {text: fmt(netWorth(S))})]), chart(S.hist)]) : null,
      h('h3', {class: 'hbh', text: 'Досягнення в цій грі: ' + Object.keys(S.badges).length + ' з ' + BADGES.length}),
      badgeRow(S.badges),
      S.frauds ? h('p', {class: 'hlesson'}, ['Шахраї забрали у вас гроші ' + S.frauds + ' ' + plural(S.frauds, 'раз', 'рази', 'разів') + '. Як розпізнати їх у житті — ', h('a', {href: '/statti/yak-ne-potrapyty-na-shakhraiv/', text: 'читайте тут'}), '.']) : null,
      h('p', {}, ['Щодня розбираємо такі рішення на реальних прикладах — у ', h('a', {href: 'https://t.me/tradfi8', rel: 'noopener', text: 'Telegram-каналі TradFi8'}), '.']),
      h('div', {class: 'hopts'}, [
        h('button', {type: 'button', class: 'btn', on: function () { var id = S.prof; S = newGame(id); render(); scrollTop(); }, text: 'Зіграти ще раз'}),
        h('button', {type: 'button', class: 'btn light', on: function () { S = null; render(); scrollTop(); }, text: 'Інша професія'}),
        h('a', {class: 'btn light', href: 'https://t.me/tradfi8', rel: 'noopener', text: 'Підписатися в Telegram'}),
        h('button', {type: 'button', class: 'btn light', on: share, text: 'Поділитися'})
      ])
    ]));
  }

  function share() {
    var msg = S && S.over === 'win' ? 'Я вийшов(-ла) на фінансову свободу в грі TradFi8 за ' + years(S.month) + '. Спробуй і ти:' : 'Гра TradFi8 «Фінансова свобода»:';
    var url = 'https://tradfi8.com.ua/hra/';
    if (root.navigator.share) { root.navigator.share({title: 'Гра «Фінансова свобода»', text: msg, url: url}).catch(function () {}); return; }
    if (root.navigator.clipboard) root.navigator.clipboard.writeText(msg + ' ' + url).then(function () { root.alert('Посилання скопійовано'); });
  }
  function scrollTop() { var r = box.getBoundingClientRect(); if (r.top < 0) root.scrollTo(0, root.pageYOffset + r.top - 64); }

  startScreen();
})(typeof window !== 'undefined' ? window : this);
