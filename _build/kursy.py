"""Курси валют (TRADFI8-312, розширено за зразком minfin.com.ua в TRADFI8-332).

Сторінки: /kursy-valyut/ (огляд), /nbu/ (усі валюти НБУ, метали, архів за датою), /usd/, /eur/, /pln/, /gbp/, /chf/,
/konverter/ (конвертер і крос-курси), /kryptovaliuty/ — і віджет «Курс сьогодні».
Дані — data/rates.json, data/nbu_history.json (рік) і data/nbu_history_long.json (5 років). Їх збирає
_build/kursy_fetch.py з офіційних відкритих API (НБУ, ПриватБанк, monobank, CoinGecko) у GitHub Action «Курси валют»
і кладе в гілку kursy-data; знімок у main — для першого показу без JavaScript. assets/kursy.js бере новіший і
доповнює «живими» даними НБУ, monobank і CoinGecko просто в браузері.
Викликається з build_articles.py:  kursy.build_all(B), kursy.sitemap_urls(B), kursy.WIDGET.
"""
import json
import os

import kursy_parts as P
import pages_q1

UPDATED = "2026-12-05"  # дата зміни сторінок (дані оновлюються окремо)
PATH = "kursy-valyut"
NAME = "Курси валют"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Віджет для статей і головної: цифри підставляє assets/kursy.js, без JS лишається посилання.
WIDGET = ('<link rel="stylesheet" href="/assets/kursy.css">'
          '<aside class="fxw" data-fxw aria-label="Курс валют сьогодні"><div class="fxw-h"><b>Курс сьогодні</b>'
          '<span>НБУ і банки</span></div><p>Долар і євро за офіційним курсом НБУ та в банках.</p>'
          '<a class="fxw-a" href="/kursy-valyut/">Усі курси, конвертер і графік →</a></aside>'
          '<script src="/assets/kursy.js" defer></script>')


def _load(name):
    try:
        with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _n(x, d=4):
    if x is None:
        return "—"
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    if d > 2:  # як toLocaleString: 2–4 знаки після коми
        head, tail = s.split(",")
        tail = tail.rstrip("0").ljust(2, "0")
        s = head + "," + tail
    return s


def _dmy(iso):
    return f"{iso[8:10]}.{iso[5:7]}.{iso[0:4]}" if iso else ""


def _delta(rate, prev):
    if rate is None or prev is None:
        return ""
    d = rate - prev
    if abs(d) < 1e-9:
        return '<span class="fx0">0,00</span>'
    return f'<span class="{"fxup" if d > 0 else "fxdn"}">{"▲ +" if d > 0 else "▼ −"}{_n(abs(d), 4 if abs(d) < 0.01 else 2)}</span>'


PROBLEM = """
<section class="calcbox" id="shcho-robyty" aria-labelledby="h-prob">
  <h2 id="h-prob">Долар росте — що робити із заощадженнями?</h2>
  <p>Коли курс швидко змінюється, найдорожче коштують рішення, ухвалені в паніці. Кілька простих правил:</p>
  <ol>
    <li><strong>Не поспішайте міняти все й одразу.</strong> Купівля валюти на піку й продаж на падінні — найчастіша помилка. Різниця між курсом купівлі й продажу (спред) у неспокійні дні зростає, і ви втрачаєте вже на самому обміні.</li>
    <li><strong>Тримайте подушку в тій валюті, у якій витрачаєте.</strong> Якщо витрати в гривнях, запас на 3–6 місяців розумно мати в гривні, а валюту — як частину довгих заощаджень. Порахуйте розмір у <a href="/kalkulyatory/podushka/">калькуляторі подушки</a>.</li>
    <li><strong>Розподіляйте, а не вгадуйте.</strong> Частина в гривні, частина у валюті, частина в інструментах із доходом — так один курс не вирішує все. Як це влаштувати, пояснює урок <a href="/akademiia/depozyt-ovdp-aktsii/valiuta-i-zoloto/">«Валюта і золото»</a>.</li>
    <li><strong>Рахуйте реальну дохідність.</strong> Гривневий депозит чи ОВДП можуть обігнати і інфляцію, і зміну курсу, а можуть і ні. Порівняйте в статті <a href="/statti/depozyt-chy-ovdp/">«Депозит чи ОВДП»</a> і в <a href="/kalkulyatory/infliatsiia/">калькуляторі інфляції</a>.</li>
    <li><strong>Міняйте лише в банку чи ліцензованому пункті.</strong> «Вигідний курс з рук» і «обмін через перекази» — улюблена схема шахраїв. Див. <a href="/statti/yak-ne-potrapyty-na-shakhraiv/">як не потрапити на гачок шахраїв</a>.</li>
  </ol>
  <div class="fxlinks">
    <a href="/statti/infliatsiia/"><b>Інфляція простими словами</b>чому гроші дешевшають і як це рахувати</a>
    <a href="/statti/finansova-podushka/"><b>Фінансова подушка</b>скільки відкладати й де тримати</a>
    <a href="/statti/oblikova-stavka/"><b>Облікова ставка НБУ</b>як вона впливає на гривню, депозити й кредити</a>
    <a href="/akademiia/depozyt-ovdp-aktsii/valiuta-i-zoloto/"><b>Урок Академії «Валюта і золото»</b>безкоштовно, з тестом</a>
  </div>
</section>
"""

