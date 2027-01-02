"""Сторінка /depozyty/ — ставки депозитів у гривні й доларах (TRADFI8-1033, етап 4 порталу TRADFI8-1029).

Дані — data/depozyty.json: ставки строкових вкладів для фізичних осіб на 3, 6 і 12 місяців з офіційних сайтів банків.
Оновлення — щотижня: людина або агент звіряє кожне джерело (_build/depozyty_data.py --check допомагає знайти,
де цифри на сторінці банку змінилися), виправляє JSON і ставить нову дату «checked».
Тут — лише детермінована розмітка: усі цифри вже в HTML, без JavaScript і без запитів із браузера.

Межі (рішення Руслана, TRADFI8-1029): жодних рейтингів, оцінок чи відгуків про банки. Таблиця впорядкована лише за
розміром ставки, кожен рядок має посилання на джерело, на сторінці — дата перевірки й «не є фінансовою порадою».
Викликається з build_articles.py:  depozyty.build_all(B), depozyty.sitemap_urls(B).
"""
import json
import os

import pages_q1

UPDATED = "2026-12-30"  # дата зміни сторінки (ставки оновлюються окремо — поле checked у JSON)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TERMS = ("3", "6", "12")
TOP = 10
TAX = 0.23  # 18% ПДФО + 5% військовий збір з відсотків за депозитом (ПКУ)
MONTHS_GEN = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня",
              "жовтня", "листопада", "грудня"]
NOTE = ("Ставки наведено довідково з офіційних сайтів банків на дату перевірки. Порядок у таблиці — лише за розміром "
        "ставки, це не рейтинг і не оцінка надійності банку. Інформація має освітній характер і не є фінансовою чи "
        "інвестиційною порадою; перед відкриттям вкладу звірте умови в договорі.")


def _load(name):
    try:
        with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _n(x, d=2):
    if x is None:
        return "—"
    s = f"{x:.{d}f}".rstrip("0").rstrip(".") if d else f"{x:.0f}"
    return s.replace(".", ",")


def _net(x):
    """Ставка «на руки» після 23% податків — завжди з двома знаками (12,90%), щоб стовпець читався рівно."""
    return "—" if x is None else f"{x * (1 - TAX):.2f}".replace(".", ",")


def _dmy(iso):
    return f"{iso[8:10]}.{iso[5:7]}.{iso[0:4]}" if iso else "—"


def _date_uk(iso):
    return f"{int(iso[8:10])} {MONTHS_GEN[int(iso[5:7]) - 1]} {iso[0:4]}"


def _key(cur):
    # Більша ставка на 12 міс. — вище; далі 6 і 3 міс. Банк без ставки на строк іде нижче.
    return lambda b: tuple(-(b[cur].get(t) if b[cur].get(t) is not None else -1) for t in reversed(TERMS)) + (b["bank"],)


def top(D, cur):
    rows = [b for b in D.get("banks", []) if any(b.get(cur, {}).get(t) is not None for t in TERMS)]
    return sorted(rows, key=_key(cur))[:TOP]


def _best(D, cur, term):
    vals = [b[cur][term] for b in D.get("banks", []) if b.get(cur, {}).get(term) is not None]
    return max(vals) if vals else None


def _median(D, cur, term):
    vals = sorted(b[cur][term] for b in D.get("banks", []) if b.get(cur, {}).get(term) is not None)
    if not vals:
        return None
    m = len(vals) // 2
    return vals[m] if len(vals) % 2 else (vals[m - 1] + vals[m]) / 2


