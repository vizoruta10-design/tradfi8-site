"""Курси валют (TRADFI8-312): /kursy-valyut/, /kursy-valyut/usd/, /kursy-valyut/eur/ і віджет «Курс сьогодні».

Дані — data/rates.json і data/nbu_history.json. Їх збирає _build/kursy_fetch.py з офіційних API
(НБУ, ПриватБанк, monobank) у GitHub Action «Курси валют» і кладе в гілку kursy-data; знімок у main —
для першого показу без JavaScript. assets/kursy.js на сторінці бере новіший із двох.
Викликається з build_articles.py:  kursy.build_all(B), kursy.sitemap_urls(B), kursy.WIDGET.
"""
import json
import os

import pages_q1

UPDATED = "2026-12-05"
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


def _nbu_rows(B, D, only=None):
    nx = bool(D["nbu"].get("next_date"))
    out = []
    for r in D["nbu"]["rates"]:
        if only and r["cc"] != only:
            continue
        nxt = f'<td>{_n(r.get("next"))}</td>' if nx and r.get("next") is not None else ""
        out.append(f'<tr><th scope="row">{B.esc(r["cc"])} <small>{B.esc(r["name"])}</small></th>'
                   f'<td><b>{_n(r["rate"])}</b></td><td>{_delta(r["rate"], r.get("prev"))}</td>{nxt}</tr>')
    return "".join(out)


def _bank_rows(B, D, ccs):
    out = []
    for b in D["banks"]:
        cells = "".join(f'<td>{_n(b["rates"].get(c, {}).get("buy"), 2)}</td><td>{_n(b["rates"].get(c, {}).get("sell"), 2)}</td>'
                        for c in ccs)
        stale = ", дані застарілі" if b.get("stale") else ""
        out.append(f'<tr><th scope="row">{B.esc(b["name"])} <small>{B.esc(b["kind"])}{stale}</small></th>{cells}</tr>')
    avg = "".join(f'<td><b>{_n(D["avg"].get(c, {}).get("buy"), 2)}</b></td><td><b>{_n(D["avg"].get(c, {}).get("sell"), 2)}</b></td>'
                  for c in ccs)
    out.append(f'<tr class="fxavg"><th scope="row">Середній курс <small>за джерелами вище</small></th>{avg}</tr>')
    return "".join(out)


def _ccname(cc):
    return {"USD": "долар", "EUR": "євро"}.get(cc, cc)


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
     "Курси банків — приблизно кожні 30–60 хвилин у робочий час, історія НБУ — щоночі. Час останнього оновлення вказано над таблицями. "
     "Перед обміном звірте курс у своєму банку: він може змінитися будь-якої миті."),
    ("Звідки дані?",
     "Лише з офіційних відкритих джерел: API Національного банку України та публічних API банків, які самі публікують свої курси. "
     "Ми не копіюємо дані з інших сайтів-агрегаторів."),
]


