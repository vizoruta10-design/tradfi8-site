"""Рубрика «Новини» TradFi8 (TRADFI8-112): /novyny/ і /novyny/<slug>/.

Формат новини: 100–200 слів, «що сталося → що це означає для вас», посилання на першоджерело.
Перед публікацією — чекліст tradfi8-perevirka (мова, факти й цифри, без інвестиційних порад).
Щоб додати новину — допишіть об'єкт у _build/news_data/РРРР-ММ.json (місяць дати новини)
і запустіть _build/build_articles.py. Необов'язкове поле time «ГГ:ХХ» упорядковує новини одного дня.
"""
import json
import os
import re
import zlib
from datetime import datetime
from zoneinfo import ZoneInfo

UPDATED = "2026-11-28"

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "news_data")
INDEX_LIMIT = 60  # скільки новин показує /novyny/; решта — в архіві за місяцями
HOME_LIMIT = 10  # стрічка «Новини» на головній (TRADFI8-434, колонка порталу TRADFI8-1030): 10 найсвіжіших із часом публікації
MONTHS_GEN = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня",
              "вересня", "жовтня", "листопада", "грудня"]
MONTHS = ["Січень", "Лютий", "Березень", "Квітень", "Травень", "Червень", "Липень", "Серпень",
          "Вересень", "Жовтень", "Листопад", "Грудень"]
REQUIRED = ("slug", "tag", "title", "desc", "date", "what", "means", "sources", "read")


def load_news():
    """Новини — у _build/news_data/РРРР-ММ.json (за місяцем дати новини); кожна — об'єкт з полями REQUIRED."""
    out, seen = [], set()
    for fn in sorted(os.listdir(DATA_DIR)):
        if not fn.endswith(".json"):
            continue
        for n in json.load(open(os.path.join(DATA_DIR, fn), encoding="utf-8")):
            miss = [k for k in REQUIRED if not n.get(k)]
            if miss:
                raise SystemExit(f"news_data/{fn}: у новини {n.get('slug')!r} бракує полів {miss}")
            if n["slug"] in seen:
                raise SystemExit(f"news_data/{fn}: slug {n['slug']!r} повторюється")
            if n["date"][:7] != fn[:7]:
                raise SystemExit(f"news_data/{fn}: новина {n['slug']!r} має дату {n['date']} — не той місяць")
            seen.add(n["slug"])
            out.append(n)
    out.sort(key=lambda n: (n["date"], n.get("time", ""), n["slug"]), reverse=True)
    return out


NEWS = load_news()


def months():
    """[(«РРРР-ММ», [новини])] від нового до старого."""
    res = {}
    for n in NEWS:
        res.setdefault(n["date"][:7], []).append(n)
    return sorted(res.items(), reverse=True)