FAQ_MAIN = [
    ("Що таке офіційний курс НБУ?",
     "Це курс гривні, який Національний банк встановлює щодня для бухгалтерського обліку, митних і податкових розрахунків. "
     "Купити валюту за цим курсом не можна: банки й обмінники встановлюють власні курси купівлі й продажу."),
    ("Чому курс у банку відрізняється від курсу НБУ?",
     "Банк купує валюту дешевше, а продає дорожче — різниця покриває його витрати й ризики. "
     "Курс у застосунку для картки й готівковий курс у відділенні теж можуть відрізнятися."),
    ("Що означає «купівля» і «продаж»?",
     "Це погляд банку. «Купівля» — ціна, за якою банк купує валюту у вас (ви продаєте долари). "
     "«Продаж» — ціна, за якою банк продає валюту вам (ви купуєте долари)."),
    ("Як часто оновлюються курси на цій сторінці?",
     "Курс НБУ й monobank сторінка підтягує просто з їхніх відкритих API щоразу, коли ви її відкриваєте; решта даних оновлюється автоматично кілька разів на день. Час оновлення вказано над таблицями. "
     "Перед обміном звірте курс у своєму банку: він може змінитися будь-якої миті."),
    ("Звідки дані?",
     "Лише з офіційних відкритих джерел: API Національного банку України та публічних API банків, які самі публікують свої курси; ціни криптовалют — з відкритого API CoinGecko. "
     "Ми не копіюємо дані з інших сайтів-агрегаторів."),
]



FAQ_MAIN += [
    ("Що таке крос-курс?",
     "Це курс однієї іноземної валюти до іншої, розрахований через гривню. Наприклад, скільки злотих коштує 1 євро: "
     "курс EUR за НБУ ділимо на курс PLN за НБУ. Крос-курси для популярних валют — у таблиці на сторінці конвертера."),
    ("Що таке середній готівковий курс банків за даними НБУ?",
     "Це середньозважений курс, за яким усі банки України купували й продавали готівкову валюту за попередній робочий день. "
     "Національний банк публікує його у відкритих даних. Він показує реальну середню ціну обміну по країні, а не курс окремого банку."),
    ("Чи можна подивитися курс НБУ на минулу дату?",
     "Так. На сторінці «НБУ і архів» оберіть дату — таблиця покаже офіційний курс того дня просто з API Національного банку "
     "і порівняє його з сьогоднішнім."),
]

TODAY_NOTE = "Курси наведено довідково з офіційних джерел і можуть змінитися будь-якої миті. Інформація має освітній характер і не є фінансовою порадою."


# ---------- Таблиці (HTML зі знімка; assets/kursy.js перемальовує їх тими самими гачками data-fx-*) ----------

def _nbu_rows(B, D, ccs=None):
    nx = bool(D["nbu"].get("next_date"))
    out = []
    for r in D["nbu"]["rates"]:
        if ccs and r["cc"] not in ccs:
            continue
        nxt = f'<td>{_n(r.get("next"))}</td>' if nx and r.get("next") is not None else ""
        out.append(f'<tr><th scope="row">{B.esc(r["cc"])} <small>{B.esc(r["name"])}</small></th>'
                   f'<td><b>{_n(r["rate"])}</b></td><td>{_delta(r["rate"], r.get("prev"))}</td>{nxt}</tr>')
    return "".join(out)


def _nbu_table(B, D, ccs, set_attr):
    nx = D["nbu"].get("next_date") if D else None
    head = (f'<tr><th scope="col">Валюта</th><th scope="col">Курс, ₴</th><th scope="col">Зміна</th>'
            f'<th scope="col" data-fx-next-h{"" if nx else " hidden"}>На {_dmy(nx) if nx else ""}</th></tr>')
    rows = _nbu_rows(B, D, ccs) if D else ""
    return (f'<div class="fxscroll"><table class="fxt"><thead>{head}</thead>'
            f'<tbody data-fx-nbu="{set_attr}">{rows}</tbody></table></div>')


def _bank_rows(B, D, ccs):
    best = {c: P.best(D, c) for c in ccs}
    out = []
    for b in D["banks"]:
        cells = ""
        for c in ccs:
            q = b["rates"].get(c, {})
            hb, ls = best[c]
            cb = ' class="fxbest"' if hb and hb[0] is b else ""
            cs = ' class="fxbest"' if ls and ls[0] is b else ""
            cells += f'<td{cb}>{_n(q.get("buy"), 2)}</td><td{cs}>{_n(q.get("sell"), 2)}</td>'
        stale = ", дані застарілі" if b.get("stale") else ""
        out.append(f'<tr><th scope="row">{B.esc(b["name"])} <small>{B.esc(b["kind"])}{stale}</small></th>{cells}</tr>')
    avg = "".join(f'<td><b>{_n(D["avg"].get(c, {}).get("buy"), 2)}</b></td><td><b>{_n(D["avg"].get(c, {}).get("sell"), 2)}</b></td>'
                  for c in ccs)
    out.append(f'<tr class="fxavg"><th scope="row">Середній курс <small>за джерелами вище</small></th>{avg}</tr>')
    return "".join(out)


