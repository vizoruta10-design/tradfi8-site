#!/usr/bin/env python3
"""Перевірки сайту TradFi8 без мережі й без ШІ. Запуск з кореня: python3 -I _build/check_site.py

Код виходу 1, якщо є хоча б одна помилка. Кожна помилка — один рядок «файл: що не так».
"""
import datetime
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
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
# Вимоги до статей /statti/<slug>/ (AGENTS.md, «Правила змін»). Слова рахуються в <article class="body">
# цим скриптом: ≈700 слів за лічильником генератора дає тут ≥650, тому поріг 650.
MIN_WORDS = 650
MIN_INTERNAL_LINKS = 3
# Борг: статті, створені до цих правил (25–28.11.2026). Для них правило не блокує CI, але й погіршити
# не можна: слова й посилання не менші за записані, FAQ не зникає. Коли статтю доведено до вимог —
# приберіть її звідси (скрипт підкаже рядком «БОРГ ЗАКРИТО»). Нових статей сюди не додавати.
DEBT = {
}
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
        self.body_depth = 0  # усередині <article class="body">
        self.in_script = False
        self.body_words = 0
        self.body_links = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "article":
            if self.body_depth or "body" in (a.get("class") or "").split():
                self.body_depth += 1
        elif tag in ("script", "style"):
            self.in_script = True
        elif tag == "a" and self.body_depth:
            href = a.get("href") or ""
            u = urlparse(href)
            if (not u.scheme and not href.startswith(("#", "//", "mailto:", "tel:"))) or \
                    u.netloc in ("tradfi8.com.ua", "www.tradfi8.com.ua"):
                self.body_links.add(u.path.rstrip("/") or "/")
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
        if tag == "article" and self.body_depth:
            self.body_depth -= 1
        elif tag in ("script", "style"):
            self.in_script = False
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
        elif self.body_depth and not self.in_script:
            self.body_words += len(re.findall(r"[\w’'-]+", data))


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


def ld_items(o):
    """Усі об'єкти з @type у JSON-LD (з урахуванням @graph і вкладених)."""
    if isinstance(o, dict):
        if "@type" in o:
            yield o
        for v in o.values():
            yield from ld_items(v)
    elif isinstance(o, list):
        for v in o:
            yield from ld_items(v)


def parse_date(value):
    try:
        return datetime.date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def check_dates(rel, p, html, errors, visible):
    """dateModified є, валідна, не раніше datePublished і не в майбутньому; за потреби — видима «оновлено …»."""
    items = []
    for raw in p.ld:
        try:
            items += [i for i in ld_items(json.loads(raw)) if i.get("@type") in ("Article", "NewsArticle", "BlogPosting")]
        except ValueError:
            pass  # помилку JSON-LD уже записано вище
    if not items:
        errors.append(f"{rel}: немає JSON-LD Article/NewsArticle")
        return
    a = items[0]
    dp, dm = parse_date(a.get("datePublished", "")), parse_date(a.get("dateModified", ""))
    if not dp:
        errors.append(f"{rel}: datePublished відсутня або не у форматі РРРР-ММ-ДД")
    if not dm:
        errors.append(f"{rel}: dateModified відсутня або не у форматі РРРР-ММ-ДД")
        return
    if dp and dm < dp:
        errors.append(f"{rel}: dateModified {dm} раніше за datePublished {dp}")
    if dm > datetime.date.today() + datetime.timedelta(days=1):  # +1 день: CI в UTC, сайт за Києвом
        errors.append(f"{rel}: dateModified {dm} у майбутньому")
    if visible:
        shown = re.search(r"оновлено\s+(\d{2})\.(\d{2})\.(\d{4})", html, re.I)
        if not shown:
            errors.append(f"{rel}: у статті не видно дати «оновлено ДД.ММ.РРРР»")
        elif datetime.date(int(shown[3]), int(shown[2]), int(shown[1])) != dm:
            errors.append(f"{rel}: видима дата «оновлено {shown[1]}.{shown[2]}.{shown[3]}» не збігається з dateModified {dm}")


