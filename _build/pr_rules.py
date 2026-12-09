#!/usr/bin/env python3
"""Правила PR для шлюзу злиття: що в зміні потребує «так» Руслана. Простий код, без ШІ.

Запуск: python3 -I _build/pr_rules.py <base-sha> <head-sha> [--out reasons.md]
Друкує причини; код виходу 2 — потрібна мітка needs-ruslan, 0 — технічна правка.
Код 3 — PR змінює .github/workflows: GITHUB_TOKEN такий PR злити не може, зливають вручну.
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
# Автолічильники (TRADFI8-352): збірка сама оновлює текст у <span data-count="…">…</span> на головній.
# Якщо в захищеному файлі змінився лише такий текст — це технічна правка («так» Руслана 07.12.2026, TRADFI8-377).
COUNTER = re.compile(r'(<span data-count="[^"]+">)[^<]*(</span>)')
COUNTER_ONLY_OK = {"index.html"}
# Лише попередження, не блокує: ставки в статтях звичні, але варто глянути.
WARN = [(re.compile(r"\d+(?:[.,]\d+)?\s?%\s?річних"), "відсоткова ставка")]


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def counter_only(rng, path):
    """True, якщо у файлі змінено лише текст автолічильників data-count (рядки збігаються після їх маскування)."""
    diff = git("diff", "--unified=0", rng, "--", path).splitlines()
    rem = [COUNTER.sub(r"\1#\2", l[1:]) for l in diff if l.startswith("-") and not l.startswith("---")]
    add = [COUNTER.sub(r"\1#\2", l[1:]) for l in diff if l.startswith("+") and not l.startswith("+++")]
    return bool(rem or add) and rem == add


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
        if path in COUNTER_ONLY_OK and status.startswith("M") and counter_only(rng, path):
            warnings.append(f"`{path}`: змінено лише автолічильник статей (data-count) — технічна правка")
            continue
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