def _best_html(B, D, ccs):
    parts = []
    for c in ccs:
        hb, ls = P.best(D, c)
        if not hb:
            continue
        parts.append(f'<li><b>{c}:</b> продати найвигідніше — {_n(hb[1]["buy"], 2)} ₴ ({B.esc(hb[0]["name"])}, {B.esc(hb[0]["kind"])}); '
                     f'купити — {_n(ls[1]["sell"], 2)} ₴ ({B.esc(ls[0]["name"])}, {B.esc(ls[0]["kind"])}); '
                     f'спред середнього курсу — {_n(D["avg"][c]["sell"] - D["avg"][c]["buy"], 2)} ₴</li>')
    return "".join(parts)


def _bank_section(B, D, ccs):
    head = ('<tr><th scope="col" rowspan="2">Банк</th>' + "".join(f'<th scope="col" colspan="2">{c}</th>' for c in ccs) + "</tr>"
            + "<tr>" + '<th scope="col">купівля</th><th scope="col">продаж</th>' * len(ccs) + "</tr>")
    rows = _bank_rows(B, D, ccs) if D else ""
    best = _best_html(B, D, ccs) if D else ""
    return f"""<section class="calcbox" id="banky" aria-labelledby="h-bank">
    <h2 id="h-bank">Курси в банках і найвигідніший курс</h2>
    <div class="fxscroll"><table class="fxt"><thead>{head}</thead><tbody data-fx-banks data-cc="{",".join(ccs)}">{rows}</tbody></table></div>
    <ul class="fxbestl" data-fx-best data-cc="{",".join(ccs)}">{best}</ul>
    <p class="note">Купівля — банк купує валюту у вас, продаж — банк продає вам. <span class="fxbest">Виділено</span> найвигідніший курс: найвищу купівлю (продати валюту) і найнижчий продаж (купити). Спред — різниця між продажем і купівлею: що менший, то дешевший обмін. Показуємо банки, що публікують курси у відкритому API; перед обміном звірте курс у своєму банку.</p>
  </section>"""


def _cross_section(B, D, cc):
    mono = next((b for b in (D or {}).get("banks", []) if b["id"] == "mono"), None)
    val = (mono or {}).get("cross", {}).get(cc)
    nbu = next((r["rate"] for r in D["nbu"]["rates"] if r["cc"] == cc), None) if D else None
    diff = f' ({P.pct((val - nbu) / nbu * 100)} до НБУ)' if val and nbu else ""
    return f"""<section class="calcbox" id="banky" aria-labelledby="h-bank">
    <h2 id="h-bank">Курс {P.CCY[cc][4]} в банку</h2>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Банк</th><th scope="col">Курс, ₴</th></tr></thead>
    <tbody data-fx-cross data-cc="{cc}"><tr><th scope="row">monobank <small>крос-курс для операцій карткою</small></th><td><b>{_n(val, 4) if val else "—"}</b>{diff}</td></tr></tbody></table></div>
    <p class="note">Для {cc} банки з відкритим API публікують лише крос-курс для оплат карткою за кордоном (одна ціна, без купівлі й продажу). Готівковий курс у відділенні й обміннику зазвичай гірший — уточнюйте у своєму банку.</p>
  </section>"""


def _mln(x):
    return "—" if x is None else _n(x / 1e6, 1) + " млн $"


def _cash_rows(B, D, ccs):
    c = (D or {}).get("nbu_cash") or {}
    nbu = {r["cc"]: r["rate"] for r in (D or {}).get("nbu", {}).get("rates", [])}
    rows = ""
    for cc in ccs:
        q = c.get("rates", {}).get(cc)
        if not q:
            continue
        rows += (f'<tr><th scope="row">{cc} <small>{P.CCY[cc][1]}</small></th><td><b>{_n(q["buy"], 2)}</b></td><td><b>{_n(q["sell"], 2)}</b></td>'
                 f'<td>{_n(q["sell"] - q["buy"], 2)}</td><td>{_n(nbu.get(cc), 2)}</td></tr>')
    return rows


def _cash_people(D):
    c = (D or {}).get("nbu_cash") or {}
    p = c.get("people") or {}
    if not p.get("cash_bought"):
        return ""
    bal = (p.get("cash_bought") or 0) - (p.get("cash_sold") or 0)
    return (f'За {_dmy(c.get("date"))} населення купило в банках готівкової валюти на <b>{_mln(p.get("cash_bought"))}</b>, '
            f'продало — на <b>{_mln(p.get("cash_sold"))}</b> (у доларовому еквіваленті); '
            f'{"купівля переважала" if bal >= 0 else "продаж переважав"} на {_mln(abs(bal))}. '
            f'Разом із безготівковими операціями: купили на {_mln(p.get("all_bought"))}, продали на {_mln(p.get("all_sold"))}.')


