#!/usr/bin/env python3
"""Перевірки сайту TradFi8 без мережі й без ШІ. Запуск з кореня: python3 -I _build/check_site.py

Код виходу 1, якщо є хоча б одна помилка. Кожна помилка — один рядок «файл: що не так».
"""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://tradfi8.com.ua"
SKIP_DIRS = {".git", "_build", ".github", "node_modules", "__pycache__"}
DISCLAIMER = "не є фінансовою"
SECRET_PATTERNS = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"), "токен GitHub"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{40,}"), "токен GitHub"),
    (re.compile(r"sk-(?:ant-|proj-)?[A-Za-z0-9_-]{30,}"), "ключ API"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "ключ AWS"),
    (re.compile(r"AIza[0-9A-Za-z_-]{35}"), "ключ Google"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"), "токен Slack"),
    (re.compile(r"\b\d{9,10}:[A-Za-z0-9_-]{35}\b"), "токен Telegram-бота"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "приватний ключ"),
]
TEXT_EXT = {".html", ".css", ".js", ".json", ".xml", ".txt", ".md", ".py", ".yml", ".yaml", ".svg"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.title = ""
        self.in_title = False
        self.meta = {}
        self.canonical = None
        self.links = []
        self.ld = []
        self.in_ld = False
        self.ld_buf = ""
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key] = a.get("content", "")
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.in_ld, self.ld_buf = True, ""
        for attr in ("href", "src"):
            if a.get(attr) and tag in ("a", "link", "script", "img", "source"):
                self.links.append(a[attr])

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.in_ld:
            self.in_ld = False
            self.ld.append(self.ld_buf)

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_ld:
            self.ld_buf += data


def site_files():
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for f in files:
            yield os.path.join(d, f)


def url_of(path):
    rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    if rel == "index.html":
        return SITE + "/"
    if rel.endswith("/index.html"):
        return f"{SITE}/{rel[:-len('index.html')]}"
    return f"{SITE}/{rel}"


def target_exists(page_path, link):
    u = urlparse(link)
    if u.scheme in ("mailto", "tel", "javascript", "data") or link.startswith("#"):
        return True
    if u.scheme or link.startswith("//"):
        if u.netloc not in ("tradfi8.com.ua", "www.tradfi8.com.ua"):
            return True  # зовнішні посилання перевіряє Site check
    path = unquote(u.path)
    if not path:
        return True
    full = os.path.join(ROOT, path.lstrip("/")) if path.startswith("/") else os.path.join(os.path.dirname(page_path), path)
    full = os.path.normpath(full)
    return os.path.isfile(full) or os.path.isfile(os.path.join(full, "index.html"))


def main():
    errors = []
    pages = {}
    for path in site_files():
        rel = os.path.relpath(path, ROOT)
        ext = os.path.splitext(path)[1].lower()
        if ext in TEXT_EXT:
            text = open(path, encoding="utf-8", errors="replace").read()
            for rx, what in SECRET_PATTERNS:
                if rx.search(text):
                    errors.append(f"{rel}: схоже на {what} — ключі не можна класти в публічний репозиторій")
        if ext != ".html":
            continue
        p = Page()
        p.feed(open(path, encoding="utf-8").read())
        pages[path] = p
        is_404 = rel == "404.html"
        if p.lang != "uk":
            errors.append(f"{rel}: <html lang> має бути \"uk\", зараз {p.lang!r}")
        if not p.title.strip():
            errors.append(f"{rel}: немає <title>")
        if not is_404 and not p.meta.get("description", "").strip():
            errors.append(f"{rel}: немає meta description")
        if not is_404 and p.canonical != url_of(path):
            errors.append(f"{rel}: canonical {p.canonical!r}, очікується {url_of(path)!r}")
        if not is_404 and not p.meta.get("og:title"):
            errors.append(f"{rel}: немає og:title")
        if p.h1 != 1:
            errors.append(f"{rel}: має бути рівно один <h1>, зараз {p.h1}")
        for raw in p.ld:
            try:
                json.loads(raw)
            except ValueError as e:
                errors.append(f"{rel}: JSON-LD не читається ({e})")
        if rel.startswith("statti" + os.sep) and rel != os.path.join("statti", "index.html"):
            if DISCLAIMER not in open(path, encoding="utf-8").read():
                errors.append(f"{rel}: у статті немає дисклеймера «{DISCLAIMER} … порадою»")
        for link in p.links:
            if not target_exists(path, link):
                errors.append(f"{rel}: бите посилання {link}")

    sm_path = os.path.join(ROOT, "sitemap.xml")
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text.strip() for e in ET.parse(sm_path).getroot().findall("s:url/s:loc", ns)]
    if len(locs) != len(set(locs)):
        errors.append("sitemap.xml: є повтори адрес")
    page_urls = {url_of(p) for p in pages if os.path.relpath(p, ROOT) != "404.html"}
    for loc in locs:
        if loc not in page_urls:
            errors.append(f"sitemap.xml: {loc} — такої сторінки немає")
    for u in sorted(page_urls - set(locs)):
        errors.append(f"sitemap.xml: сторінки {u} немає в sitemap")

    for e in errors:
        print("ПОМИЛКА", e)
    print(f"Перевірено {len(pages)} сторінок, адрес у sitemap {len(locs)}: помилок {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
