"""Еталонні формули нових калькуляторів (TRADFI8-1032, етап 3 порталу TRADFI8-1029).

Ті самі формули, що й у JavaScript на сторінках /kalkulyatory/ovdp/ та /kalkulyatory/ipoteka/
(_build/kalk_novi.py). Ними користуються тести (_build/test_kalk.py, їх запускає check_site.py у CI)
і локальна звірка JS ↔ Python (_build/test_kalk_js.py). Змінюєте формулу — змініть в обох місцях.
"""


# ---------- ОВДП ----------
def ovdp_flows(nominal, coupon_pct, per_year, days):
    """Грошові потоки однієї облігації: [(років до виплати, сума), ...].

    Купони рівномірні (365 / per_year днів), останній купон — у день погашення разом із номіналом.
    per_year = 0 — дисконтна облігація без купонів: лише номінал у день погашення.
    """
    days = max(1.0, float(days))
    if per_year <= 0:
        return [(days / 365.0, float(nominal))]
    per = 365.0 / per_year
    k = max(1, int(-(-(days - 1e-9) // per)))  # скільки купонів лишилось (округлення вгору)
    cpn = nominal * coupon_pct / 100.0 / per_year
    flows = []
    for j in range(k):
        t = days - (k - 1 - j) * per
        flows.append((t / 365.0, cpn + (nominal if j == k - 1 else 0.0)))
    return flows


def ovdp_after_tax(flows, nominal, cost, tax_pct):
    """Податок із купонів і з різниці «номінал − ціна купівлі» (якщо вона додатна)."""
    tx = tax_pct / 100.0
    out = []
    for i, (t, a) in enumerate(flows):
        last = i == len(flows) - 1
        cpn = a - (nominal if last else 0.0)
        net = cpn * (1 - tx)
        if last:
            net += nominal - max(0.0, nominal - cost) * tx
        out.append((t, net))
    return out


def pv(flows, y):
    return sum(a / (1 + y) ** t for t, a in flows)


def ytm(flows, cost):
    """Ефективна річна дохідність до погашення: ставка y, за якої PV потоків = ціна купівлі. Бісекція."""
    lo, hi = -0.99, 10.0
    if cost <= 0 or pv(flows, hi) > cost or pv(flows, lo) < cost:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if pv(flows, mid) > cost:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def ovdp(nominal, qty, price, coupon_pct, per_year, days, comm_pct, tax_pct):
    cost = price * (1 + comm_pct / 100.0)  # за одну облігацію з комісією
    flows = ovdp_after_tax(ovdp_flows(nominal, coupon_pct, per_year, days), nominal, cost, tax_pct)
    y = ytm(flows, cost)
    got = sum(a for _, a in flows)
    return {"ytm": y, "paid": cost * qty, "received": got * qty, "income": (got - cost) * qty,
            "coupons": len(flows) if per_year > 0 else 0,
            "dep_equiv": (y / 0.77) if y is not None else None}


# ---------- Іпотека ----------
def ipoteka(price, down_pct, rate_pct, years, scheme):
    """scheme: 'ann' — ануїтет (рівні платежі), 'cls' — класична (рівні частки тіла, відсотки від залишку)."""
    S = price * (1 - down_pct / 100.0)
    n = max(1, round(years * 12))
    i = rate_pct / 100.0 / 12
    bal, rows, total, interest = S, [], 0.0, 0.0
    ann = (S * i / (1 - (1 + i) ** -n)) if i else S / n
    for m in range(1, n + 1):
        pct = bal * i
        body = (ann - pct) if scheme == "ann" else S / n
        if m == n:
            body = bal  # закриваємо округлення
        pay = body + pct
        bal -= body
        total += pay
        interest += pct
        rows.append((m, pay, pct, body, max(0.0, bal)))
    return {"loan": S, "first": rows[0][1], "last": rows[-1][1], "total": total, "interest": interest,
            "down": price - S, "rows": rows}


def yearly(rows):
    """Підсумок графіка за роками: (рік, платежі, відсотки, тіло, залишок на кінець року)."""
    out = []
    for k in range(0, len(rows), 12):
        part = rows[k:k + 12]
        out.append((k // 12 + 1, sum(r[1] for r in part), sum(r[2] for r in part), sum(r[3] for r in part), part[-1][4]))
    return out


# ---------- Конвертер (крос-курс через гривню, як у assets/kursy.js) ----------
def convert(amount, uah_per_from, uah_per_to):
    return amount * uah_per_from / uah_per_to