def _cash_section(B, D, ccs):
    c = (D or {}).get("nbu_cash") or {}
    one = len(ccs) == 1
    people = "" if one else f'<p class="fxpeople" data-fx-people>{_cash_people(D)}</p>'
    return f"""<section class="calcbox" id="vsi-banky" aria-labelledby="h-cash">
    <h2 id="h-cash">Середній готівковий курс {"" if one else "у "}банків України за даними НБУ{" — " + P.CCY[ccs[0]][1] if one else ""}</h2>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Валюта</th><th scope="col">Купівля</th><th scope="col">Продаж</th><th scope="col">Спред</th><th scope="col">Офіційний НБУ</th></tr></thead>
    <tbody data-fx-cash data-cc="{",".join(ccs)}">{_cash_rows(B, D, ccs)}</tbody></table></div>
    {people}
    <p class="note">Середньозважений курс, за яким <b>усі банки України</b> купували й продавали готівкову валюту за <span data-fx-cashdate>{_dmy(c.get("date"))}</span> (НБУ публікує дані за попередній робочий день). Це реальна середня ціна обміну по країні, а не курс одного банку. Джерело — <a href="https://bank.gov.ua/ua/open-data/api-dev" rel="noopener">відкриті дані НБУ</a> («Показники валютного ринку»).</p>
  </section>"""


def _chg_section(B, H, ccs, title="Як змінився курс НБУ"):
    rows = ""
    for c in ccs:
        last, ch = P.changes(H, c)
        if last is None:
            continue
        rows += (f'<tr><th scope="row">{c} <small>{P.CCY[c][1]}</small></th><td><b>{_n(last)}</b></td>'
                 f'<td>{P.pct(ch.get(7))}</td><td>{P.pct(ch.get(30))}</td><td>{P.pct(ch.get(365))}</td></tr>')
    return f"""<section class="calcbox" id="zmina" aria-labelledby="h-chg">
    <h2 id="h-chg">{title}</h2>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Валюта</th><th scope="col">Курс, ₴</th><th scope="col">7 днів</th><th scope="col">30 днів</th><th scope="col">Рік</th></tr></thead>
    <tbody data-fx-chg data-cc="{",".join(ccs)}">{rows}</tbody></table></div>
    <p class="note">Зміна офіційного курсу НБУ у відсотках. Червоний — валюта подорожчала (гривня послабилася), зелений — подешевшала.</p>
  </section>"""


def _metals_section(B, D):
    rows = ""
    for r in (D or {}).get("nbu", {}).get("metals", []):
        g = r["rate"] / 31.1034768
        rows += (f'<tr><th scope="row">{B.esc(r["name"])} <small>{r["cc"]}</small></th><td><b>{_n(r["rate"], 2)}</b></td>'
                 f'<td>{_n(g, 2)}</td><td>{_delta(r["rate"], r.get("prev"))}</td></tr>')
    return f"""<section class="calcbox" id="metaly" aria-labelledby="h-met">
    <h2 id="h-met">Банківські метали: облікова ціна НБУ</h2>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Метал</th><th scope="col">₴ за унцію</th><th scope="col">₴ за 1 г</th><th scope="col">Зміна</th></tr></thead>
    <tbody data-fx-metals>{rows}</tbody></table></div>
    <p class="note">Облікова ціна НБУ за 1 тройську унцію (31,1 г). Ціна купівлі злитків у банку вища — на неї впливають спред, вага й проба. Що таке <a href="/slovnyk/bankivski-metaly/">банківські метали</a> і як ними зберігати гроші — в уроці <a href="/akademiia/depozyt-ovdp-aktsii/valiuta-i-zoloto/">«Валюта і золото»</a>.</p>
  </section>"""


def _crypto_rows(B, D, limit=None):
    usd = next((r["rate"] for r in (D or {}).get("nbu", {}).get("rates", []) if r["cc"] == "USD"), None)
    rows = ""
    for c in ((D or {}).get("crypto") or [])[:limit]:
        uah = _n(c["usd"] * usd, 2) if usd else "—"
        cap = f'{c["cap"] / 1e9:,.1f}'.replace(",", " ").replace(".", ",") + " млрд $" if c.get("cap") else "—"
        rows += (f'<tr><th scope="row">{B.esc(c["name"])} <small>{B.esc(c["sym"])}</small></th><td><b>{_n(c["usd"], 2)}</b></td>'
                 f'<td>{uah}</td><td>{P.pct_plain(c.get("ch24"))}</td><td class="hide-s">{P.pct_plain(c.get("ch7"))}</td>'
                 f'<td class="hide-s">{P.pct_plain(c.get("ch30"))}</td><td class="hide-s">{P.pct_plain(c.get("ch365"))}</td><td class="hide-s">{cap}</td></tr>')
    return rows


def _crypto_section(B, D, limit=None, h2="Криптовалюти: довідкові ціни"):
    more = '<p><a href="/kursy-valyut/kryptovaliuty/">Усі криптовалюти: зміна за тиждень, місяць і рік →</a></p>' if limit else ""
    upd = (D or {}).get("crypto_updated")
    return f"""<section class="calcbox" id="krypto" aria-labelledby="h-cr">
    <h2 id="h-cr">{h2}</h2>
    <div class="fxscroll"><table class="fxt fxcr"><thead><tr><th scope="col">Монета</th><th scope="col">Ціна, $</th><th scope="col">Ціна, ₴</th><th scope="col">24 год</th><th scope="col" class="hide-s">7 днів</th><th scope="col" class="hide-s">30 днів</th><th scope="col" class="hide-s">Рік</th><th scope="col" class="hide-s">Капіталізація</th></tr></thead>
    <tbody data-fx-crypto{f' data-limit="{limit}"' if limit else ""}>{_crypto_rows(B, D, limit)}</tbody></table></div>
    <div class="fxmkt" data-fx-market hidden></div>
    <p class="note"><span data-fx-crsrc>Ціни — з відкритого API <a href="https://www.coingecko.com/" rel="noopener">CoinGecko</a></span>{f", оновлено <span data-fx-crupd>{_dmy(upd)} о {upd[11:16]}</span>" if upd else ""}; у гривні — за офіційним курсом долара НБУ. Криптовалюти дуже волатильні: ціна може впасти на десятки відсотків за кілька днів. Це не порада купувати — спершу <a href="/akademiia/kripta-bez-kazyno/shcho-take-kryptovaliuta/">урок «Що таке криптовалюта»</a>.</p>
    {more}
  </section>"""


