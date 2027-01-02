#!/usr/bin/env python3
"""Щотижнева перевірка data/depozyty.json (TRADFI8-1033): чи ставки з таблиці досі є на сторінках банків.

Ставки збирає людина або агент вручну з офіційних сайтів банків (методика — на сторінці /depozyty/ і в JSON, поле method),
бо сторінки банків різні й часто змінюються. Цей скрипт лише допомагає: для кожного банку відкриває сторінку-джерело
і шукає на ній кожну ставку з JSON. Якщо якоїсь ставки на сторінці вже немає — друкує «ЗМІНА?»: це сигнал відкрити
сторінку банку, звірити й виправити JSON. Якщо сайт бере ставки з окремого файлу даних, його адреса — у полі "data_url"
(там шукаємо числа без «%»). Банки, де ставки є лише в PDF-тарифі, калькуляторі на JavaScript чи сайт не відкривається
скриптом, позначено "manual": true — їх звіряють у браузері.

    python3 -I _build/depozyty_data.py --check      # звірка з сайтами банків, нічого не змінює
    python3 -I _build/depozyty_data.py --validate   # перевірка формату JSON (без мережі)

Після звірки: виправити цифри в data/depozyty.json, поставити "checked" = дата звірки, перезібрати сайт
(python3 -I _build/build_articles.py) і відкрити PR, як для будь-якої зміни.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "depozyty.json")
UA = {"User-Agent": "Mozilla/5.0 (compatible; tradfi8-site-depozyty/1.0; +https://tradfi8.com.ua/depozyty/)"}
TERMS = ("3", "6", "12")


def load():
    with open(PATH, encoding="utf-8") as f:
        return json.load(f)


def validate(D):
    errs = []
    try:
        dt.date.fromisoformat(D["checked"])
    except (KeyError, ValueError):
        errs.append("checked: має бути дата РРРР-ММ-ДД")
    for i, b in enumerate(D.get("banks", [])):
        tag = b.get("bank") or f"#{i}"
        for k in ("bank", "product", "url"):
            if not b.get(k):
                errs.append(f"{tag}: немає поля {k}")
        if not str(b.get("url", "")).startswith("https://"):
            errs.append(f"{tag}: url має бути https://")
        for cur, hi in (("uah", 30), ("usd", 10)):
            r = b.get(cur)
            if not isinstance(r, dict) or set(r) - set(TERMS):
                errs.append(f"{tag}: {cur} — словник лише з ключами 3/6/12")
                continue
            for t, v in r.items():
                if v is not None and not (isinstance(v, (int, float)) and 0 <= v <= hi):
                    errs.append(f"{tag}: {cur}[{t}] = {v!r} поза межами 0…{hi}")
    return errs


def page_text(url, raw=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        t = r.read().decode("utf-8", "ignore")
    if raw:
        return t
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def found(text, v, pct=True):
    raw = {f"{v:.2f}".rstrip("0").rstrip("."), f"{v:.1f}", f"{v:.2f}"}  # 1.3 → «1,3%», «1,30%»; 16 → «16%», «16,0%»
    variants = raw | {x.replace(".", ",") for x in raw}
    return any(re.search(r"(?<![\d.,])" + re.escape(x) + (r"\s?%" if pct else r"(?![\d])"), text) for x in variants)


def check(D):
    changed = 0
    for b in D.get("banks", []):
        if b.get("manual"):
            print(f"[вручну] {b['bank']}: звірити в браузері — {b['url']}")
            continue
        src = b.get("data_url")
        try:
            text = page_text(src or b["url"], raw=bool(src))
        except Exception as e:  # noqa: BLE001
            print(f"[помилка] {b['bank']}: {e} — {b['url']}")
            changed += 1
            continue
        miss = [f"{cur} {t} міс. {v}%" for cur in ("uah", "usd") for t, v in (b.get(cur) or {}).items()
                if v is not None and not found(text, v, pct=not src)]
        if miss:
            changed += 1
            print(f"[ЗМІНА?] {b['bank']}: не знайшов на сторінці {', '.join(miss)} — {b['url']}")
        else:
            print(f"[ок] {b['bank']}")
    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--validate", action="store_true")
    a = ap.parse_args()
    D = load()
    errs = validate(D)
    for e in errs:
        print("[формат]", e)
    if a.check:
        n = check(D)
        print(f"Банків до звірки вручну: {n}. Дата останньої перевірки в JSON: {D.get('checked')}.")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