def check_article(rel, slug, p, errors, debt_notes):
    """Довжина, внутрішні посилання, FAQ-розмітка. Статті з DEBT не блокують, але не можуть погіршитись."""
    types = {i.get("@type") for raw in p.ld for i in _safe_items(raw)}
    got = {"words": p.body_words, "links": len(p.body_links), "faq": "FAQPage" in types}
    need = {"words": MIN_WORDS, "links": MIN_INTERNAL_LINKS, "faq": True}
    what = {"words": "слів у тексті", "links": "внутрішніх посилань у тексті", "faq": "FAQ-розмітка (FAQPage)"}
    debt = DEBT.get(slug, {})
    show = lambda key, v: ("є" if v else "немає") if key == "faq" else v  # noqa: E731
    for key in need:
        ok = got[key] >= need[key]
        if ok:
            if key in debt:
                debt_notes.append(f"БОРГ ЗАКРИТО {rel}: {what[key]} — {show(key, got[key])}; приберіть «{key}» для «{slug}» з DEBT")
            continue
        if key not in debt:
            errors.append(f"{rel}: {what[key]} — {show(key, got[key])}, потрібно {'є' if key == 'faq' else f'щонайменше {need[key]}'}")
        elif got[key] < debt[key]:
            errors.append(f"{rel}: погіршилось — {what[key]} {got[key]}, було {debt[key]} (борг не можна збільшувати)")
        else:
            debt_notes.append(f"БОРГ {rel}: {what[key]} — {show(key, got[key])}, потрібно {show(key, need[key])}")


# Округлення курсів у новинах (ретро 13.12.2026): у PR #102 курс 49,1597 грн подали як «49,15» замість 49,16.
# Число з 3–4 знаками після коми (курс НБУ, ціна) в одній новині має округлюватись до копійок за правилом
# «5 і більше — вгору». Помилка, якщо в тексті новини є відкинуте значення (49,15), немає правильного (49,16)
# і відкинуте не є правильним округленням іншого числа тієї самої новини (напр. курсу попереднього дня).
NEWS_NUM = re.compile(r"(?<![\d,])(\d{1,3}(?:[ \u00a0]\d{3})+|\d+),(\d{3,4})(?!\d)")
NEWS_FIELDS = ("title", "desc", "what", "means")


def _has_num(text, value):
    return re.search(r"(?<![\d,])" + re.escape(value) + r"(?!\d)", text) is not None


def check_news_rounding(errors, data_dir=None):
    data_dir = data_dir or os.path.join(ROOT, "_build", "news_data")
    for path in sorted(glob.glob(os.path.join(data_dir, "*.json"))):
        rel = os.path.relpath(path, ROOT)
        try:
            items = json.load(open(path, encoding="utf-8"))
        except ValueError as e:
            errors.append(f"{rel}: JSON не читається ({e})")
            continue
        for it in items:
            text = re.sub(r"<[^>]+>", " ", " ".join(str(it.get(k, "")) for k in NEWS_FIELDS))
            pairs = []
            for m in NEWS_NUM.finditer(text):
                d = Decimal(re.sub(r"[ \u00a0]", "", m.group(1)) + "." + m.group(2))
                good = str(d.quantize(Decimal("0.01"), ROUND_HALF_UP)).replace(".", ",")
                cut = str(d.quantize(Decimal("0.01"), ROUND_DOWN)).replace(".", ",")
                pairs.append((m.group(0), good, cut))
            goods = {g for _, g, _ in pairs}
            for raw, good, cut in pairs:
                if good != cut and cut not in goods and _has_num(text, cut) and not _has_num(text, good):
                    errors.append(f"{rel}: новина «{it.get('slug', '?')}» — {raw} округлено як {cut}, "
                                  f"має бути {good} (до копійок: 5 і більше — вгору)")


def check_depozyty(errors):
    """data/depozyty.json (TRADFI8-1033): формат і межі ставок — щоб ручна щотижнева правка не зламала таблицю."""
    if not os.path.exists(os.path.join(ROOT, "data", "depozyty.json")):
        return
    sys.path.insert(0, os.path.join(ROOT, "_build"))
    import depozyty_data
    try:
        D = depozyty_data.load()
    except ValueError as e:
        errors.append(f"data/depozyty.json: JSON не читається ({e})")
        return
    errors.extend(f"data/depozyty.json: {e}" for e in depozyty_data.validate(D))


def _safe_items(raw):
    try:
        return list(ld_items(json.loads(raw)))
    except ValueError:
        return []


