#!/usr/bin/env python3
"""Тести калькуляторів ОВДП, іпотеки й конвертера (TRADFI8-1032). Без мережі й без сторонніх бібліотек.

Запускає check_site.py у CI (run(errors)); окремо: python3 -I _build/test_kalk.py
1) формули _build/kalk_formuly.py дають відомі контрольні значення (пораховані незалежно, вручну);
2) приклади з тексту сторінок /kalkulyatory/ovdp/ та /kalkulyatory/ipoteka/ збігаються з формулами;
3) у JS сторінок ті самі формули (K_MATH з kalk_novi.py), конвертер веде на наявну сторінку.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import kalk_formuly as K  # noqa: E402
import kalk_novi  # noqa: E402


def _near(a, b, tol):
    return a is not None and abs(a - b) <= tol


def _uah(s):
    """«3 456 472 ₴» → 3456472.0; «16,64%» → 16.64."""
    return float(re.sub(r"[^\d,.-]", "", s.replace("\xa0", " ")).replace(",", "."))


def check_formulas(errors):
    E = errors.append
    # ОВДП за номіналом: купон 16%, 2 рази на рік, 2 роки → YTM = 1,08² − 1 = 16,64%, дохід 4 × 80 ₴ × 10.
    r = K.ovdp(1000, 10, 1000, 16, 2, 730, 0, 0)
    if not _near(r["ytm"], 0.1664, 1e-9) or not _near(r["income"], 3200, 1e-6) or r["coupons"] != 4:
        E(f"ОВДП: за номіналом очікували 16,64% і 3 200 ₴, отримали {r}")
    # Дисконтна: 870 ₴ → 1 000 ₴ за рік → 1000/870 − 1.
    r = K.ovdp(1000, 1, 870, 0, 0, 365, 0, 0)
    if not _near(r["ytm"], 1000 / 870 - 1, 1e-9) or r["coupons"] != 0:
        E(f"ОВДП: дисконтна очікували {1000 / 870 - 1:.6f}, отримали {r['ytm']}")
    # Ціна вища за номінал → дохідність нижча за купон; нижча → вища.
    hi = K.ovdp(1000, 1, 1030, 16, 2, 730, 0, 0)["ytm"]
    lo = K.ovdp(1000, 1, 970, 16, 2, 730, 0, 0)["ytm"]
    if not (lo > 0.1664 > hi):
        E(f"ОВДП: дохідність має спадати з ціною: 970 ₴ → {lo}, 1030 ₴ → {hi}")
    # Комісія 1% = та сама облігація, куплена за 1 010 ₴.
    if not _near(K.ovdp(1000, 1, 1000, 16, 2, 730, 1, 0)["ytm"], K.ovdp(1000, 1, 1010, 16, 2, 730, 0, 0)["ytm"], 1e-12):
        E("ОВДП: комісія 1% має дорівнювати ціні 1 010 ₴")
    # Податок 23% за номіналом: купон 16% × 0,77 = 12,32% двічі на рік → 1,0616² − 1.
    if not _near(K.ovdp(1000, 1, 1000, 16, 2, 730, 0, 23)["ytm"], 1.0616 ** 2 - 1, 1e-9):
        E("ОВДП: податок 23% за номіналом має дати 1,0616² − 1")
    # Купон раз на рік, рік до погашення: YTM = купон.
    if not _near(K.ovdp(1000, 1, 1000, 15, 1, 365, 0, 0)["ytm"], 0.15, 1e-9):
        E("ОВДП: річний купон 15% за номіналом за рік має дати 15%")

    # Іпотека: ануїтет 1 200 000 ₴, 12% (1% на місяць), 10 років → 17 216,52 ₴ (таблиця ануїтетів).
    a = K.ipoteka(1500000, 20, 12, 10, "ann")
    if not _near(a["loan"], 1200000, 1e-6) or not _near(a["first"], 17216.51647, 0.01) or not _near(a["last"], a["first"], 0.01):
        E(f"Іпотека: ануїтет очікували 17 216,52 ₴, отримали {a['first']:.2f} / {a['last']:.2f}")
    if not _near(a["total"], a["first"] * 120, 0.5) or not _near(a["interest"], a["total"] - a["loan"], 0.01):
        E("Іпотека: ануїтет — сума платежів має дорівнювати платіж × n, переплата = сума − кредит")
    # Класична: переплата = S × i × (n + 1) / 2; перший = S/n + S·i; останній = (S/n)(1 + i).
    c = K.ipoteka(1500000, 20, 12, 10, "cls")
    S, i, n = 1200000, 0.01, 120
    if not (_near(c["interest"], S * i * (n + 1) / 2, 0.01) and _near(c["first"], S / n + S * i, 0.01)
            and _near(c["last"], S / n * (1 + i), 0.01)):
        E(f"Іпотека: класична схема не збігається з формулою: {c['first']:.2f} / {c['last']:.2f} / {c['interest']:.2f}")
    if c["interest"] >= a["interest"]:
        E("Іпотека: класична схема має давати меншу переплату, ніж ануїтет")
    for name, r in (("ануїтет", a), ("класична", c)):
        if abs(r["rows"][-1][4]) > 1e-6 or not _near(sum(x[3] for x in r["rows"]), r["loan"], 1e-4):
            E(f"Іпотека ({name}): після останнього платежу борг має бути 0, а тіло разом = кредит")
        y = K.yearly(r["rows"])
        if len(y) != 10 or not _near(sum(x[1] for x in y), r["total"], 1e-4) or y[-1][4] > 1e-6:
            E(f"Іпотека ({name}): річний графік — 10 рядків, сума = усі платежі, залишок на кінець 0")
    # Нульова ставка: платіж = кредит / n.
    z = K.ipoteka(1200000, 0, 0, 10, "ann")
    if not _near(z["first"], 10000, 1e-9) or not _near(z["interest"], 0, 1e-9):
        E("Іпотека: за 0% платіж має бути кредит / n без переплати")

    # Конвертер: 100 USD → EUR = 100 × курс USD / курс EUR (крос-курс через гривню, як у assets/kursy.js).
    if not _near(K.convert(100, 45.1048, 48.1496), 100 * 45.1048 / 48.1496, 1e-12) or K.convert(5, 1, 1) != 5:
        E("Конвертер: крос-курс через гривню рахується неправильно")


def _page(slug):
    with open(os.path.join(ROOT, "kalkulyatory", slug, "index.html"), encoding="utf-8") as f:
        return f.read()


def _rows(html):
    """Рядки таблиці прикладу після заголовка «Приклад»."""
    part = html.split("<h2>Приклад</h2>", 1)[1].split("</table>", 1)[0]
    rows = re.findall(r"<tr>(.*?)</tr>", part, re.S)[1:]
    return [[re.sub(r"<[^>]+>", "", c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)] for r in rows]


def check_pages(errors):
    E = errors.append
    try:
        o, i, conv = _page("ovdp"), _page("ipoteka"), _page("konverter-valiut")
    except OSError as e:
        E(f"Калькулятори етапу 3: немає сторінки ({e}) — запустіть build_articles.py")
        return
    rows = _rows(o)
    exp = [K.ovdp(1000, 10, 1000, 16, 2, 730, 0, 0), K.ovdp(1000, 10, 1000, 16, 2, 730, 0, 23)]
    if len(rows) != 2:
        E("kalkulyatory/ovdp: у прикладі мають бути 2 рядки")
    else:
        for row, r in zip(rows, exp):
            if not _near(_uah(row[1]), r["ytm"] * 100, 0.005) or not _near(_uah(row[2]), r["income"], 0.5):
                E(f"kalkulyatory/ovdp: приклад «{row[0]}» ({row[1]}, {row[2]}) не збігається з розрахунком "
                  f"({r['ytm'] * 100:.2f}%, {r['income']:.0f} ₴)")
    rows = _rows(i)
    if len(rows) != 2:
        E("kalkulyatory/ipoteka: у прикладі мають бути 2 рядки")
    else:
        for row, sch in zip(rows, ("ann", "cls")):
            r = K.ipoteka(2000000, 20, 15, 20, sch)
            got = [_uah(x) for x in row[1:4]]
            want = [r["first"], r["last"], r["interest"]]
            if any(not _near(g, w, 0.5) for g, w in zip(got, want)):
                E(f"kalkulyatory/ipoteka: приклад «{row[0]}» {got} не збігається з розрахунком {[round(w) for w in want]}")
    # Значення полів за замовчуванням = приклад на сторінці.
    for html, ids in ((o, {"o_nom": "1000", "o_qty": "10", "o_price": "1000", "o_cpn": "16", "o_freq": "2", "o_days": "730",
                            "o_comm": "0", "o_tax": "0"}),
                      (i, {"i_price": "2000000", "i_down": "20", "i_rate": "15", "i_years": "20"})):
        for k, val in ids.items():
            if f'id="{k}" type="number" inputmode="decimal" value="{val}"' not in html:
                E(f"Калькулятори етапу 3: поле {k} має за замовчуванням {val} (як у прикладі)")
    # Формули в JS — ті самі, що в kalk_novi.K_MATH (і в kalk_formuly.py; звірка — test_kalk_js.py).
    for name, html in (("ovdp", o), ("ipoteka", i)):
        if kalk_novi.K_MATH.strip() not in html:
            E(f"kalkulyatory/{name}: у сторінці немає формул K_MATH з _build/kalk_novi.py")
    # Конвертер: переходник на наявну сторінку, noindex, картка на /kalkulyatory/.
    if 'content="0;url=/kursy-valyut/konverter/"' not in conv or "noindex" not in conv:
        E("kalkulyatory/konverter-valiut: має бути noindex-переходник на /kursy-valyut/konverter/")
    if not os.path.isfile(os.path.join(ROOT, "kursy-valyut", "konverter", "index.html")):
        E("kursy-valyut/konverter: сторінки конвертера немає")
    hub = _page("")
    for href in ("/kalkulyatory/ovdp/", "/kalkulyatory/ipoteka/", "/kursy-valyut/konverter/"):
        if f'href="{href}"' not in hub:
            E(f"kalkulyatory/index.html: немає картки {href}")
    # Знімок курсів, з яким працює конвертер, має USD і EUR.
    try:
        with open(os.path.join(ROOT, "data", "rates.json"), encoding="utf-8") as f:
            cc = {r["cc"] for r in json.load(f)["nbu"]["rates"]}
        if not {"USD", "EUR"} <= cc:
            E("data/rates.json: для конвертера бракує USD чи EUR")
    except (OSError, ValueError, KeyError) as e:
        E(f"data/rates.json: не читається ({e})")


def run(errors):
    check_formulas(errors)
    check_pages(errors)


if __name__ == "__main__":
    errs = []
    run(errs)
    for e in errs:
        print("ПОМИЛКА", e)
    print(f"Тести калькуляторів: помилок {len(errs)}")
    sys.exit(1 if errs else 0)
