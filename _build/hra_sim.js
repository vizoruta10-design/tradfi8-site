// Перевірка балансу гри /hra/: бот грає за кожну професію N разів. Запуск: node _build/hra_sim.js [N] [credit]
// Бот: тримає подушку на депозиті, купує угоди з найкращою віддачею, відмовляється від спокус і шахраїв,
// продає нерухомість, коли пропонують, гасить дорогі кредити, погоджується на рефінансування.
// З аргументом «credit» бот ще й купує угоди в кредит, коли дохід активу покриває платіж.
var G = require('../assets/hra.js');
var N = +process.argv[2] || 300, CREDIT = process.argv[3] === 'credit', fails = 0;
function play(prof, seed) {
  var s = G.newGame(prof, seed);
  while (!s.over) {
    var c = G.nextMonth(s);
    if (!c) break;
    var cushion = G.expenses(s) * 3;
    G.fromDeposit(s, s.deposit);                       // для рішення рахуємо всі гроші
    var choice = c.opts.length - 1;                    // за замовчуванням — останній варіант («ні», «пропустити»)
    if (c.opts.length === 1) choice = 0;
    else if (/Рефінансування/.test(c.title)) choice = 0;
    else if (c.kind === 'deal') {
      var o = c.opts[0];
      if (/Покупець/.test(c.title)) choice = 0;
      else if (CREDIT && c.opts.length === 3 && /окупає платіж/.test(c.text) && G.canPick(s, c.opts[1]) && s.cash - c.opts[1].cost >= G.expenses(s)) choice = 1;
      else if (!/фонд|ОВДП/.test(c.title) && G.canPick(s, o) && s.cash - o.cost >= G.expenses(s)) choice = 0;
    }
    if (!G.act(s, choice)) G.act(s, c.opts.length - 1);
    s.loans.slice().forEach(function (l) { if (l.rate >= 0.25) { var i = s.loans.indexOf(l); if (s.cash - l.balance > cushion) G.payoff(s, i); } });
    G.toDeposit(s, s.cash);
  }
  return s;
}
G.PROFS.forEach(function (p) {
  var wins = [], lose = 0, time = 0;
  for (var i = 0; i < N; i++) {
    var s = play(p.id, i * 7919 + 13);
    if (s.over === 'win') wins.push(s.month); else if (s.over === 'lose') lose++; else time++;
    if (!isFinite(s.cash) || isNaN(G.netWorth(s))) { fails++; console.log('NaN', p.id, i); }
  }
  wins.sort(function (a, b) { return a - b; });
  var q = function (x) { return wins.length ? wins[Math.floor(wins.length * x)] : '-'; };
  console.log(p.id.padEnd(11), 'перемог', wins.length + '/' + N, 'міс.: p25', q(.25), 'медіана', q(.5), 'p75', q(.75), '| яма', lose, '| 20 р.', time);
});
process.exit(fails ? 1 : 0);