def _conv_section(B, D, defcc="USD", full=False):
    quick = ""
    if full:
        quick = """
    <h3>Скільки гривень коштує</h3>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Сума</th><th scope="col">USD</th><th scope="col">EUR</th><th scope="col">PLN</th><th scope="col">GBP</th><th scope="col">CHF</th></tr></thead>
    <tbody data-fx-quick></tbody></table></div>"""
    return f"""<section class="calcbox fxconv" id="fx-conv" aria-labelledby="h-conv">
    <h2 id="h-conv">Конвертер валют</h2>
    <div class="fields">
      <label class="fld"><span>Сума</span><input id="fx-amt" type="number" inputmode="decimal" min="0" step="any" value="100"></label>
      <label class="fld"><span>Курс</span><select id="fx-mode"><option value="nbu">Офіційний НБУ</option><option value="bank">Середній у банках</option><option value="best">Найвигідніший у банках</option></select></label>
      <label class="fld"><span>З валюти</span><select id="fx-from" data-def="{defcc}"><option value="{defcc}">{defcc}</option></select></label>
      <label class="fld"><span>У валюту</span><select id="fx-to"><option value="UAH">UAH</option></select></label>
    </div>
    <div class="fxres"><b id="fx-out" aria-live="polite">—</b><button type="button" class="fxbtn" id="fx-swap">⇄ Поміняти місцями</button></div>
    <p class="note" id="fx-cnote">Для конвертера потрібен увімкнений JavaScript.</p>{quick}
  </section>"""


def _matrix_section(B, D):
    ccs = ["UAH"] + HIST
    rate = {r["cc"]: r["rate"] for r in (D or {}).get("nbu", {}).get("rates", [])}
    rate["UAH"] = 1
    head = "".join(f'<th scope="col">{c}</th>' for c in ccs)
    rows = ""
    for a in ccs:
        cells = "".join(f'<td>{"—" if a == b else _n(rate[a] / rate[b], 4)}</td>' if a in rate and b in rate else "<td>—</td>" for b in ccs)
        rows += f'<tr><th scope="row">1 {a}</th>{cells}</tr>'
    return f"""<section class="calcbox" id="kros-kursy" aria-labelledby="h-mx">
    <h2 id="h-mx">Крос-курси за НБУ</h2>
    <div class="fxscroll"><table class="fxt fxmx"><thead><tr><th scope="col">Скільки коштує</th>{head}</tr></thead>
    <tbody data-fx-matrix>{rows}</tbody></table></div>
    <p class="note">Рядок — валюта, яку маєте; стовпчик — валюта, у якій рахуєте. Приклад: рядок «1 EUR», стовпчик PLN — скільки злотих за 1 євро за офіційними курсами НБУ.</p>
  </section>"""


def _chart_section(cc=None):
    btn = lambda c, on: f'<button type="button" class="fxbtn" data-ccy="{c}" aria-pressed="{"true" if on else "false"}">{c}</button>'
    ccy = "" if cc else "".join(btn(c, c == "USD") for c in HIST) + '<span class="sp"></span>'
    per = "".join(f'<button type="button" class="fxbtn" data-days="{d}" aria-pressed="{"true" if d == 30 else "false"}">{n}</button>'
                  for d, n in ((7, "Тиждень"), (30, "Місяць"), (90, "Квартал"), (365, "Рік"), (1095, "3 роки"), (1826, "5 років")))
    return f"""<section class="calcbox fxchart" id="fx-chart" data-cc="{cc or "USD"}" aria-labelledby="h-chart">
    <h2 id="h-chart">Графік курсу {P.CCY[cc][2] if cc else "валют"} за НБУ</h2>
    <div class="fxc-ctl">{ccy}{per}</div>
    <svg viewBox="0 0 640 240" role="img" aria-label="Графік курсу за НБУ"></svg>
    <p class="fxc-info">Для графіка потрібен увімкнений JavaScript.</p>
  </section>"""


def _archive_section():
    return """<section class="calcbox" id="arkhiv" aria-labelledby="h-arch">
    <h2 id="h-arch">Архів: курс НБУ на дату</h2>
    <form class="fxarch" id="fx-archive" action="https://bank.gov.ua/ua/markets/exchangerates" method="get">
      <label class="fld"><span>Дата</span><input type="date" id="fx-adate" name="date" min="1996-09-02" required></label>
      <button type="submit" class="fxbtn">Показати курс</button>
    </form>
    <div class="fxscroll"><table class="fxt" hidden><thead><tr><th scope="col">Валюта</th><th scope="col">Курс на дату, ₴</th><th scope="col">Сьогодні, ₴</th><th scope="col">Зміна відтоді</th></tr></thead>
    <tbody data-fx-archive></tbody></table></div>
    <p class="note" id="fx-anote">Дані беремо просто з відкритого API НБУ. Без JavaScript кнопка відкриє сторінку курсів на сайті НБУ.</p>
  </section>"""


