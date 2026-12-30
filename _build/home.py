"""Смуга «Ринок сьогодні» на головній (TRADFI8-1030): підставляє дані з data/home.json у index.html
між маркерами <!-- smuga:start --> і <!-- smuga:end -->. Дані готує _build/home_data.py (автопілот новин),
тут — лише детермінована розмітка без JavaScript і без запитів із браузера.
"""
import json
import os
import re

SMUGA_RE = re.compile(r"(<!-- smuga:start -->).*?(<!-- smuga:end -->)", re.S)
MONTHS_GEN = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня",
              "жовтня", "листопада", "грудня"]


def num(v, nd):
    s = f"{v:,.{nd}f}".replace(",", " ").replace(".", ",")
    return s.replace("-", "−")


def fmt_value(it):
    v, unit = it["value"], it["unit"]
    if unit == "%":
        return num(v, 2 if it.get("id") == "ovdp" else 1) + "%"
    nd = 2 if v < 1000 else 0
    return num(v, nd) + " " + unit


def fmt_pp(pp):
    """Зміна дохідності — у відсоткових пунктах (ОВДП, TRADFI8-1031)."""
    if pp is None:
        return '<span class="sm-ch">—</span>'
    if abs(pp) < 0.005:
        return '<span class="sm-ch">без змін</span>'
    cls, arrow = ("up", "▲") if pp > 0 else ("dn", "▼")
    return f'<span class="sm-ch {cls}"><span aria-hidden="true">{arrow}</span> {"+" if pp > 0 else "−"}{num(abs(pp), 2)} п.п.</span>'


def fmt_ch(ch):
    if ch is None:
        return '<span class="sm-ch">—</span>'
    if abs(ch) < 0.005:
        return '<span class="sm-ch">без змін</span>'
    cls, arrow = ("up", "▲") if ch > 0 else ("dn", "▼")
    sign = "+" if ch > 0 else "−"
    return f'<span class="sm-ch {cls}"><span aria-hidden="true">{arrow}</span> {sign}{num(abs(ch), 2)}%</span>'


def date_uk(iso):
    y, m, d = iso[:10].split("-")
    return f"{int(d)} {MONTHS_GEN[int(m) - 1]} {y}"


def strip_html(B, H):
    cells = []
    for it in H["items"]:
        title = f' title="{B.esc(it["note"])}"' if it.get("note") else ""
        d = it.get("date")
        # Дата біля показника, якщо вона відрізняється від дати смуги (правило «цифри з датою»)
        stamp = (f' · <time datetime="{d}">{d[8:10]}.{d[5:7]}</time>'
                 if d and d != H.get("nbu_date") else "")
        cells.append(f'<li><a href="{it["href"]}"{title}><span class="sm-l">{B.esc(it["label"])}{stamp}</span>'
                     f'<b class="sm-v">{fmt_value(it)}</b>{fmt_pp(it.get("chpp")) if "chpp" in it else fmt_ch(it.get("ch"))}</a></li>')
    upd = H["updated"]
    when = f"{date_uk(upd)}, {upd[11:16]}"
    return ("<ul class=\"sm-list\">\n" + "\n".join(cells) + "\n</ul>\n"
            f'<p class="sm-src">Оновлено <time datetime="{upd}">{when}</time>. Зміна — за день (біткоїн — за 24 год, ОВДП — щодо попереднього аукціону, у п.п.); дата біля показника — дата його даних. '
            'Джерела: <a href="https://bank.gov.ua" rel="noopener">НБУ</a> (офіційний курс, золото, облікова ставка, ОВДП, '
            'середньозважений курс продажу готівки в банках), <a href="https://www.coingecko.com" rel="noopener">CoinGecko</a>. '
            'Не є фінансовою порадою.</p>')


def build_home(B):
    with open(os.path.join(B.ROOT, "data", "home.json"), encoding="utf-8") as f:
        H = json.load(f)
    path = os.path.join(B.ROOT, "index.html")
    html = open(path, encoding="utf-8").read()
    new, k = SMUGA_RE.subn(lambda m: m.group(1) + "\n" + strip_html(B, H) + "\n" + m.group(2), html)
    if k != 1:
        raise SystemExit(f"index.html: має бути рівно одна пара маркерів <!-- smuga:start/end -->, зараз {k}")
    if new != html:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
