#!/usr/bin/env python3
"""Site check: відкриває живий сайт у headless Chrome (комп'ютер і телефон) і шукає проблеми.

Запуск: python3 -I _build/site_check.py [--base https://tradfi8.com.ua] [--out report.md]
Потрібно: pip install playwright && python3 -m playwright install chromium
Код виходу 1, якщо знайдено проблеми; звіт у Markdown пише у --out (для задачі site-error).
"""
import argparse
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

from playwright.sync_api import sync_playwright

VIEWPORTS = {"комп'ютер": (1280, 800), "телефон": (390, 844)}
BAD_TEXT = ("NaN", "Infinity", "undefined")
# Разовий 5xx від GitHub Pages зникає за хвилину, а відкривав задачу site-error (#24, #27, #29, #31, #36, #37 —
# усі закрились самі наступною перевіркою). Сторінку з 5xx перевіряємо ще RETRIES разів з паузою; у звіт іде лише стійкий збій.
TRANSIENT = re.compile(r"(5\d\d на |сторінка відповіла 5\d\d)")
RETRIES = 2
RETRY_PAUSE = 30
# Контрольні приклади калькуляторів: сторінка → список (що ввести, {id поля: очікувані цифри}).
# Порожнє «що ввести» — значення за замовчуванням. Цифри пораховано окремо від сайту (формули нижче).
CONTROL = {
    # 100 000 ₴ на 12 міс. під 15%, податок 23%, без капіталізації:
    # дохід 15 000, податок 3 450, на руки 100000 × 0,15 × 0,77 = 11 550, разом 111 550.
    "/kalkulyatory/depozyt/": [
        ({}, {"d_gross": "15000", "d_taxsum": "3450", "d_net": "11550", "d_total": "111550"}),
    ],
    # Ануїтет 100 000 ₴ на 24 міс. під 30%: r = 0,025, платіж = S·r / (1 − (1+r)^−24) ≈ 5 591, разом ≈ 134 191.
    # Без відсотків (0%): 100 000 / 24 ≈ 4 167 — перевіряє, що поле реагує на введення.
    "/kalkulyatory/kredyt/": [
        ({}, {"c_pay": "5591", "c_total": "134191", "c_over": "34191"}),
        ({"c_rate": "0"}, {"c_pay": "4167", "c_total": "100000", "c_over": "0"}),
    ],
    # Витрати 20 000 × 6 міс. = 120 000; є 0, відкладаю 3 000/міс. → 40 міс.
    "/kalkulyatory/podushka/": [
        ({}, {"p_goal": "120000", "p_need": "120000", "p_time": "40"}),
    ],
    # 10 000 ₴ + 2 000 ₴/міс., 12% річних, 10 років, щомісячна капіталізація:
    # FV = 10000·1,01^120 + 2000·(1,01^120 − 1)/0,01 ≈ 493 081; внесено 250 000; дохід ≈ 243 081; ×1,97.
    "/kalkulyatory/skladnyi-vidsotok/": [
        ({}, {"s_fv": "493081", "s_put": "250000", "s_gain": "243081", "s_x": "197"}),
    ],
}


def sitemap_urls(base):
    with urllib.request.urlopen(base + "/sitemap.xml", timeout=30) as r:
        root = ET.fromstring(r.read())
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    return [e.text.strip().replace("https://tradfi8.com.ua", base) for e in root.findall("s:url/s:loc", ns)]