HIST = P.HIST


def _faq_cc(cc):
    _, _, gen, w, wgen, _ = P.CCY[cc]
    faq = [
        (f"Який офіційний курс {wgen} сьогодні?",
         f"Актуальний курс {cc} за НБУ — у таблиці вгорі сторінки. Його встановлює Національний банк щодня; "
         "на вихідні й свята діє курс, установлений в останній робочий день перед ними."),
        (f"Де вигідніше купити {w}?",
         "Порівнюйте курс продажу в кількох банках і зважайте на комісії. Безготівковий курс у застосунку часто ближчий до офіційного, ніж готівковий. "
         "Міняйте лише в банках чи ліцензованих пунктах обміну."),
        (f"Чи варто зараз купувати {w}?",
         "Ніхто не знає курсу наперед. Розумніше не вгадувати момент, а тримати частину довгих заощаджень у валюті й купувати поступово. "
         "Це не фінансова порада: рішення залежить від ваших витрат, цілей і строку."),
        ("Чому курс змінюється?",
         "Курс залежить від попиту й пропозиції валюти, облікової ставки й інтервенцій НБУ, торгового балансу, міжнародної допомоги й очікувань людей та бізнесу."),
    ]
    if cc in ("PLN", "GBP", "CHF"):
        faq.insert(1, (f"Чому для {wgen} немає курсу купівлі й продажу в банках?",
                       f"Банки з відкритим API публікують купівлю й продаж лише долара та євро, а для {cc} — крос-курс для оплат карткою. "
                       "Готівковий курс у відділенні дізнавайтеся у своєму банку: він зазвичай гірший за офіційний."))
    return faq


FAQ_NBU = [
    ("Хто встановлює офіційний курс гривні?",
     "Національний банк України щодня до 15:30 встановлює офіційний курс на наступний робочий день. Для більшості валют курс розраховують "
     "за даними міжбанківського ринку й міжнародних котирувань, для частини рідкісних валют — щомісяця."),
    ("Що таке курс «на завтра»?",
     "НБУ встановлює курс напередодні, тож удень уже відомо, яким він буде наступного робочого дня. Коли він є, у таблиці з'являється колонка «На …»."),
    ("Що таке облікова ціна банківських металів?",
     "Це ціна золота, срібла, платини й паладію за тройську унцію, яку НБУ встановлює для обліку. Злитки в банку купують і продають за власними цінами банку."),
    ("Як дізнатися курс НБУ на минулу дату?",
     "Оберіть дату в розділі «Архів» — таблиця покаже курс того дня з офіційного API НБУ і порівняє його з сьогоднішнім. Архів доступний з вересня 1996 року."),
]

FAQ_CONV = [
    ("За яким курсом рахує конвертер?",
     "На вибір: офіційний курс НБУ, середній курс у банках або найвигідніший курс серед банків, що публікують курси у відкритому API. "
     "Для купівлі валюти береться курс продажу банку, для продажу — курс купівлі."),
    ("Чому в банку я отримаю іншу суму?",
     "Банк міняє за власним курсом, а при оплаті карткою в іншій валюті можуть додаватися комісії банку й платіжної системи. "
     "Конвертер показує орієнтир, а точну суму — ваш банк перед операцією."),
    ("Як порахувати злотий у євро чи фунт у долар?",
     "Оберіть потрібні валюти в полях «З валюти» і «У валюту» — конвертер порахує крос-курс через гривню. Готова таблиця крос-курсів — нижче на сторінці."),
]

FAQ_CR = [
    ("Звідки ціни криптовалют?",
     "З відкритого API CoinGecko — середня ціна на багатьох біржах світу. На конкретній біржі ціна може трохи відрізнятися."),
    ("Чому ціна в гривнях не збігається з біржею?",
     "Ми перераховуємо ціну в доларах за офіційним курсом НБУ. На біржах і в P2P курс долара (USDT) до гривні інший — зазвичай ближчий до банківського."),
    ("Чи варто купувати криптовалюту?",
     "Ми не даємо порад купувати чи продавати. Криптовалюти дуже волатильні й не захищені Фондом гарантування вкладів. "
     "Вкладайте лише ту суму, яку готові втратити, і спершу розберіться з ризиками й безпекою гаманця."),
    ("Що таке стейблкоїн?",
     "Це криптовалюта, прив'язана до долара чи іншого активу, наприклад USDT чи USDC. Ціна стабільніша, але ризики емітента й біржі лишаються."),
]


# ---------- Сторінка ----------

