#!/usr/bin/env python3
"""Дані сторінок /ovdp/ і /zoloto/ (TRADFI8-1031): data/ovdp.json і data/zoloto.json. Без ключів і без назв банків.

Джерела — лише відкриті API Національного банку (bank.gov.ua/ua/open-data/api-dev):
- ОВДП: «Результати розміщення ОВДП» — https://bank.gov.ua/NBU_ovdp?json (останній аукціон) і ?date=ДД.ММ.РРРР&json
  (аукціон на дату). Аукціони Мінфіну зазвичай щовівторка; беремо всі робочі дні від останнього відомого аукціону,
  тож щоденний запуск робить лише кілька запитів, а перший — заповнює історію за OVDP_DAYS.
- Банківські метали: облікова ціна НБУ (грн за тройську унцію) — https://bank.gov.ua/NBU_Exchange/exchange_site
  (діапазон дат, valcode=xau/xag/xpt/xpd), історія за рік.

Запуск (автопілот «Сайт · Новини» — разом із _build/home_data.py, перед build_articles.py):
    python3 -I _build/rynok_data.py
Збірка (_build/rynok.py) читає лише ці JSON, тож вона детермінована і CI може її повторити.
Якщо API недоступне — файл лишається як був (сторінка покаже останні відомі дані з датою).
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
UA = {"User-Agent": "tradfi8-site-rynok/1.0 (+https://tradfi8.com.ua/ovdp/)"}
NBU = "https://bank.gov.ua"
HISTORY_DAYS = 400          # скільки днів історії облікової ціни металів тримати (зміна за рік)
OVDP_DAYS = 190             # історія аукціонів ОВДП — пів року
METALS = [("XAU", "Золото"), ("XAG", "Срібло"), ("XPT", "Платина"), ("XPD", "Паладій")]


def kyiv_now():
    # Київ: UTC+2 узимку, UTC+3 улітку (остання неділя березня — остання неділя жовтня).
    u = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    y = u.year
    last_sun = lambda m: max(dt.date(y, m, d) for d in range(25, 32) if dt.date(y, m, d).weekday() == 6)
    start = dt.datetime.combine(last_sun(3), dt.time(1), dt.timezone.utc)
    end = dt.datetime.combine(last_sun(10), dt.time(1), dt.timezone.utc)
    off = 3 if start <= u < end else 2
    return u.astimezone(dt.timezone(dt.timedelta(hours=off)))


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:  # noqa: BLE001 — повтор, далі помилка нагору
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def load(name):
    try:
        with open(os.path.join(DATA, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def dump(name, obj):
    with open(os.path.join(DATA, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def iso(dmy):
    d, m, y = dmy.split(".")
    return f"{y}-{m}-{d}"


# ---------- ОВДП ----------

def auction_row(r):
    return {"date": iso(r["AuctionDate"]), "num": str(r.get("AuctionNum") or ""), "isin": r["StockCode"],
            "cur": r.get("ValCode") or "UAH", "pay": iso(r["PayDate"]) if r.get("PayDate") else None,
            "repay": iso(r["RepayDate"]), "days": r.get("DaysToRepay"), "bucket": r.get("Bucket") or "",
            "avg": r.get("AvgLevel"), "min": r.get("MinLevel"), "max": r.get("MaxLevel"),
            "cut": r.get("IncomeLevel"), "sold": r.get("VolumeSold"), "submit": r.get("VolumeSubmit"),
            "attr": r.get("Attraction")}


def fetch_auctions(old):
    rows = {(a["date"], a["isin"], a["num"]): a for a in old.get("auctions", [])}
    today = kyiv_now().date()
    known = max((a["date"] for a in rows.values()), default=None)
    start = (dt.date.fromisoformat(known) + dt.timedelta(days=1)) if known else today - dt.timedelta(days=OVDP_DAYS)
    got = 0
    for r in get(f"{NBU}/NBU_ovdp?json") or []:  # останній аукціон
        a = auction_row(r)
        rows[(a["date"], a["isin"], a["num"])] = a
        got += 1
    d = start
    while d <= today:
        if d.weekday() < 5:
            try:
                for r in get(f"{NBU}/NBU_ovdp?date={d:%d.%m.%Y}&json", tries=2) or []:
                    a = auction_row(r)
                    if a["date"] == d.isoformat():  # API без аукціону на дату віддає останній — не дублюємо
                        rows[(a["date"], a["isin"], a["num"])] = a
                        got += 1
            except Exception as e:  # noqa: BLE001 — пропущений день доповнить наступний запуск
                print(f"ОВДП {d}: {e}", file=sys.stderr)
        d += dt.timedelta(days=1)
    cut = (today - dt.timedelta(days=OVDP_DAYS)).isoformat()
    auctions = sorted((a for a in rows.values() if a["date"] >= cut), key=lambda a: (a["date"], a["num"]), reverse=True)
    return auctions, got


def build_ovdp():
    old = load("ovdp.json")
    auctions, got = fetch_auctions(old)
    if not auctions:
        raise RuntimeError("НБУ не повернув жодного аукціону ОВДП")
    out = {"updated": kyiv_now().isoformat(), "last_auction": auctions[0]["date"], "auctions": auctions,
           "sources": [f"{NBU}/ua/open-data/api-dev", "https://mof.gov.ua/uk/ovdp"]}
    if old.get("auctions") == auctions:
        out["updated"] = old.get("updated", out["updated"])  # нових аукціонів немає — не змінюємо файл даремно
    dump("ovdp.json", out)
    print(f"data/ovdp.json: {len(auctions)} розміщень, останній аукціон {auctions[0]['date']} (запитів з даними: {got})")


# ---------- Банківські метали ----------

def build_zoloto():
    today = kyiv_now().date()
    # НБУ встановлює облікову ціну й на наступний робочий день — беремо й «завтра», а показуємо на сьогодні.
    start, end = today - dt.timedelta(days=HISTORY_DAYS), today + dt.timedelta(days=4)
    hist = {}
    for cc, _ in METALS:
        rows = get(f"{NBU}/NBU_Exchange/exchange_site?start={start:%Y%m%d}&end={end:%Y%m%d}"
                   f"&valcode={cc.lower()}&sort=exchangedate&order=asc&json")
        hist[cc] = sorted((iso(r["exchangedate"]), round(float(r["rate_per_unit"]), 2)) for r in rows)
    if not hist["XAU"]:
        raise RuntimeError("НБУ не повернув облікову ціну золота")
    t = today.isoformat()
    metals = []
    for cc, name in METALS:
        pts = hist[cc]
        cur = [p for p in pts if p[0] <= t]
        nxt = [p for p in pts if p[0] > t]
        if not cur:
            continue
        metals.append({"cc": cc, "name": name, "date": cur[-1][0], "rate": cur[-1][1],
                       "prev": cur[-2][1] if len(cur) > 1 else None,
                       "next": nxt[0][1] if nxt else None, "next_date": nxt[0][0] if nxt else None})
    old = load("zoloto.json")
    out = {"updated": kyiv_now().isoformat(), "date": metals[0]["date"], "metals": metals,
           "history": {cc: [p for p in hist[cc] if p[0] <= t] for cc, _ in METALS},
           "sources": [f"{NBU}/ua/markets/exchangerates", f"{NBU}/ua/open-data/api-dev"]}
    if {k: old.get(k) for k in ("metals", "history")} == {k: out[k] for k in ("metals", "history")}:
        out["updated"] = old.get("updated", out["updated"])
    dump("zoloto.json", out)
    print(f"data/zoloto.json: {len(metals)} метали, ціна золота на {out['date']}: {metals[0]['rate']} грн/унц.")


def main():
    ok = True
    for fn in (build_ovdp, build_zoloto):
        try:
            fn()
        except Exception as e:  # noqa: BLE001 — одне джерело впало: інше все одно оновлюємо, старий файл лишається
            ok = False
            print(f"{fn.__name__}: {e} — лишаю попередні дані", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