def check_page(browser, url, base, device, size):
    problems = []
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, locale="uk-UA",
                              is_mobile=device == "телефон", has_touch=device == "телефон")
    page = ctx.new_page()
    page.on("pageerror", lambda e: problems.append(f"помилка JavaScript: {e}"))
    def on_console(m):
        if m.type != "error":
            return
        # Збій мережі на сторонньому ресурсі (лічильник GoatCounter тощо) — не помилка сайту;
        # збої власних ресурсів ловлять on_response і requestfailed нижче (site-error #47).
        if m.text.startswith("Failed to load resource") and not (m.location or {}).get("url", "").startswith(base):
            return
        # Сторонній API (CoinGecko) при 429 відповідає без CORS-заголовка; сайт показує резервні дані (site-error #151).
        cors = re.match(r"Access to fetch at '([^']+)' from origin '[^']+' has been blocked by CORS policy", m.text)
        if cors and not cors.group(1).startswith(base):
            return
        problems.append(f"помилка в консолі: {m.text}")
    page.on("console", on_console)

    def on_response(resp):
        if resp.url.startswith(base) and resp.status >= 400:
            problems.append(f"{resp.status} на {resp.url}")
    page.on("response", on_response)
    page.on("requestfailed", lambda req: req.url.startswith(base) and problems.append(f"не завантажилось: {req.url}"))
    try:
        resp = page.goto(url, wait_until="networkidle", timeout=45000)
        if resp is None or resp.status != 200:
            problems.append(f"сторінка відповіла {resp.status if resp else 'нічим'}")
        text = page.inner_text("body")
        if len(text.strip()) < 200:
            problems.append("сторінка майже порожня")
        if device == "телефон":
            over = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            if over > 1:
                problems.append(f"горизонтальна прокрутка на телефоні: ширше екрана на {over} px")
        if "/kalkulyatory/" in url and page.query_selector("#calc"):
            out = page.inner_text("#calc")
            for bad in BAD_TEXT:
                if re.search(rf"\b{bad}\b", out):
                    problems.append(f"калькулятор показує «{bad}»")
        path = url[len(base):] or "/"
        for inputs, expected in CONTROL.get(path, []) if device == "комп'ютер" else []:
            for el_id, value in inputs.items():
                page.fill(f"#{el_id}", value)  # fill() викликає подію input, як і введення людиною
            label = ", ".join(f"{k}={v}" for k, v in inputs.items()) or "за замовчуванням"
            for el_id, digits in expected.items():
                got = re.sub(r"\D", "", page.inner_text(f"#{el_id}"))
                if got != digits:
                    problems.append(f"контрольний приклад ({label}): #{el_id} = {got or 'порожньо'}, очікується {digits}")
    except Exception as e:  # noqa: BLE001 — будь-який збій сторінки потрапляє у звіт
        problems.append(f"не вдалося відкрити: {e}".splitlines()[0])
    finally:
        ctx.close()
    return problems


def check_with_retry(check, *args, pause=RETRY_PAUSE, sleep=time.sleep):
    """check(*args) → список проблем; якщо серед них є 5xx — повторити до RETRIES разів, повернути останній результат."""
    problems = check(*args)
    for _ in range(RETRIES):
        if not any(TRANSIENT.match(p) for p in problems):
            break
        sleep(pause)
        problems = check(*args)
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://tradfi8.com.ua")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    findings = []
    try:
        urls = sitemap_urls(base)
    except Exception as e:  # noqa: BLE001
        urls = []
        findings.append(("/sitemap.xml", "усі", f"sitemap не читається: {e}"))
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for url in urls:
            for device, size in VIEWPORTS.items():
                for prob in dict.fromkeys(check_with_retry(check_page, browser, url, base, device, size)):
                    findings.append((url[len(base):] or "/", device, prob))
        ctx = browser.new_context()
        r = ctx.new_page().goto(base + "/tsiiei-storinky-nemaie-site-check/", timeout=45000)
        if r is None or r.status != 404:
            findings.append(("/(неіснуюча сторінка)", "усі", f"має відповідати 404, а відповідає {r.status if r else 'нічим'}"))
        browser.close()

    print(f"Перевірено сторінок: {len(urls)} × {len(VIEWPORTS)} пристрої, проблем: {len(findings)}")
    lines = [f"- `{u}` ({d}): {p}" for u, d, p in findings]
    print("\n".join(lines))
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