def _page(B, path, h1, title, desc, lead, faq, crumbs, body, data_label=None, extra_ld=None):
    D = _load("rates.json")
    url = f"{B.SITE}/{path}/"
    graph = [
        {"@type": "WebPage", "name": h1, "url": url, "inLanguage": "uk", "dateModified": UPDATED,
         "description": desc, "publisher": {"@id": f"{B.SITE}/#org"}},
        pages_q1.faq_ld(faq),
        pages_q1.crumbs_ld(B, crumbs),
    ]
    if data_label:
        graph.insert(1, {"@type": "Dataset", "name": data_label,
                         "description": "Офіційний курс гривні НБУ, облікові ціни банківських металів, курси купівлі й продажу банків з їхніх відкритих API та історія курсу НБУ за 5 років.",
                         "url": url, "inLanguage": "uk", "isAccessibleForFree": True,
                         "creator": {"@type": "Organization", "name": "TradFi8", "url": B.SITE + "/"},
                         "isBasedOn": ["https://bank.gov.ua/ua/markets/exchangerates"],
                         "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{B.SITE}/data/{f}"}
                                          for f in ("rates.json", "nbu_history.json", "nbu_history_long.json")]})
    if extra_ld:
        graph.append(extra_ld)
    ld = {"@context": "https://schema.org", "@graph": graph}
    crumbs_html = " › ".join(f'<a href="{u.replace(B.SITE, "")}">{B.esc(n)}</a>' for n, u in crumbs[:-1]) + f" › {B.esc(crumbs[-1][0])}"
    updated = f'{_dmy(D["updated"])} о {D["updated"][11:16]} (Київ)' if D else "—"
    out = B.head(title, desc, url, ld, "website")
    out += f"""<main id="fx-page">
<link rel="stylesheet" href="/assets/kursy.css">
<div class="wrap">
  <div class="crumbs">{crumbs_html}</div>
  <header class="art"><h1>{B.esc(h1)}</h1><p class="lead">{lead}</p>
  {P.subnav(path)}</header>
  <p class="fxmeta">Оновлено: <span data-fx-updated>{updated}</span>. Джерела: <a href="https://bank.gov.ua/ua/markets/exchangerates" rel="noopener">НБУ</a>, відкриті API банків. Довідково, не фінансова порада.</p>

  {body(D)}

  {pages_q1.faq_html(B, faq)}
  <p class="relline"><b>Терміни:</b> <a href="/slovnyk/devalvatsiia/">девальвація</a> · <a href="/slovnyk/valiutnyi-ryzyk/">валютний ризик</a> · <a href="/slovnyk/bankivski-metaly/">банківські метали</a> · <a href="/slovnyk/kryptovaliuta/">криптовалюта</a> · <a href="/slovnyk/">усі терміни словника</a></p>
  {B.TG_CTA}
  {B.BYLINE}
  <p class="disc">{TODAY_NOTE}</p>
</div>
</main>
{B.FOOTER}
<script src="/assets/kursy.js" defer></script>
</body>
</html>
"""
    B.write(path, out)


# Ріст підписників Telegram (рішення Руслана «1», TRADFI8-337): курс НБУ щоранку — у Telegram.
# Окремий data-track, щоб рахувати переходи саме з таблиці НБУ (а не з нижнього блоку tgcta).
NBU_TG_CTA = ('<p class="tgcta fxtg">📲 <b>Курс НБУ щоранку о 07:00 — у Telegram TradFi8:</b> долар, євро, крипта '
              'й головна подія дня за хвилину → <a href="https://t.me/tradfi8" rel="noopener" '
              'data-track="tg-kursy" data-goatcounter-click="click-tg-kursy">t.me/tradfi8</a></p>')


def _nbu_section(B, D, ccs, set_attr, title=None, more=True):
    nbu_date = _dmy(D["nbu"]["date"]) if D else ""
    link = '<p><a href="/kursy-valyut/nbu/">Усі валюти НБУ, банківські метали й архів за датою →</a></p>' if more else ""
    return f"""<section class="calcbox" id="nbu" aria-labelledby="h-nbu">
    <h2 id="h-nbu">{title or "Офіційний курс НБУ"} на <span data-fx-nbudate>{nbu_date}</span></h2>
    {_nbu_table(B, D, ccs, set_attr)}
    <p class="note">Гривень за 1 одиницю валюти. Зміна — щодо попереднього встановленого курсу. Колонка «На …» з’являється, коли НБУ вже встановив курс на наступний день.</p>
    {link}
    {NBU_TG_CTA}
  </section>"""


MAIN_SET = ["USD", "EUR", "PLN", "GBP", "CHF", "CZK", "CAD", "JPY", "CNY", "TRY"]