def main():
    errors = []
    debt_notes = []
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
            html = open(path, encoding="utf-8").read()
            if DISCLAIMER not in html:
                errors.append(f"{rel}: у статті немає дисклеймера «{DISCLAIMER} … порадою»")
            check_dates(rel, p, html, errors, visible=True)
            n = html.count('class="tgcta"')
            if n != 1:
                errors.append(f"{rel}: блок «Telegram TradFi8» (tgcta) має бути рівно один, зараз {n}")
            check_article(rel, os.path.basename(os.path.dirname(path)), p, errors, debt_notes)
        if rel.startswith("kalkulyatory" + os.sep) and rel != os.path.join("kalkulyatory", "index.html"):
            html = open(path, encoding="utf-8").read()
            n = html.count('class="tgcta"')
            # Службовий переходник (noindex, /kalkulyatory/konverter-valiut/) — не калькулятор, блоку не потребує.
            if n != 1 and 'name="robots" content="noindex' not in html:
                errors.append(f"{rel}: блок «Telegram TradFi8» (tgcta) має бути рівно один, зараз {n}")
        if rel.startswith("novyny" + os.sep) and rel != os.path.join("novyny", "index.html"):
            check_dates(rel, p, "", errors, visible=False)
        for link in p.links:
            if not target_exists(path, link):
                errors.append(f"{rel}: бите посилання {link}")

    sm_path = os.path.join(ROOT, "sitemap.xml")
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text.strip() for e in ET.parse(sm_path).getroot().findall("s:url/s:loc", ns)]
    if len(locs) != len(set(locs)):
        errors.append("sitemap.xml: є повтори адрес")
    # Службові сторінки з noindex (переходник /telegram/, TRADFI8-1086) у sitemap не потрапляють.
    page_urls = {url_of(p) for p in pages if os.path.relpath(p, ROOT) != "404.html"
                 and 'name="robots" content="noindex' not in open(p, encoding="utf-8").read()}
    for loc in locs:
        if loc not in page_urls:
            errors.append(f"sitemap.xml: {loc} — такої сторінки немає")
    for u in sorted(page_urls - set(locs)):
        errors.append(f"sitemap.xml: сторінки {u} немає в sitemap")

    # Лічильник статей на головній = кількість статей /statti/<slug>/ (TRADFI8-352: було «12 статей» при 20+).
    n_art = sum(os.path.isfile(os.path.join(ROOT, "statti", d, "index.html"))
                for d in os.listdir(os.path.join(ROOT, "statti")))
    home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    m = re.findall(r'<span data-count="statti">(\d+) ', home)
    if len(m) != 1:
        errors.append(f'index.html: має бути рівно один лічильник <span data-count="statti">, зараз {len(m)}')
    elif int(m[0]) != n_art:
        errors.append(f"index.html: на головній «{m[0]} статей», а статей {n_art} — перезберіть build_articles.py")

    # Смуга «Ринок сьогодні» (TRADFI8-1030): одна, з датою оновлення, джерелом і дисклеймером.
    sm = re.findall(r"<!-- smuga:start -->(.*?)<!-- smuga:end -->", home, re.S)
    if len(sm) != 1:
        errors.append(f"index.html: має бути рівно одна смуга <!-- smuga:start/end -->, зараз {len(sm)}")
    elif not all(x in sm[0] for x in ("<time datetime=", "bank.gov.ua", "Не є фінансовою порадою")):
        errors.append("index.html: у смузі «Ринок сьогодні» бракує дати оновлення, джерела НБУ чи «Не є фінансовою порадою»")

    check_news_rounding(errors)
    check_depozyty(errors)

    # Калькулятори ОВДП, іпотеки й конвертер (TRADFI8-1032): формули й приклади на сторінках.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import test_kalk
    test_kalk.run(errors)

    for slug in DEBT:
        if not os.path.isfile(os.path.join(ROOT, "statti", slug, "index.html")):
            errors.append(f"_build/check_site.py: у DEBT є «{slug}», але такої статті немає — приберіть рядок")

    for n in sorted(debt_notes):
        print(n)
    for e in errors:
        print("ПОМИЛКА", e)
    print(f"Перевірено {len(pages)} сторінок, адрес у sitemap {len(locs)}: помилок {len(errors)}, "
          f"записів боргу {sum(n.startswith('БОРГ ') and not n.startswith('БОРГ ЗАКРИТО') for n in debt_notes)}, "
          f"закрито {sum(n.startswith('БОРГ ЗАКРИТО') for n in debt_notes)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