def month_name(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


DISC = ("Новина має інформаційний і освітній характер і не є фінансовою чи інвестиційною порадою. "
        "Цифри — за даними першоджерел на дату публікації; перевіряйте актуальні умови перед рішенням.")


def when(B, n):
    """«08.12.2026, 12:00» — дата й час публікації (час необов'язковий)."""
    return B.fmt_date(n["date"]) + (f", {n['time']}" if n.get("time") else "")


def iso(n):
    """datePublished для розмітки: з часом і київським поясом, якщо час відомий."""
    if not n.get("time"):
        return n["date"]
    dt = datetime.fromisoformat(f"{n['date']}T{n['time']}").replace(tzinfo=ZoneInfo("Europe/Kyiv"))
    return dt.isoformat()


def _url(B, n=None):
    return f"{B.SITE}/novyny/{n['slug']}/" if n else f"{B.SITE}/novyny/"


# «Читайте також» (беклог п. 26, PDCA трафіку): 3 статті за темою новини внизу кожної новини.
# Рубрика новини → рубрики статей; статті, на які новина вже посилається в «Детальніше», не дублюємо.
TAG_TO_ARTICLE_TAGS = {
    "Бюджет": ("Бюджет", "Заощадження"),
    "Пенсії": ("Заощадження", "Бюджет"),
    "Світ": ("Економіка", "Інвестиції"),
    "Курс": ("Економіка", "Депозити"),
    "Податки": ("Інвестиції", "Депозити"),
    "НБУ": ("Економіка", "Депозити", "Облігації"),
    "Інфляція": ("Економіка", "Заощадження", "Облігації"),
    "Крипто": ("Крипто", "Безпека"),
    "ОВДП": ("Облігації",),
    "Депозити": ("Депозити", "Банки"),
}
RELATED_LIMIT = 3


def related_articles(B, n):
    """3 статті за темою: спершу відповідні рубрики, потім найновіші; вибір стабільний для кожної новини,
    але різний для різних новин (зсув за crc32 slug), щоб трафік ішов на різні статті."""
    linked = {h.rstrip("/").split("/")[-1] for h, _ in n["read"] if h.startswith("/statti/")}
    pool = sorted((a for a in B.ARTICLES if a["slug"] not in linked), key=lambda a: a["date"], reverse=True)
    tags = TAG_TO_ARTICLE_TAGS.get(n["tag"], ())
    same = [a for a in pool if a["tag"] in tags]
    if same:
        k = zlib.crc32(n["slug"].encode()) % len(same)
        same = same[k:] + same[:k]
    out = []
    for a in same + pool:
        if a not in out:
            out.append(a)
    return out[:RELATED_LIMIT]


# Заклик після кожної новини (TRADFI8-1086): посилання веде через /telegram/?from=novyny (route_tg у B.write).
NEWS_TG_CTA = ('<p class="tgcta">📰 <b>Головне за день — щоранку о 07:00 у Telegram:</b> курс НБУ, біткоїн, '
               'головна подія дня за 1 хвилину. Безкоштовно, без спаму.<br>'
               '<a class="btn" href="https://t.me/tradfi8" rel="noopener">Читати в Telegram</a></p>')


def build_item(B, n, others):
    url = _url(B, n)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "NewsArticle", "headline": n["title"], "description": n["desc"], "inLanguage": "uk",
         "datePublished": iso(n), "dateModified": n.get("updated", iso(n)), "mainEntityOfPage": url,
         "image": f"{B.SITE}/og-image.png",
         "author": {"@type": "Organization", "name": "Редакція TradFi8", "url": B.SITE + "/pro-redaktsiiu/"},
         "publisher": {"@type": "Organization", "name": "TradFi8",
                       "logo": {"@type": "ImageObject", "url": f"{B.SITE}/apple-touch-icon.png"}},
         "isBasedOn": [u for _, u in n["sources"]]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Головна", "item": B.SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Новини", "item": _url(B)},
            {"@type": "ListItem", "position": 3, "name": n["title"], "item": url}]}]}
    src = " · ".join(f'<a href="{u}" rel="noopener">{B.esc(t)}</a>' for t, u in n["sources"])
    read = " · ".join(f'<a href="{h}">{B.esc(t)}</a>' for h, t in n["read"])
    cards = "".join(
        f'<a class="card" href="/novyny/{o["slug"]}/"><span class="tag">{B.esc(o["tag"])} · {when(B, o)}</span>'
        f'<h3>{B.esc(o["title"])}</h3><p>{B.esc(o["desc"])}</p></a>' for o in others)
    also = "".join(B.card(a) for a in related_articles(B, n))
    out = B.head(f"{n['title']} — Новини TradFi8", n["desc"], url, ld)
    out += f"""<main>
<div class="wrap">
  <div class="crumbs"><a href="/">Головна</a> › <a href="/novyny/">Новини</a> › {B.esc(n['tag'])}</div>
  <header class="art">
    <span class="tag">{B.esc(n['tag'])}</span>
    <h1>{B.esc(n['title'])}</h1>
    <p class="lead">{B.esc(n['desc'])}</p>
    <p class="meta">Новина · <time datetime="{iso(n)}">{when(B, n)}</time></p>
  </header>
  <article class="body">
<h2>Що сталося</h2>
{n['what'].strip()}
<h2>Що це означає для вас</h2>
{n['means'].strip()}
<p class="more"><strong>Першоджерело:</strong> {src}</p>
<p class="more"><strong>Детальніше:</strong> {read}</p>
  </article>
  {B.BYLINE}
  {NEWS_TG_CTA}
  <div class="cta"><a class="btn light" href="/novyny/">Усі новини</a></div>
  <p class="disc">{DISC}</p>
</div>
<section class="more"><h2>Читайте також</h2><div class="cards">
{also}
</div></section>
<section class="more"><h2>Інші новини</h2><div class="cards">
{cards}
</div></section>
</main>
{B.FOOTER}
</body>
</html>
"""
    B.write(f"novyny/{n['slug']}", out)


def _cards(B, items):
    return "\n".join(
        f'<a class="card" data-tag="{B.esc(n["tag"])}" href="/novyny/{n["slug"]}/"><span class="tag">{B.esc(n["tag"])} · {when(B, n)}</span>'
        f'<h2 class="ct">{B.esc(n["title"])}</h2><p>{B.esc(n["desc"])}</p></a>' for n in items)