def build_all(B):
    H = _load("nbu_history.json")
    home = ("Головна", B.SITE + "/")
    main = (NAME, f"{B.SITE}/{PATH}/")

    def body_main(D):
        return "\n\n  ".join([
            _nbu_section(B, D, MAIN_SET, "main"),
            _bank_section(B, D, ["USD", "EUR"]),
            _cash_section(B, D, HIST),
            _chg_section(B, H, HIST),
            _conv_section(B, D),
            _chart_section(),
            _metals_section(B, D),
            _crypto_section(B, D, limit=5),
            PROBLEM.strip(),
        ])
    _page(B, PATH, "Курси валют сьогодні: НБУ і банки",
          "Курс валют сьогодні: НБУ, банки, конвертер, графік — TradFi8",
          "Офіційний курс гривні НБУ на сьогодні й на завтра, купівля й продаж долара та євро в банках, найвигідніший курс, зміна за тиждень і рік, конвертер, графік до 5 років, метали й криптовалюти.",
          "Офіційний курс НБУ, купівля й продаж у банках із найвигіднішим курсом, зміна за тиждень, місяць і рік, конвертер, графік до 5 років, банківські метали й криптовалюти. Дані — з офіційних відкритих джерел.",
          FAQ_MAIN, [home, main], body_main, "Курси валют: офіційний курс НБУ і курси банків")

    for cc in HIST:
        slug, nom, gen, w, wgen, sym = P.CCY[cc]
        h1 = f"Курс {wgen} сьогодні"
        crumbs = [home, main, (h1, f"{B.SITE}/{PATH}/{slug}/")]
        bank = (lambda D, cc=cc: _bank_section(B, D, [cc])) if cc in ("USD", "EUR") else (lambda D, cc=cc: _cross_section(B, D, cc))

        def body_cc(D, cc=cc, bank=bank):
            parts = [_nbu_section(B, D, [cc], cc, more=True), bank(D), _cash_section(B, D, [cc]), _chg_section(B, H, [cc], f"Як змінився курс {P.CCY[cc][4]}"),
                     _conv_section(B, D, cc), _chart_section(cc)]
            if cc == "USD":
                parts.append(PROBLEM.strip())
            return "\n\n  ".join(parts)
        bank_desc = "купівля й продаж у банках, найвигідніший курс" if cc in ("USD", "EUR") else "крос-курс у банку"
        _page(B, f"{PATH}/{slug}", h1,
              f"Курс {wgen} ({cc}) сьогодні: НБУ і банки, графік — TradFi8",
              f"Офіційний курс {gen} ({cc}) за НБУ на сьогодні й на завтра, {bank_desc}, зміна за тиждень і рік, конвертер і графік {wgen} до 5 років.",
              f"Офіційний курс {gen} за НБУ, {bank_desc}, зміна курсу, конвертер і графік до 5 років. Дані — з офіційних відкритих джерел.",
              _faq_cc(cc), crumbs, body_cc, f"Курс {gen} ({cc}) за НБУ і в банках")

    def body_nbu(D):
        return "\n\n  ".join([_nbu_section(B, D, None, "all", "Офіційний курс усіх валют НБУ", more=False),
                              _metals_section(B, D), _archive_section(), _chart_section()])
    _page(B, f"{PATH}/nbu", "Курс НБУ: усі валюти, метали й архів",
          "Курс НБУ сьогодні й на завтра: усі валюти, метали, архів — TradFi8",
          "Офіційний курс НБУ на сьогодні й на завтра для всіх 40+ валют, облікова ціна золота, срібла, платини й паладію, архів курсу НБУ на будь-яку дату з 1996 року і графік.",
          "Офіційний курс гривні до всіх валют, які встановлює Національний банк, облікові ціни банківських металів і архів курсу на будь-яку дату.",
          FAQ_NBU, [home, main, ("Курс НБУ", f"{B.SITE}/{PATH}/nbu/")], body_nbu, "Офіційний курс НБУ: усі валюти й банківські метали")

    def body_conv(D):
        return "\n\n  ".join([_conv_section(B, D, "USD", full=True), _matrix_section(B, D), _chg_section(B, H, HIST)])
    _page(B, f"{PATH}/konverter", "Конвертер валют онлайн",
          "Конвертер валют онлайн за курсом НБУ і банків — TradFi8",
          "Конвертер валют за офіційним курсом НБУ, середнім і найвигіднішим курсом банків: 40+ валют і гривня, крос-курси долара, євро, злотого, фунта й франка, готові суми.",
          "Порахуйте будь-яку суму в іншій валюті за курсом НБУ, середнім чи найвигіднішим курсом банків. Нижче — таблиця крос-курсів і готові суми.",
          FAQ_CONV, [home, main, ("Конвертер валют", f"{B.SITE}/{PATH}/konverter/")], body_conv,
          extra_ld={"@type": "WebApplication", "name": "Конвертер валют TradFi8", "url": f"{B.SITE}/{PATH}/konverter/",
                    "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "inLanguage": "uk",
                    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "UAH"}})

    def body_cr(D):
        return _crypto_section(B, D, None, "Ціни криптовалют сьогодні")
    _page(B, f"{PATH}/kryptovaliuty", "Курс криптовалют сьогодні",
          "Курс криптовалют сьогодні: біткоїн, ефір у доларах і гривнях — TradFi8",
          "Ціни біткоїна, ефіру, USDT та інших найбільших криптовалют у доларах і гривнях, зміна за добу, тиждень, місяць і рік, капіталізація. Довідково, без порад.",
          "Довідкові ціни найбільших криптовалют у доларах і гривнях, зміна за добу, тиждень, місяць і рік. Без порад купувати: лише цифри й пояснення ризиків.",
          FAQ_CR, [home, main, ("Курс криптовалют", f"{B.SITE}/{PATH}/kryptovaliuty/")], body_cr)


def sitemap_urls(B):
    urls = [(f"{B.SITE}/{PATH}/", "0.9", "daily", UPDATED)]
    for sub in ["nbu"] + [P.CCY[c][0] for c in HIST] + ["konverter", "kryptovaliuty"]:
        urls.append((f"{B.SITE}/{PATH}/{sub}/", "0.8", "daily", UPDATED))
    return urls
