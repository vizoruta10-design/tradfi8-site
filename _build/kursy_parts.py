"""Сторінки розділу «Курси валют» за зразком minfin.com.ua (TRADFI8-332).

Розширення TRADFI8-312: усі валюти НБУ й архів за датою, банківські метали, найкращий курс у банках,
сторінки PLN/GBP/CHF, конвертер із крос-курсами, зміна за 7/30/365 днів, графік до 5 років, криптовалюти.
Таблиці з цифрами — у HTML зі знімка data/*.json (для пошуковиків і без JavaScript); assets/kursy.js
оновлює їх у браузері: знімок із гілки kursy-data, «живий» курс НБУ (bank.gov.ua), monobank і CoinGecko.
"""

CCY = {
    "USD": ("usd", "долар США", "долара США", "долар", "долара", "$"),
    "EUR": ("eur", "євро", "євро", "євро", "євро", "€"),
    "PLN": ("pln", "польський злотий", "польського злотого", "злотий", "злотого", "zł"),
    "GBP": ("gbp", "британський фунт", "британського фунта", "фунт", "фунта", "£"),
    "CHF": ("chf", "швейцарський франк", "швейцарського франка", "франк", "франка", "₣"),
}
HIST = list(CCY)


def subnav(path):
    items = [("kursy-valyut", "Огляд"), ("kursy-valyut/nbu", "НБУ і архів"), ("kursy-valyut/usd", "Долар"),
             ("kursy-valyut/eur", "Євро"), ("kursy-valyut/pln", "Злотий"), ("kursy-valyut/gbp", "Фунт"),
             ("kursy-valyut/chf", "Франк"), ("kursy-valyut/konverter", "Конвертер"),
             ("kursy-valyut/kryptovaliuty", "Криптовалюти")]
    out = []
    for p, n in items:
        cur = ' aria-current="page"' if p == path else ""
        out.append(f'<a class="chip"{cur} href="/{p}/">{n}</a>')
    return '<nav class="chips static fxnav" aria-label="Розділ «Курси валют»">' + "".join(out) + "</nav>"


def pct(x):
    if x is None:
        return "—"
    s = f"{abs(x):.2f}".replace(".", ",")
    if abs(x) < 0.005:
        return '<span class="fx0">0,00%</span>'
    return f'<span class="{"fxup" if x > 0 else "fxdn"}">{"+" if x > 0 else "−"}{s}%</span>'


def pct_plain(x):
    """Зміна ціни криптовалюти: зростання зелене, падіння червоне (навпаки до курсу гривні)."""
    if x is None:
        return "—"
    s = f"{abs(x):.2f}".replace(".", ",")
    return f'<span class="{"fxdn" if x > 0 else "fxup"}">{"+" if x > 0 else "−"}{s}%</span>'


def changes(H, cc):
    """Зміна офіційного курсу за 7, 30 і 365 днів з історії НБУ: (курс, {днів: %})."""
    pts = (H or {}).get(cc) or []
    if not pts:
        return None, {}
    import datetime as dt
    last_d, last = pts[-1]
    out = {}
    for days in (7, 30, 365):
        target = (dt.date.fromisoformat(last_d) - dt.timedelta(days=days)).isoformat()
        base = None
        for d, v in pts:
            if d <= target:
                base = v
            else:
                break
        out[days] = (last - base) / base * 100 if base else None
    return last, out


def best(D, cc):
    """Найвищий курс купівлі (вигідно продати) і найнижчий курс продажу (вигідно купити) серед свіжих джерел."""
    q = [(b, b["rates"][cc]) for b in D.get("banks", []) if cc in b.get("rates", {}) and not b.get("stale")]
    if not q:
        return None, None
    hb = max(q, key=lambda x: x[1]["buy"])
    ls = min(q, key=lambda x: x[1]["sell"])
    return hb, ls