def _archive_links(current=""):
    links = [f'<a href="/novyny/arkhiv/{ym}/">{month_name(ym)}</a>' if ym != current else f"<strong>{month_name(ym)}</strong>"
             for ym, _ in months()]
    return '<p class="more"><strong>Архів:</strong> ' + " · ".join(links) + "</p>"


def _list_page(B, path, url, title, h1, lead, crumbs, items, archive):
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": url,
          "inLanguage": "uk", "dateModified": max(n.get("updated", n["date"]) for n in items),
          "hasPart": [{"@type": "NewsArticle", "headline": n["title"], "url": _url(B, n), "datePublished": iso(n),
                       "dateModified": n.get("updated", iso(n))} for n in items]}
    desc = ("Фінансові новини України простими словами: НБУ, інфляція, ОВДП, депозити, податки — "
            "що сталося і що це означає для вас.")
    out = B.head(f"{title} — TradFi8", desc, url, ld, "website")
    tags = []
    for n in items:
        if n["tag"] not in tags:
            tags.append(n["tag"])
    out += f"""<main>
<div class="wrap">
  <div class="crumbs">{crumbs}</div>
  <header class="art"><h1>{h1}</h1><p class="lead">{lead}</p></header>
  {B.chips(tags)}
  <div class="list">
{_cards(B, items)}
  <p id="empty" class="emptymsg" hidden>Новин за цією темою поки немає.</p>
  </div>
  {archive}
  <p class="disc">{DISC}</p>
</div>
</main>
{B.FOOTER}
{B.FILTER_JS}
</body>
</html>
"""
    B.write(path, out)


def build_index(B):
    _list_page(B, "novyny", _url(B), "Новини", "Новини.",
               "Що сталося з грошима в Україні — і що це означає для вас. Коротко, з посиланням на першоджерело. "
               "Нові новини щодня.",
               '<a href="/">Головна</a> › Новини', NEWS[:INDEX_LIMIT], _archive_links())
    for ym, items in months():
        _list_page(B, f"novyny/arkhiv/{ym}", f"{B.SITE}/novyny/arkhiv/{ym}/", f"Новини: {month_name(ym).lower()}",
                   f"Новини: {month_name(ym).lower()}.", f"Усі новини TradFi8 за {month_name(ym).lower()} ({len(items)}).",
                   f'<a href="/">Головна</a> › <a href="/novyny/">Новини</a> › {month_name(ym)}', items,
                   _archive_links(ym))


HOME_RE = re.compile(r"(<!-- novyny:start -->).*?(<!-- novyny:end -->)", re.S)


def home_feed(B):
    """Стрічка для головної: HOME_LIMIT останніх новин, згруповані за днями, з часом публікації (як на minfin.com.ua)."""
    rows, day = [], None
    for n in NEWS[:HOME_LIMIT]:
        if n["date"] != day:
            day = n["date"]
            y, m, d = day.split("-")
            rows.append(f'<li class="nf-day"><time datetime="{day}">{int(d)} {MONTHS_GEN[int(m) - 1]} {y}</time></li>')
        rows.append(f'<li><time class="nf-t" datetime="{iso(n)}">{n.get("time", "")}</time>'
                    f'<a href="/novyny/{n["slug"]}/"><span class="nf-tag">{B.esc(n["tag"])}</span> {B.esc(n["title"])}</a></li>')
    return "<ul class=\"nf\">\n" + "\n".join(rows) + "\n</ul>"


def build_home(B):
    """Підставляє стрічку новин у index.html між маркерами (TRADFI8-434)."""
    path = os.path.join(B.ROOT, "index.html")
    html = open(path, encoding="utf-8").read()
    new, k = HOME_RE.subn(lambda m: m.group(1) + "\n" + home_feed(B) + "\n" + m.group(2), html)
    if k != 1:
        raise SystemExit(f"index.html: має бути рівно одна пара маркерів <!-- novyny:start/end -->, зараз {k}")
    if new != html:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)


def build_all(B):
    build_home(B)
    for i, n in enumerate(NEWS):
        near = NEWS[max(0, i - 2):i] + NEWS[i + 1:i + 4]  # сусідні за датою: 2 новіші й до 3 старіших
        build_item(B, n, near[:3])
    build_index(B)


def sitemap_urls(B):
    last = max(n.get("updated", n["date"]) for n in NEWS)
    urls = [(_url(B), "0.8", "daily", last)]
    urls += [(f"{B.SITE}/novyny/arkhiv/{ym}/", "0.4", "weekly", max(n["date"] for n in items)) for ym, items in months()]
    urls += [(_url(B, n), "0.6", "monthly", n.get("updated", n["date"])) for n in NEWS]
    return urls
