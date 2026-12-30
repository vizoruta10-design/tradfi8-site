#!/usr/bin/env python3
"""Збирає курси валют для /kursy-valyut/ (TRADFI8-312). Лише офіційні безкоштовні API, без ключів.

Джерела:
- НБУ — офіційний курс: bank.gov.ua/NBUStatService/v1/statdirectory/exchange?date=YYYYMMDD&json,
  історія: bank.gov.ua/NBU_Exchange/exchange_site?start=..&end=..&valcode=usd&json;
- НБУ, «Показники валютного ринку» (statdirectory/kursf, TRADFI8-332): середньозважений курс купівлі й продажу
  готівкової валюти по всіх банках України за попередній робочий день і обсяги купівлі/продажу валюти населенням;
- ПриватБанк — публічний API api.privatbank.ua/p24api/pubinfo (coursid=5 — готівковий, 11 — безготівковий);
- monobank — публічний API api.monobank.ua/bank/currency (купівля/продаж USD і EUR, крос-курси інших валют);
- криптовалюти — офіційний API CoinMarketCap (pro-api.coinmarketcap.com), якщо задано змінну середовища CMC_API_KEY
  (секрет GitHub Actions; ключ ніколи не пишемо у файли й не віддаємо в браузер) — окремий файл crypto_cmc.json лише
  в гілці kursy-data; у rates.json і в main — публічний API CoinGecko. Лише довідкові ціни (TRADFI8-332).
Сайти-агрегатори (Мінфін, kurs.com.ua тощо) не парсимо.

Запуск:  python3 -I _build/kursy_fetch.py [--out data] [--history]
Пише <out>/rates.json і (з --history або якщо файлу немає) <out>/nbu_history.json (рік, щодня)
та <out>/nbu_history_long.json (5 років, щотижня) для USD, EUR, PLN, GBP, CHF.
Якщо одне джерело недоступне, лишає його попередні дані з позначкою stale; падає лише без даних НБУ.
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.request

MAIN = ["USD", "EUR", "PLN", "GBP", "CHF", "CZK", "CAD", "JPY", "CNY", "TRY", "SEK", "NOK", "DKK", "HUF", "MDL", "GEL"]
METALS = ["XAU", "XAG", "XPT", "XPD"]
BANK_CCY = ["USD", "EUR"]
CROSS = {985: "PLN", 826: "GBP", 756: "CHF", 203: "CZK", 124: "CAD", 392: "JPY"}
HIST_CCY = ["USD", "EUR", "PLN", "GBP", "CHF"]
COINS = ["bitcoin", "ethereum", "tether", "ripple", "binancecoin", "solana", "usd-coin", "tron", "dogecoin", "cardano"]  # 10 найбільших відомих монет; без токенізованих кредитів і біржових токенів (TRADFI8-1031)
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
    def row(cc):
        rate, name = cur[cc]
        return {"cc": cc, "name": name, "rate": rate, "prev": prev.get(cc, (None,))[0],
                "next": latest.get(cc) if has_next else None}
    # Спершу популярні валюти (MAIN), далі решта за назвою; банківські метали — окремо.
    rest = sorted((cc for cc in cur if cc not in MAIN and cc not in METALS), key=lambda c: cur[c][1])
    rates = [row(cc) for cc in MAIN + rest if cc in cur]
    metals = [row(cc) for cc in METALS if cc in cur]
    return {"date": today.isoformat(), "prev_date": prev_date.isoformat(),
            "next_date": latest_date.isoformat() if has_next else None, "rates": rates, "metals": metals}


CASH_CCY = ["USD", "EUR", "PLN", "GBP", "CHF"]


def nbu_cash(today):
    """Середньозважений готівковий курс усіх банків і обсяги операцій населення (НБУ, kursf).
    НБУ публікує дані за попередній робочий день — шукаємо найсвіжішу дату з даними (до 10 днів назад)."""
    codes = {str(r["r030"]).zfill(3): r["cc"] for r in get("https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json")
             if r.get("cc")}
    d = today
    for _ in range(10):
        rows = get(f"https://bank.gov.ua/NBUStatService/v1/statdirectory/kursf?date={d:%Y%m%d}&period=d&json")
        rates = {}
        for r in rows:
            cc = codes.get(str(r.get("r030", "")).zfill(3))
            if cc in CASH_CCY and r.get("id_api") in ("AvgKursBuy", "AvgKursSel"):
                rates.setdefault(cc, {})["buy" if r["id_api"] == "AvgKursBuy" else "sell"] = r["value"]
        if rates.get("USD", {}).get("buy"):
            vol = {r["id_api"]: r["value"] for r in rows if r.get("r030") == "000"}
            dt_s = rows[0]["dt"]
            return {"date": f"{dt_s[0:4]}-{dt_s[4:6]}-{dt_s[6:8]}",
                    "rates": {cc: v for cc, v in rates.items() if "buy" in v and "sell" in v},
                    # з погляду населення: «купили» = банки продали готівку (TotalCashVolumSelUsdEqv) тощо
                    "people": {"cash_bought": vol.get("TotalCashVolumSelUsdEqv"), "cash_sold": vol.get("TotalCashVolumBuyUsdEqv"),
                               "all_bought": vol.get("TotalCliBuyFO"), "all_sold": vol.get("TotalCliSelFO")},
                    "source": "https://bank.gov.ua/ua/open-data/api-dev"}
        d -= dt.timedelta(days=1)
    raise RuntimeError("НБУ kursf: немає даних за 10 днів")


def privat(coursid):
    rows = get(f"https://api.privatbank.ua/p24api/pubinfo?exchange&coursid={coursid}")
    out = {}
    for r in rows:
        if r.get("ccy") in BANK_CCY and r.get("base_ccy") == "UAH":
            out[r["ccy"]] = {"buy": round(float(r["buy"]), 4), "sell": round(float(r["sale"]), 4)}
    return out


def mono():
    codes = {840: "USD", 978: "EUR"}
    out, cross, ts = {}, {}, 0
    for r in get("https://api.monobank.ua/bank/currency"):
        if r.get("currencyCodeB") != 980:
            continue
        cc = codes.get(r.get("currencyCodeA"))
        if cc and "rateBuy" in r:
            out[cc] = {"buy": r["rateBuy"], "sell": r["rateSell"]}
            ts = max(ts, r.get("date", 0))
        elif r.get("currencyCodeA") in CROSS and "rateCross" in r:
            cross[CROSS[r["currencyCodeA"]]] = r["rateCross"]
    MONO_CROSS.clear()
    MONO_CROSS.update(cross)
    return out, ts


MONO_CROSS = {}


CMC = "https://pro-api.coinmarketcap.com"
CMC_LIMIT = 30


def cmc_get(path, key):
    req = urllib.request.Request(CMC + path, headers=dict(UA, **{"X-CMC_PRO_API_KEY": key, "Accept": "application/json"}))
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode("utf-8"))
    st = d.get("status") or {}
    if str(st.get("error_code") or 0) != "0":  # v3 повертає код рядком "0" — це успіх
        raise RuntimeError(f"CoinMarketCap {st.get('error_code')}: {st.get('error_message')}")
    return d["data"]


def crypto_cmc(key):
    """Ціни топ-монет, ринок загалом і індекс страху й жадібності з CoinMarketCap (тариф Basic).
    Повертає (coins, market). Глобальні метрики й індекс можуть бути недоступні на тарифі — тоді їх просто немає."""
    rows = cmc_get(f"/v1/cryptocurrency/listings/latest?limit={CMC_LIMIT}&convert=USD", key)
    coins = []
    for r in rows:
        q = (r.get("quote") or {}).get("USD") or {}
        coins.append({"id": r.get("slug"), "sym": r["symbol"].upper(), "name": r["name"], "rank": r.get("cmc_rank"),
                      "usd": q.get("price"), "cap": q.get("market_cap"), "vol": q.get("volume_24h"),
                      "ch1": q.get("percent_change_1h"), "ch24": q.get("percent_change_24h"),
                      "ch7": q.get("percent_change_7d"), "ch30": q.get("percent_change_30d"),
                      "ch90": q.get("percent_change_90d")})
    market = {"source": "cmc"}
    try:
        g = cmc_get("/v1/global-metrics/quotes/latest?convert=USD", key)
        gq = (g.get("quote") or {}).get("USD") or {}
        market.update({"cap": gq.get("total_market_cap"), "vol": gq.get("total_volume_24h"),
                       "cap_ch24": gq.get("total_market_cap_yesterday_percentage_change"),
                       "btc_dom": g.get("btc_dominance"), "eth_dom": g.get("eth_dominance")})
    except Exception as e:  # noqa: BLE001
        print(f"увага: CMC global: {e}", file=sys.stderr)
    try:
        f = cmc_get("/v3/fear-and-greed/latest", key)
        market.update({"fng": f.get("value"), "fng_label": f.get("value_classification")})
    except Exception as e:  # noqa: BLE001
        print(f"увага: CMC fear&greed: {e}", file=sys.stderr)
    return coins, market


def crypto():
    """Довідкові ціни криптовалют у USD (CoinGecko). У гривні перераховує сайт за курсом НБУ."""
    rows = get("https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids=" + ",".join(COINS) +
               "&price_change_percentage=24h,7d,30d,1y")
    out = []
    for r in sorted(rows, key=lambda x: -(x.get("market_cap") or 0)):
        out.append({"id": r["id"], "sym": r["symbol"].upper(), "name": r["name"], "usd": r["current_price"],
                    "cap": r.get("market_cap"),
                    "ch24": r.get("price_change_percentage_24h_in_currency"),
                    "ch7": r.get("price_change_percentage_7d_in_currency"),
                    "ch30": r.get("price_change_percentage_30d_in_currency"),
                    "ch365": r.get("price_change_percentage_1y_in_currency")})
    return out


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
            b = {"id": bid, "name": name, "kind": kind, "source": src, "updated": upd, "rates": rates}
            if bid == "mono" and MONO_CROSS:
                b["cross"] = dict(MONO_CROSS)
            out.append(b)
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
    """Повертає (рік щодня, 5 років щотижня) для HIST_CCY."""
    start = today - dt.timedelta(days=5 * 366)
    year_from = (today - dt.timedelta(days=366)).isoformat()
    short = {"updated": today.isoformat()}
    long = {"updated": today.isoformat(), "step": "7d"}
    for cc in HIST_CCY:
        rows = get("https://bank.gov.ua/NBU_Exchange/exchange_site?"
                   f"start={start:%Y%m%d}&end={today:%Y%m%d}&valcode={cc.lower()}&sort=exchangedate&order=asc&json")
        pts = [[dt.datetime.strptime(r["exchangedate"], "%d.%m.%Y").date().isoformat(), r["rate_per_unit"]] for r in rows]
        short[cc] = [p for p in pts if p[0] >= year_from]
        if len(short[cc]) < 200:
            raise RuntimeError(f"історія НБУ {cc}: лише {len(short[cc])} точок")
        wk = pts[::-7][::-1]  # кожна 7-ма точка, остання — сьогоднішня
        long[cc] = wk
    return short, long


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
    long_path = os.path.join(a.out, "nbu_history_long.json")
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
    try:
        cash = nbu_cash(today)
    except Exception as e:  # noqa: BLE001
        print(f"увага: НБУ kursf: {e}", file=sys.stderr)
        cash = (old or {}).get("nbu_cash")
    try:
        coins = crypto()
        coins_upd = iso(now)
    except Exception as e:  # noqa: BLE001
        print(f"увага: CoinGecko: {e}", file=sys.stderr)
        coins = (old or {}).get("crypto", [])
        coins_upd = (old or {}).get("crypto_updated")
    # CoinMarketCap — окремим файлом crypto_cmc.json і лише за наявності ключа (тобто у workflow, у гілку kursy-data,
    # яка перезаписується без історії). Умови CMC: дані показуємо лише на сайті з підписом «Data provided by
    # CoinMarketCap.com», не публікуємо як відкритий набір даних, не змішуємо з іншими джерелами й не зберігаємо в main.
    key = os.environ.get("CMC_API_KEY", "").strip()
    if key:
        try:
            cmc_coins, cmc_market = crypto_cmc(key)
            dump(os.path.join(a.out, "crypto_cmc.json"),
                 {"updated": iso(now), "source": "CoinMarketCap", "attribution": "Data provided by CoinMarketCap.com",
                  "terms": "https://coinmarketcap.com/legal/pro-api-terms-commercial/",
                  "coins": cmc_coins, "market": cmc_market})
            print(f"crypto_cmc.json: {len(cmc_coins)} монет")
        except Exception as e:  # noqa: BLE001 — помилку пишемо без ключа
            print(f"увага: CoinMarketCap: {str(e).replace(key, '***')}", file=sys.stderr)
    data = {"updated": iso(now), "nbu": nbu_data, "banks": bl, "avg": average(bl),
            "nbu_cash": cash, "crypto": coins, "crypto_updated": coins_upd,
            "sources": ["https://bank.gov.ua", "https://api.privatbank.ua", "https://api.monobank.ua",
                        "https://api.coingecko.com"]}
    dump(rates_path, data)
    print(f"rates.json: НБУ {nbu_data['date']}, банків {len(bl)}")

    if a.history or not os.path.exists(hist_path) or not os.path.exists(long_path):
        try:
            h, hl = history(today)
            dump(hist_path, h)
            dump(long_path, hl)
            print("nbu_history.json: " + ", ".join(f"{c} {len(h[c])}" for c in HIST_CCY) +
                  f"; nbu_history_long.json: {len(hl['USD'])} тижнів")
        except Exception as e:  # noqa: BLE001
            print(f"помилка історії НБУ: {e}", file=sys.stderr)
            if not os.path.exists(hist_path):
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
