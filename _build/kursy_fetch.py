#!/usr/bin/env python3
"""Збирає курси валют для /kursy-valyut/ (TRADFI8-312). Лише офіційні безкоштовні API, без ключів.

Джерела:
- НБУ — офіційний курс: bank.gov.ua/NBUStatService/v1/statdirectory/exchange?date=YYYYMMDD&json,
  історія: bank.gov.ua/NBU_Exchange/exchange_site?start=..&end=..&valcode=usd&json;
- ПриватБанк — публічний API api.privatbank.ua/p24api/pubinfo (coursid=5 — готівковий, 11 — безготівковий);
- monobank — публічний API api.monobank.ua/bank/currency (ліміт запитів, тому лише тут, не з браузера).
Сайти-агрегатори (Мінфін, kurs.com.ua тощо) не парсимо.

Запуск:  python3 -I _build/kursy_fetch.py [--out data] [--history]
Пише <out>/rates.json і (з --history або якщо файлу немає) <out>/nbu_history.json.
Якщо одне джерело недоступне, лишає його попередні дані з позначкою stale; падає лише без даних НБУ.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request

MAIN = ["USD", "EUR", "PLN", "GBP", "CHF", "CZK", "CAD", "JPY", "CNY", "TRY", "SEK", "NOK", "DKK", "HUF", "MDL", "GEL"]
BANK_CCY = ["USD", "EUR"]
UA = {"User-Agent": "tradfi8-site-rates/1.0 (+https://tradfi8.com.ua/kursy-valyut/)"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def kyiv_now():
    # Точний зсув: остання неділя березня — остання неділя жовтня → UTC+3.
    now = dt.datetime.now(dt.timezone.utc)
    y = now.year

    def last_sunday(m):
        d = dt.date(y, m + 1, 1) - dt.timedelta(days=1) if m < 12 else dt.date(y, 12, 31)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    start = dt.datetime.combine(last_sunday(3), dt.time(1), dt.timezone.utc)
    end = dt.datetime.combine(last_sunday(10), dt.time(1), dt.timezone.utc)
    off = 3 if start <= now < end else 2
    return now.astimezone(dt.timezone(dt.timedelta(hours=off)))


def nbu_day(d):
    rows = get(f"https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?date={d:%Y%m%d}&json")
    return {r["cc"]: (r["rate"], r["txt"]) for r in rows if r.get("cc")}


def nbu(today):
    cur = nbu_day(today)
    if not cur:
        raise RuntimeError("НБУ не повернув курсів на сьогодні")
    # «Зміна за день» — щодо попереднього встановленого курсу: у вихідні НБУ курс не змінює,
    # тому йдемо назад (до 5 днів), доки курс долара не відрізнятиметься.
    prev_date, prev = today, cur
    for _ in range(5):
        prev_date -= dt.timedelta(days=1)
        prev = nbu_day(prev_date)
        if prev.get("USD", (None,))[0] != cur.get("USD", (None,))[0]:
            break
    latest_rows = get("https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json")
    latest_date = None
    latest = {}
    if latest_rows:
        latest_date = dt.datetime.strptime(latest_rows[0]["exchangedate"], "%d.%m.%Y").date()
        latest = {r["cc"]: r["rate"] for r in latest_rows}
    has_next = latest_date is not None and latest_date > today
    rates = []
    for cc in MAIN:
        if cc not in cur:
            continue
        rate, name = cur[cc]
        rates.append({"cc": cc, "name": name, "rate": rate, "prev": prev.get(cc, (None,))[0],
                      "next": latest.get(cc) if has_next else None})
    return {"date": today.isoformat(), "prev_date": prev_date.isoformat(),
            "next_date": latest_date.isoformat() if has_next else None, "rates": rates}


def privat(coursid):
    rows = get(f"https://api.privatbank.ua/p24api/pubinfo?exchange&coursid={coursid}")
    out = {}
    for r in rows:
        if r.get("ccy") in BANK_CCY and r.get("base_ccy") == "UAH":
            out[r["ccy"]] = {"buy": round(float(r["buy"]), 4), "sell": round(float(r["sale"]), 4)}
    return out


def mono():
    codes = {840: "USD", 978: "EUR"}
    out, ts = {}, 0
    for r in get("https://api.monobank.ua/bank/currency"):
        cc = codes.get(r.get("currencyCodeA"))
        if cc and r.get("currencyCodeB") == 980 and "rateBuy" in r:
            out[cc] = {"buy": r["rateBuy"], "sell": r["rateSell"]}
            ts = max(ts, r.get("date", 0))
    return out, ts


def iso(t):
    return t.replace(microsecond=0).isoformat()


def banks(now, old):
    """Курси банків; при збої джерела — попередні дані з old із позначкою stale."""
    old_by_id = {b["id"]: b for b in (old or {}).get("banks", [])}
    specs = [
        ("privat-cash", "ПриватБанк", "готівковий", "https://api.privatbank.ua", lambda: (privat(5), None)),
        ("privat-card", "ПриватБанк", "безготівковий (картка)", "https://api.privatbank.ua", lambda: (privat(11), None)),
        ("mono", "monobank", "безготівковий (картка)", "https://api.monobank.ua", mono),
    ]
    out = []
    for bid, name, kind, src, fn in specs:
        try:
            rates, ts = fn()
            if not rates:
                raise RuntimeError("порожня відповідь")
            upd = iso(dt.datetime.fromtimestamp(ts, now.tzinfo)) if ts else iso(now)
            out.append({"id": bid, "name": name, "kind": kind, "source": src, "updated": upd, "rates": rates})
        except Exception as e:  # noqa: BLE001 — будь-який збій джерела не має зупиняти решту
            print(f"увага: {bid}: {e}", file=sys.stderr)
            if bid in old_by_id:
                b = dict(old_by_id[bid])
                b["stale"] = True
                out.append(b)
    return out


def average(bank_list):
    avg = {}
    for cc in BANK_CCY:
        q = [b["rates"][cc] for b in bank_list if cc in b["rates"] and not b.get("stale")]
        if q:
            avg[cc] = {"buy": round(sum(x["buy"] for x in q) / len(q), 4),
                       "sell": round(sum(x["sell"] for x in q) / len(q), 4), "n": len(q)}
    return avg


def history(today):
    start = today - dt.timedelta(days=366)
    out = {"updated": today.isoformat()}
    for cc in ("USD", "EUR"):
        rows = get("https://bank.gov.ua/NBU_Exchange/exchange_site?"
                   f"start={start:%Y%m%d}&end={today:%Y%m%d}&valcode={cc.lower()}&sort=exchangedate&order=asc&json")
        out[cc] = [[dt.datetime.strptime(r["exchangedate"], "%d.%m.%Y").date().isoformat(), r["rate_per_unit"]]
                   for r in rows]
        if len(out[cc]) < 200:
            raise RuntimeError(f"історія НБУ {cc}: лише {len(out[cc])} точок")
    return out


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def dump(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    os.replace(tmp, path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"))
    ap.add_argument("--history", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    now = kyiv_now()
    today = now.date()
    rates_path = os.path.join(a.out, "rates.json")
    hist_path = os.path.join(a.out, "nbu_history.json")
    old = load(rates_path)

    try:
        nbu_data = nbu(today)
    except Exception as e:  # noqa: BLE001
        print(f"помилка НБУ: {e}", file=sys.stderr)
        if not old:
            return 1
        nbu_data = old["nbu"]
        nbu_data["stale"] = True
    bl = banks(now, old)
    data = {"updated": iso(now), "nbu": nbu_data, "banks": bl, "avg": average(bl),
            "sources": ["https://bank.gov.ua", "https://api.privatbank.ua", "https://api.monobank.ua"]}
    dump(rates_path, data)
    print(f"rates.json: НБУ {nbu_data['date']}, банків {len(bl)}")

    if a.history or not os.path.exists(hist_path):
        try:
            h = history(today)
            dump(hist_path, h)
            print(f"nbu_history.json: USD {len(h['USD'])}, EUR {len(h['EUR'])} точок")
        except Exception as e:  # noqa: BLE001
            print(f"помилка історії НБУ: {e}", file=sys.stderr)
            if not os.path.exists(hist_path):
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