def _table(B, rows, cur):
    best = {t: max((b[cur].get(t) or 0) for b in rows) if rows else 0 for t in TERMS}
    out = []
    for i, b in enumerate(rows, 1):
        cells = []
        for t in TERMS:
            v = b[cur].get(t)
            mark = ' class="best"' if v is not None and v == best[t] and v > 0 else ""
            cells.append(f"<td{mark}>{_n(v) + '%' if v is not None else '—'}</td>")
        r12 = b[cur].get("12")
        net = f"{_net(r12)}%" if r12 is not None else "—"
        note = f'<small>{B.esc(b["note"])}</small>' if b.get("note") else ""
        out.append(f'<tr><td>{i}</td><th scope="row">{B.esc(b["bank"])}<small>{B.esc(b["product"])}</small></th>'
                   f'{"".join(cells)}<td class="hide-s">{net}</td>'
                   f'<td class="hide-s">{B.esc(b.get("min_sum") or "—")}<small>{B.esc(b.get("payout") or "")}</small>{note}</td>'
                   f'<td><a href="{B.esc(b["url"])}" rel="noopener nofollow">сайт банку</a></td></tr>')
    head = ('<thead><tr><th scope="col">№</th><th scope="col">Банк і вклад</th><th scope="col">3 міс.</th>'
            '<th scope="col">6 міс.</th><th scope="col">12 міс.</th><th scope="col" class="hide-s">12 міс. «на руки»</th>'
            '<th scope="col" class="hide-s">Сума й виплата</th><th scope="col">Джерело</th></tr></thead>')
    return f'<div class="fxscroll"><table class="fxt dep">{head}<tbody>{"".join(out)}</tbody></table></div>'


def _ctx():
    """Облікова ставка й ОВДП ≈1 рік — з тих самих JSON, що й смуга на головній (data/home.json)."""
    H = _load("home.json") or {}
    it = {i["id"]: i for i in H.get("items", [])}
    return it.get("stavka"), it.get("ovdp")