def _faq_cc(cc):
    w = _ccname(cc)
    return [
        (f"Який офіційний курс {'долара' if cc == 'USD' else 'євро'} сьогодні?",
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


def _page(B, path, h1, title, desc, lead, cc, faq, crumbs):
    D = _load("rates.json")
    url = f"{B.SITE}/{path}/"
    ccs = [cc] if cc else ["USD", "EUR"]
    nx = D and D["nbu"].get("next_date")
    nbu_head = (f'<tr><th scope="col">Валюта</th><th scope="col">Курс, ₴</th><th scope="col">Зміна</th>'
                f'<th scope="col" id="fx-next-h"{"" if nx else " hidden"}>На {_dmy(nx) if nx else ""}</th></tr>')
    bank_head = ('<tr><th scope="col" rowspan="2">Банк</th>' + "".join(f'<th scope="col" colspan="2">{c}</th>' for c in ccs) + "</tr>"
                 + "<tr>" + '<th scope="col">купівля</th><th scope="col">продаж</th>' * len(ccs) + "</tr>")
    cc_attr = f' data-cc="{cc}"' if cc else ""
    nbu_rows = _nbu_rows(B, D, cc if cc else None) if D else ""
    bank_rows = _bank_rows(B, D, ccs) if D else ""
    updated = f'{_dmy(D["updated"])} о {D["updated"][11:16]} (Київ)' if D else "—"
    nbu_date = _dmy(D["nbu"]["date"]) if D else ""
    other = "" if not cc else (' · <a href="/kursy-valyut/eur/">Курс євро</a>' if cc == "USD" else ' · <a href="/kursy-valyut/usd/">Курс долара</a>')
    more_cc = "" if cc else '<p class="relline"><b>Окремо:</b> <a href="/kursy-valyut/usd/">курс долара</a> · <a href="/kursy-valyut/eur/">курс євро</a></p>'
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": h1, "url": url, "inLanguage": "uk", "dateModified": UPDATED,
         "description": desc, "publisher": {"@id": f"{B.SITE}/#org"}},
        {"@type": "Dataset", "name": f"{h1}: офіційний курс НБУ і курси банків",
         "description": "Офіційний курс гривні НБУ, курси купівлі й продажу банків з їхніх відкритих API та історія курсу НБУ за рік.",
         "url": url, "inLanguage": "uk", "isAccessibleForFree": True,
         "creator": {"@type": "Organization", "name": "TradFi8", "url": B.SITE + "/"},
         "isBasedOn": ["https://bank.gov.ua/ua/markets/exchangerates"],
         "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{B.SITE}/data/rates.json"},
                          {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{B.SITE}/data/nbu_history.json"}]},
        pages_q1.faq_ld(faq),
        pages_q1.crumbs_ld(B, crumbs),
    ]}
    crumbs_html = " › ".join(f'<a href="{u.replace(B.SITE, "")}">{B.esc(n)}</a>' for n, u in crumbs[:-1]) + f" › {B.esc(crumbs[-1][0])}"
    conv_def = cc or "USD"
    out = B.head(title, desc, url, ld, "website")
    out += f"""<main id="fx-page">
<link rel="stylesheet" href="/assets/kursy.css">
<div class="wrap">
  <div class="crumbs">{crumbs_html}</div>
  <header class="art"><h1>{B.esc(h1)}</h1><p class="lead">{lead}</p>
  <div class="chips static"><a class="chip" href="#nbu">Курс НБУ</a><a class="chip" href="#banky">Банки</a><a class="chip" href="#fx-conv">Конвертер</a><a class="chip" href="#fx-chart">Графік</a><a class="chip" href="#shcho-robyty">Що робити</a></div></header>
  <p class="fxmeta">Оновлено: <span data-fx-updated>{updated}</span>. Джерела: <a href="https://bank.gov.ua/ua/markets/exchangerates" rel="noopener">НБУ</a>, відкриті API банків. Довідково, не фінансова порада.</p>

  <section class="calcbox" id="nbu" aria-labelledby="h-nbu">
    <h2 id="h-nbu">Офіційний курс НБУ на <span data-fx-nbudate>{nbu_date}</span></h2>
    <div class="fxscroll"><table class="fxt"><thead>{nbu_head}</thead><tbody data-fx-nbu{cc_attr}>{nbu_rows}</tbody></table></div>
    <p class="note">Гривень за 1 одиницю валюти. Зміна — щодо попереднього встановленого курсу. Колонка «На …» з’являється, коли НБУ вже встановив курс на наступний день.</p>
  </section>

  <section class="calcbox" id="banky" aria-labelledby="h-bank">
    <h2 id="h-bank">Курси в банках</h2>
    <div class="fxscroll"><table class="fxt"><thead>{bank_head}</thead><tbody data-fx-banks data-cc="{",".join(ccs)}">{bank_rows}</tbody></table></div>
    <p class="note">Купівля — банк купує валюту у вас, продаж — банк продає вам. Показуємо банки, що публікують курси у відкритому API. Перед обміном звірте курс у своєму банку.</p>
  </section>

  <section class="calcbox fxconv" id="fx-conv" aria-labelledby="h-conv">
    <h2 id="h-conv">Конвертер валют</h2>
    <div class="fields">
      <label class="fld"><span>Сума</span><input id="fx-amt" type="number" inputmode="decimal" min="0" step="any" value="100"></label>
      <label class="fld"><span>Курс</span><select id="fx-mode"><option value="nbu">Офіційний НБУ</option><option value="bank">Середній у банках</option></select></label>
      <label class="fld"><span>З валюти</span><select id="fx-from" data-def="{conv_def}"><option value="{conv_def}">{conv_def}</option></select></label>
      <label class="fld"><span>У валюту</span><select id="fx-to"><option value="UAH">UAH</option></select></label>
    </div>
    <div class="fxres"><b id="fx-out" aria-live="polite">—</b><button type="button" class="fxbtn" id="fx-swap">⇄ Поміняти місцями</button></div>
    <p class="note" id="fx-cnote">Для конвертера потрібен увімкнений JavaScript.</p>
  </section>

  <section class="calcbox fxchart" id="fx-chart" data-cc="{conv_def}" aria-labelledby="h-chart">
    <h2 id="h-chart">Графік курсу за НБУ</h2>
    <div class="fxc-ctl">{"" if cc else '<button type="button" class="fxbtn" data-ccy="USD" aria-pressed="true">USD</button><button type="button" class="fxbtn" data-ccy="EUR" aria-pressed="false">EUR</button><span class="sp"></span>'}<button type="button" class="fxbtn" data-days="30" aria-pressed="true">30 днів</button><button type="button" class="fxbtn" data-days="90" aria-pressed="false">90 днів</button><button type="button" class="fxbtn" data-days="365" aria-pressed="false">Рік</button></div>
    <svg viewBox="0 0 640 240" role="img" aria-label="Графік курсу за НБУ"></svg>
    <p class="fxc-info">Для графіка потрібен увімкнений JavaScript.</p>
  </section>

  {PROBLEM.strip()}

  {pages_q1.faq_html(B, faq)}
  {more_cc}
  <p class="relline"><b>Терміни:</b> <a href="/slovnyk/devalvatsiia/">девальвація</a> · <a href="/slovnyk/valiutnyi-ryzyk/">валютний ризик</a> · <a href="/slovnyk/">усі терміни словника</a>{other}</p>
  {B.TG_CTA}
  {B.BYLINE}
  <p class="disc">Курси наведено довідково з офіційних джерел і можуть змінитися будь-якої миті. Інформація має освітній характер і не є фінансовою порадою.</p>
</div>
</main>
{B.FOOTER}
<script src="/assets/kursy.js" defer></script>
</body>
</html>
"""
    B.write(path, out)


