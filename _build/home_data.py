#!/usr/bin/env python3
"""Дані смуги «Ринок сьогодні» на головній (TRADFI8-1030): data/home.json. Без ключів і без назв банків.

Джерело — знімок курсів, який щогодини збирає .github/workflows/kursy-valyut.yml (гілка kursy-data, файл rates.json):
- НБУ, офіційний курс USD і EUR та банківський метал XAU (золото, грн за тройську унцію) — bank.gov.ua;
- НБУ, «Показники валютного ринку»: середньозважений курс продажу готівкового USD/EUR по всіх банках України;
- CoinGecko — ціна BTC у доларах і зміна за 24 год.
Облікову ставку НБУ змінюють 8 разів на рік — її записуємо вручну нижче (POLICY) після кожного рішення НБУ.

Запуск (автопілот «Сайт · Новини» — перед build_articles.py):  python3 -I _build/home_data.py
Якщо гілка kursy-data недоступна, бере data/rates.json. Збірка (_build/home.py) читає лише data/home.json,
тож вона детермінована і CI може її повторити.
"""
import datetime as dt
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "home.json")
REMOTE = "https://raw.githubusercontent.com/vizoruta10-design/tradfi8-site/kursy-data/rates.json"
UA = {"User-Agent": "tradfi8-site-home/1.0 (+https://tradfi8.com.ua/)"}

# Облікова ставка НБУ: значення, з якої дати діє, дата останнього рішення (перевірено на bank.gov.ua).
POLICY = {"rate": 16.5, "since": "2026-10-30", "decision": "2026-12-17",
          "source": "https://bank.gov.ua/ua/monetary"}


def load_rates():
    try:
        req = urllib.request.Request(REMOTE, headers=UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8")), "kursy-data"
    except Exception as e:  # noqa: BLE001 — будь-яка мережева помилка → запасний знімок
        print(f"kursy-data недоступна ({e}) — беру data/rates.json", file=sys.stderr)
        with open(os.path.join(ROOT, "data", "rates.json"), encoding="utf-8") as f:
            return json.load(f), "data/rates.json"


def prev_cash(date, cc):
    """Курс продажу готівки за попередній робочий день до date (НБУ, kursf) — база для зміни за день."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        import kursy_fetch
        d = dt.date.fromisoformat(date) - dt.timedelta(days=1)
        return round(kursy_fetch.nbu_cash(d)["rates"][cc]["sell"], 2)
    except Exception as e:  # noqa: BLE001 — немає бази → без зміни за день
        print(f"НБУ kursf за день до {date}: {e}", file=sys.stderr)
        return None


def pct(new, old):
    return round((new - old) / old * 100, 2) if old else None


def ovdp_item():
    """Дохідність гривневих ОВДП ≈1 рік з останнього аукціону (data/ovdp.json, готує _build/rynok_data.py, TRADFI8-1031).
    Зміна — у відсоткових пунктах щодо попереднього розміщення того самого строку."""
    try:
        with open(os.path.join(ROOT, "data", "ovdp.json"), encoding="utf-8") as f:
            A = json.load(f)["auctions"]
    except (OSError, ValueError, KeyError):
        return None
    one = [a for a in A if a.get("cur") == "UAH" and a.get("avg") is not None and 300 <= (a.get("days") or 0) <= 550]
    if not one:
        return None
    a, prev = one[0], (one[1] if len(one) > 1 else None)
    return {"id": "ovdp", "label": "ОВДП ≈1 рік", "value": a["avg"], "unit": "%",
            "chpp": round(a["avg"] - prev["avg"], 2) if prev else None, "date": a["date"],
            "note": "середньозважена дохідність гривневих ОВДП на аукціоні Мінфіну (НБУ)", "href": "/ovdp/"}


def build(D, prev):
    nbu = D["nbu"]
    by = {r["cc"]: r for r in nbu["rates"] + nbu.get("metals", [])}
    items = []
    for cc, label in (("USD", "Долар, НБУ"), ("EUR", "Євро, НБУ")):
        r = by[cc]
        items.append({"id": cc.lower() + "-nbu", "label": label, "value": round(r["rate"], 4), "unit": "₴",
                      "ch": pct(r["rate"], r.get("prev")), "date": nbu["date"], "href": f"/kursy-valyut/{cc.lower()}/"})
    cash = D.get("nbu_cash") or {}
    old = {i["id"]: i for i in prev.get("items", [])}
    for cc, label in (("USD", "Долар у банках"), ("EUR", "Євро у банках")):
        r = (cash.get("rates") or {}).get(cc)
        if not r:
            continue
        iid = cc.lower() + "-banks"
        o = old.get(iid, {})
        # Зміна за день: порівнюємо з попереднім днем НБУ, який ми вже записали раніше.
        if o.get("date") and o["date"] != cash["date"]:
            base = o["value"]
        else:
            base = o.get("base") or prev_cash(cash["date"], cc)
        items.append({"id": iid, "label": label, "value": round(r["sell"], 2), "unit": "₴", "base": base,
                      "ch": pct(r["sell"], base) if base else None, "date": cash["date"],
                      "note": "продаж готівки, середньозважений по всіх банках (НБУ)", "href": "/kursy-valyut/"})
    btc = next((c for c in D.get("crypto", []) if c.get("sym") == "BTC"), None)
    if btc:
        items.append({"id": "btc", "label": "Біткоїн", "value": round(btc["usd"]), "unit": "$",
                      "ch": round(btc["ch24"], 2) if btc.get("ch24") is not None else None,
                      "date": (D.get("crypto_updated") or D["updated"])[:10], "note": "зміна за 24 год, CoinGecko",
                      "href": "/kursy-valyut/kryptovaliuty/"})
    if "XAU" in by:
        r = by["XAU"]
        items.append({"id": "xau", "label": "Золото, НБУ", "value": round(r["rate"]), "unit": "₴",
                      "ch": pct(r["rate"], r.get("prev")), "date": nbu["date"], "note": "за тройську унцію",
                      "href": "/zoloto/"})
    ov = ovdp_item()
    if ov:
        items.append(ov)
    items.append({"id": "stavka", "label": "Облікова ставка", "value": POLICY["rate"], "unit": "%", "ch": 0.0,
                  "date": POLICY["decision"], "note": "діє з " + POLICY["since"], "href": "/statti/oblikova-stavka/"})
    return {"updated": D["updated"], "nbu_date": nbu["date"], "items": items,
            "sources": ["https://bank.gov.ua", "https://www.coingecko.com"]}


def main():
    D, src = load_rates()
    prev = {}
    if os.path.isfile(OUT):
        with open(OUT, encoding="utf-8") as f:
            prev = json.load(f)
    H = build(D, prev)
    if prev.get("updated") and H["updated"] < prev["updated"]:
        print(f"Знімок {src} старіший за data/home.json — лишаю як є", file=sys.stderr)
        return
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(H, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"data/home.json: {len(H['items'])} показників, оновлено {H['updated']} ({src}), {dt.date.today()}")


if __name__ == "__main__":
    main()