def _body(B, D):
    if not D or not D.get("banks"):
        return '<p>Таблиця ставок тимчасово недоступна. Умови вкладів публікують банки на своїх сайтах.</p>'
    checked = D["checked"]
    uah, usd = top(D, "uah"), top(D, "usd")
    n = len(D["banks"])
    stavka, ovdp = _ctx()
    b12, m12, u12 = _best(D, "uah", "12"), _median(D, "uah", "12"), _best(D, "usd", "12")
    chips = [
        f'<div><span>Гривня, 12 міс., найвища</span><b>{_n(b12)}%</b><small>«на руки» ≈{_net(b12)}%</small></div>',
        f'<div><span>Гривня, 12 міс., медіана</span><b>{_n(m12)}%</b><small>серед {n} перевірених банків</small></div>',
        f'<div><span>Долар, 12 міс., найвища</span><b>{_n(u12)}%</b><small>«на руки» ≈{_net(u12)}%</small></div>',
    ]
    if stavka:
        chips.append(f'<div><span>Облікова ставка НБУ</span><b>{_n(stavka["value"])}%</b><small>для порівняння</small></div>')
    if ovdp:
        chips.append(f'<div><span>ОВДП ≈1 рік</span><b>{_n(ovdp["value"])}%</b><small>без податку, <a href="/ovdp/">аукціон {_dmy(ovdp["date"])}</a></small></div>')
    skipped = D.get("skipped") or []
    skipped_html = ""
    if skipped:
        skipped_html = ("<p class=\"note\">Не ввійшли в перевірку цього тижня (сайт банку не відкрився для автоматичної "
                        "перевірки або немає вкладу, що відповідає методиці; перевіримо наступного тижня): "
                        + B.esc(", ".join(skipped)) + ".</p>")
    return f"""<section class="calcbox" id="zaraz" aria-labelledby="h-now">
    <h2 id="h-now">Ставки депозитів зараз</h2>
    <div class="fxmkt">{"".join(chips)}</div>
    <p class="note">Ставки — % річних до оподаткування. «На руки» — після 18% ПДФО і 5% військового збору, які банк утримує з відсотків. Дохід за ОВДП фізичних осіб не оподатковується.</p>
  </section>

  <section class="calcbox" id="hryvnia" aria-labelledby="h-uah">
    <h2 id="h-uah">Топ-{len(uah)} ставок депозитів у гривні</h2>
    <p>Найвищі ставки строкових вкладів у гривні серед {n} банків, які ми перевірили {_date_uk(checked)}. Упорядковано за ставкою на 12 місяців.</p>
    {_table(B, uah, "uah")}
  </section>

  <section class="calcbox" id="dolar" aria-labelledby="h-usd">
    <h2 id="h-usd">Топ-{len(usd)} ставок депозитів у доларах</h2>
    <p>Ставки за вкладами в доларах США значно нижчі за гривневі: банки мало кредитують у валюті, тож валютні гроші їм менш потрібні. Упорядковано за ставкою на 12 місяців.</p>
    {_table(B, usd, "usd")}
    {skipped_html}
  </section>

  <section class="calcbox" id="metodyka" aria-labelledby="h-how">
    <h2 id="h-how">Як ми збираємо ставки</h2>
    <ul>
      <li><strong>Джерело — лише офіційний сайт банку</strong> (сторінка депозитів або тарифи). Посилання — у кожному рядку таблиці.</li>
      <li><strong>Який вклад беремо.</strong> Строковий депозит, який може відкрити будь-яка фізична особа: без пенсійних, VIP- і «преміальних» пакетів, без умови «лише нові кошти» чи «лише нові клієнти» і без короткострокових акцій. Якщо таких вкладів у банку кілька — найвища ставка на строк при мінімальній сумі до 50 000 ₴ або 2 000 $.</li>
      <li><strong>Строки</strong> — 3, 6 і 12 місяців (90–95, 180–184 і 365–370 днів). Якщо банк не публікує ставку саме на цей строк, ставимо «—», а не вгадуємо.</li>
      <li><strong>Оновлення — щотижня.</strong> Дата останньої перевірки — угорі сторінки. Банки можуть змінити ставку будь-якого дня, тому перед відкриттям вкладу звірте умови на сайті банку й у договорі.</li>
      <li><strong>Без оцінок.</strong> Порядок — лише за розміром ставки. Висока ставка не означає, що банк кращий чи гірший: ми не оцінюємо банки й не радимо, де відкривати вклад.</li>
    </ul>
  </section>

  <section class="calcbox" id="pereviryty" aria-labelledby="h-check">
    <h2 id="h-check">Що перевірити, крім ставки</h2>
    <ul>
      <li><strong>Гарантія вкладів.</strong> Вклади фізичних осіб у банках — учасниках Фонду гарантування вкладів зараз гарантовані повністю; після перехідного періоду гарантована сума — не менше 600 000 ₴ на вкладника в одному банку. Детальніше — <a href="/statti/bank-zbankrutuvav-depozyt/">«Банк збанкрутував: що буде з депозитом»</a>.</li>
      <li><strong>Податки.</strong> З відсотків утримують 23%: 16% річних «на руки» — це приблизно 12,3%. Порахуйте свій дохід у <a href="/kalkulyatory/depozyt/">депозитному калькуляторі</a> і прочитайте <a href="/statti/podatok-z-depozytu/">про податок з депозиту</a>.</li>
      <li><strong>Дострокове розірвання, поповнення, виплата відсотків.</strong> Щомісячна виплата відсотків зазвичай дає трохи нижчу ставку, ніж виплата в кінці строку; при достроковому розірванні ставку часто перераховують. Як це знайти в договорі — <a href="/statti/yak-chytaty-dohovir-depozytu/">«Як читати договір депозиту»</a>.</li>
      <li><strong>Інфляція.</strong> Реальний дохід — це ставка «на руки» мінус інфляція. Порівняйте з <a href="/ovdp/">дохідністю ОВДП</a> — <a href="/statti/depozyt-chy-ovdp/">що вигідніше</a>.</li>
    </ul>
  </section>"""


FAQ = [
    ("Де зараз найвищі ставки за депозитами?",
     "Дивіться таблиці «Топ-10 ставок депозитів у гривні» і «у доларах» на цій сторінці: там найвищі ставки на 3, 6 і 12 місяців серед банків, які ми перевірили, з датою перевірки й посиланням на сайт кожного банку. Порядок — лише за розміром ставки, це не оцінка банку."),
    ("Скільки я отримаю «на руки» з депозиту?",
     "З відсотків за депозитом банк утримує 18% податку на доходи фізичних осіб і 5% військового збору, разом 23%. Тож ставка 16% річних дає приблизно 12,3% «на руки». Точну суму з вашим строком і капіталізацією порахує депозитний калькулятор."),
    ("Чому ставки в доларах такі низькі?",
     "Банки в Україні мало кредитують у валюті, тому доларові вклади їм потрібні менше, ніж гривневі. Крім того, гривневі ставки вищі, бо враховують інфляцію й ризик девальвації гривні. Порівнюючи, рахуйте дохід в одній валюті з урахуванням можливої зміни курсу."),
    ("Як часто оновлюються ставки на сторінці?",
     "Щотижня: ми звіряємо кожну ставку з офіційним сайтом банку й оновлюємо дату перевірки вгорі сторінки. Банк може змінити ставку будь-якого дня, тож перед відкриттям вкладу звірте умови на його сайті й у договорі."),
    ("Чи гарантовані мої гроші на депозиті?",
     "Вклади фізичних осіб у банках — учасниках Фонду гарантування вкладів фізичних осіб зараз гарантовані повністю. Після завершення перехідного періоду гарантована сума становитиме не менше 600 000 гривень на одного вкладника в одному банку. Перевірити, чи банк є учасником Фонду, можна на сайті fg.gov.ua."),
]


