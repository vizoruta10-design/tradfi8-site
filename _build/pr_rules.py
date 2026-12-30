#!/usr/bin/env python3
"""Правила PR для шлюзу злиття: що в зміні потребує «так» Руслана. Простий код, без ШІ.

Запуск: python3 -I _build/pr_rules.py <base-sha> <head-sha> [--out reasons.md]
Друкує причини; код виходу 2 — потрібна мітка needs-ruslan, 0 — технічна правка.
Код 3 — PR змінює .github/workflows: GITHUB_TOKEN такий PR злити не може, зливають вручну.
Зміна index.html лише між маркерами <!-- novyny:start --> і <!-- novyny:end --> (стрічка новин,
її генерує _build/news.py) — технічна правка: «так» Руслана 10.12.2026, задача TRADFI8-503.
Так само технічна — зміна лише тексту автолічильників <span data-count="…">…</span> (їх оновлює збірка,
TRADFI8-352): «так» Руслана 12.12.2026, задача TRADFI8-377. Обидва винятки можуть бути в одному PR.
Так само технічна — зміна лише смуги «Ринок сьогодні» між <!-- smuga:start --> і <!-- smuga:end --> (її генерує
_build/home.py з data/home.json разом із новинами): «так» Руслана 25.12.2026, задачі TRADFI8-1029/1030.
"""
import argparse
import re
import subprocess
import sys

# Шляхи (префікси), зміна яких — лише з «так» Руслана (AGENTS.md, розділ «Що лише з «так» Руслана»).
PROTECTED = {
    "index.html": "головна сторінка",
    "CNAME": "домен сайту",
    "pro-redaktsiiu/": "сторінка «Про редакцію»",
    "redaktsiina-polityka/": "редакційна політика",
    "kontakty/": "контакти",
    "AGENTS.md": "правила для агентів",
    "_build/pr_rules.py": "правила шлюзу",
    ".github/": "автоматизація GitHub",
}
WORDS = [
    (re.compile(r"\b(?:299|990)\s*(?:₴|грн)"), "ціна продукту TradFi8"),
    (re.compile(r"\$\s?300\b|\b300\s?\$"), "ціна продукту TradFi8"),
    (re.compile(r"Банк\w*\s+Львів", re.I), "Банк Львів"),
    (re.compile(r"Приват\s?Банк|monobank|Монобанк|Ощадбанк|Райффайзен|ПУМБ|Укргазбанк|Укрсиббанк|"
                r"Кредобанк|ОТП\s?Банк|Sense\s?Bank|А-Банк|Таскомбанк|Глобус|Універсал\s?Банк|Ідея\s?Банк|"
                r"Альянс\s?Банк|Кредит\s?Дніпро|Креді\s?Агріколь", re.I), "назва банку"),
]
# Лише попередження, не блокує: ставки в статтях звичні, але варто глянути.
# Стрічка новин на головній: зміна лише всередині цього блоку не потребує «так» (TRADFI8-503).
NEWS_FEED_RE = re.compile(r"(<!-- novyny:start -->).*?(<!-- novyny:end -->)", re.S)
# Автолічильники на головній: зміна лише тексту в <span data-count="…"> не потребує «так» (TRADFI8-377).
# Смуга «Ринок сьогодні» на головній: зміна лише всередині блоку не потребує «так» (TRADFI8-1030).
SMUGA_RE = re.compile(r"(<!-- smuga:start -->).*?(<!-- smuga:end -->)", re.S)
COUNTER_RE = re.compile(r'(<span data-count="[^"]+">)[^<]*(</span>)')
WARN = [(re.compile(r"\d+(?:[.,]\d+)?\s?%\s?річних"), "відсоткова ставка")]


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def show(sha, path):
    r = subprocess.run(["git", "show", f"{sha}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def news_feed_only(base, head, path="index.html"):
    """True, якщо файл відрізняється лише стрічкою новин, смугою «Ринок сьогодні» (між маркерами) і/або автолічильниками."""
    old, new = show(base, path), show(head, path)
    if old is None or new is None:
        return False
    # Маркери стрічки новин: або одна пара в обох версіях, або жодної (тоді виняток — лише автолічильники).
    n_old, n_new = len(NEWS_FEED_RE.findall(old)), len(NEWS_FEED_RE.findall(new))
    if n_old != n_new or n_old > 1:
        return False
    if len(SMUGA_RE.findall(old)) != len(SMUGA_RE.findall(new)) or len(SMUGA_RE.findall(new)) > 1:
        return False
    stub = lambda t: COUNTER_RE.sub(r"\1\2", SMUGA_RE.sub(r"\1\2", NEWS_FEED_RE.sub(r"\1\2", t)))
    return stub(old) == stub(new)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("head")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    rng = f"{a.base}...{a.head}"

    reasons, warnings = [], []
    workflows = False
    for line in git("diff", "--name-status", "--no-renames", rng).splitlines():
        status, path = line.split("\t", 1)
        if status.startswith("D"):
            reasons.append(f"видалено файл `{path}`")
        if path == "index.html" and not status.startswith("D") and news_feed_only(a.base, a.head):
            warnings.append("`index.html`: змінено лише стрічку новин, смугу «Ринок сьогодні» і/або автолічильник статей — технічна правка")
            continue  # лише автоматичні блоки головної (стрічка новин, лічильники) — технічна правка
        for prefix, what in PROTECTED.items():
            if path == prefix or (prefix.endswith("/") and path.startswith(prefix)):
                reasons.append(f"змінено {what} (`{path}`)")
        if path.startswith(".github/workflows/"):
            workflows = True

    added = [l[1:] for l in git("diff", "--unified=0", rng).splitlines() if l.startswith("+") and not l.startswith("+++")]
    for rx, what in WORDS:
        hits = sorted({m.group(0) for l in added for m in rx.finditer(l)})
        if hits:
            reasons.append(f"у доданому тексті {what}: {', '.join(hits[:5])}")
    for rx, what in WARN:
        hits = sorted({m.group(0) for l in added for m in rx.finditer(l)})
        if hits:
            warnings.append(f"{what}: {', '.join(hits[:5])} — перевірте джерело й дату")

    reasons = list(dict.fromkeys(reasons))
    out = []
    if reasons:
        out.append("Потрібне «так» Руслана (мітка `needs-ruslan`):")
        out += [f"- {r}" for r in reasons]
    else:
        out.append("Технічна правка: «так» Руслана не потрібне.")
    if warnings:
        out.append("\nДо уваги (не блокує):")
        out += [f"- {w}" for w in warnings]
    if workflows:
        out.append("\nPR змінює `.github/workflows/`: шлюз не може його злити (GITHUB_TOKEN не має права на workflow-файли). "
                   "Після «так» Руслана злити вручну.")
    text = "\n".join(out)
    print(text)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    if workflows:
        return 3
    return 2 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