def build_all(B):
    home = ("Головна", B.SITE + "/")
    main = (NAME, f"{B.SITE}/{PATH}/")
    _page(B, PATH, "Курси валют сьогодні: НБУ і банки",
          "Курс валют сьогодні: НБУ, ПриватБанк, monobank, конвертер — TradFi8",
          "Офіційний курс гривні НБУ на сьогодні, курси купівлі й продажу долара та євро в банках, середній курс, конвертер валют і графік за 30, 90 і 365 днів.",
          "Офіційний курс НБУ, купівля й продаж у банках, конвертер і графік долара та євро. Дані — з офіційних відкритих джерел, оновлюються кілька разів на годину.",
          None, FAQ_MAIN, [home, main])
    for cc, slug, h1, title, desc in (
        ("USD", "usd", "Курс долара сьогодні",
         "Курс долара сьогодні: НБУ і банки, конвертер, графік — TradFi8",
         "Офіційний курс долара США (USD) за НБУ на сьогодні, купівля й продаж у банках, середній курс, конвертер і графік долара за місяць, квартал і рік."),
        ("EUR", "eur", "Курс євро сьогодні",
         "Курс євро сьогодні: НБУ і банки, конвертер, графік — TradFi8",
         "Офіційний курс євро (EUR) за НБУ на сьогодні, купівля й продаж у банках, середній курс, конвертер і графік євро за місяць, квартал і рік."),
    ):
        lead = (f"Офіційний курс {'долара США' if cc == 'USD' else 'євро'} за НБУ, купівля й продаж у банках, конвертер і графік. "
                "Дані — з офіційних відкритих джерел.")
        _page(B, f"{PATH}/{slug}", h1, title, desc, lead, cc, _faq_cc(cc),
              [home, main, (h1, f"{B.SITE}/{PATH}/{slug}/")])


def sitemap_urls(B):
    return [(f"{B.SITE}/{PATH}/", "0.9", "daily", UPDATED),
            (f"{B.SITE}/{PATH}/usd/", "0.8", "daily", UPDATED),
            (f"{B.SITE}/{PATH}/eur/", "0.8", "daily", UPDATED)]