def build_all(B):
    D = _load("depozyty.json")
    checked = D["checked"] if D else None
    meta = (f'Ставки перевірено: {_dmy(checked)}. ' if checked else "") + \
        'Джерело: офіційні сайти банків (посилання в таблиці). Оновлюємо щотижня. Довідково, не є фінансовою порадою.'
    url = f"{B.SITE}/depozyty/"
    home = ("Головна", B.SITE + "/")
    crumbs = [home, ("Ставки депозитів", url)]
    h1 = "Ставки депозитів сьогодні: гривня і долар"
    title = "Ставки депозитів сьогодні: топ-10 у гривні й доларах — TradFi8"
    desc = ("Найвищі ставки депозитів у гривні й доларах на 3, 6 і 12 місяців з офіційних сайтів банків: ставка до "
            "і після податків, дата перевірки, джерело. Оновлення щотижня, без рейтингів банків.")
    lead = ("Топ-10 ставок строкових вкладів у гривні й доларах на 3, 6 і 12 місяців — з сайтів самих банків, з датою "
            "перевірки, ставкою «на руки» й поясненням, що ще перевірити, крім відсотка.")
    graph = [{"@type": "WebPage", "name": h1, "url": url, "inLanguage": "uk", "dateModified": max(UPDATED, checked or UPDATED),
              "description": desc, "publisher": {"@id": f"{B.SITE}/#org"}},
             {"@type": "Dataset", "name": "Ставки депозитів фізичних осіб у банках України: гривня і долар, 3/6/12 місяців",
              "description": "Ставки строкових вкладів для фізичних осіб з офіційних сайтів банків, % річних до оподаткування, з датою перевірки.",
              "url": url, "inLanguage": "uk", "isAccessibleForFree": True,
              "creator": {"@type": "Organization", "name": "TradFi8", "url": B.SITE + "/"},
              "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{B.SITE}/data/depozyty.json"}]},
             pages_q1.faq_ld(FAQ), pages_q1.crumbs_ld(B, crumbs)]
    ld = {"@context": "https://schema.org", "@graph": graph}
    out = B.head(title, desc, url, ld, "website")
    out += f"""<main id="fx-page">
<link rel="stylesheet" href="/assets/kursy.css">
<style>.fxt.dep th small,.fxt.dep td small{{display:block;font-weight:400;opacity:.75;font-size:.8em}}.fxt.dep td.best{{font-weight:700}}</style>
<div class="wrap">
  <div class="crumbs"><a href="/">Головна</a> › Ставки депозитів</div>
  <header class="art"><h1>{B.esc(h1)}</h1><p class="lead">{lead}</p>
  <nav class="chips static fxnav" aria-label="Ринок: таблиці"><a class="chip" aria-current="page" href="/depozyty/">Депозити</a><a class="chip" href="/ovdp/">ОВДП</a><a class="chip" href="/zoloto/">Золото й метали</a><a class="chip" href="/kursy-valyut/">Курси валют</a></nav></header>
  <p class="fxmeta">{meta}</p>

  {_body(B, D)}

  {pages_q1.faq_html(B, FAQ)}
  {B.TG_CTA}
  {B.BYLINE}
  <p class="disc">{NOTE}</p>
</div>
</main>
{B.FOOTER}
</body>
</html>
"""
    B.write("depozyty", out)


def sitemap_urls(B):
    D = _load("depozyty.json") or {}
    return [(f"{B.SITE}/depozyty/", "0.8", "weekly", max(UPDATED, D.get("checked") or UPDATED))]
