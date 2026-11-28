"""Рубрика «Новини» TradFi8 (TRADFI8-112): /novyny/ і /novyny/<slug>/.

Формат новини: 100–200 слів, «що сталося → що це означає для вас», посилання на першоджерело.
Перед публікацією — чекліст tradfi8-perevirka (мова, факти й цифри, без інвестиційних порад).
Щоб додати новину — допишіть словник на ПОЧАТОК списку NEWS і запустіть _build/build_articles.py.
"""
import json  # noqa: F401  (json потрібен через B.head)

UPDATED = "2026-11-28"

NEWS = [
    {
        "slug": "ovdp-17-lystopada-2026",
        "tag": "ОВДП",
        "title": "ОВДП 17 листопада: до 16,27% річних у гривні",
        "desc": "Мінфін залучив на аукціоні 11,05 млрд грн в еквіваленті. Що це означає для тих, хто купує держоблігації.",
        "date": "2026-11-18",
        "what": """
<p>17 листопада Міністерство фінансів провело черговий аукціон ОВДП і залучило до бюджету 11,05 млрд грн в еквіваленті. Середньозважена дохідність гривневих облігацій строком 1,2 року становила <span class="num">15,07%</span> річних, строком 2,3 року — <span class="num">16,27%</span>. Також Мінфін продав облігації в євро строком 1,5 року під <span class="num">3,05%</span> річних і залучив 157 млн євро. Аукціони відбуваються щовівторка.</p>""",
        "means": """
<ul>
<li>Це дохідність первинного аукціону. Купуючи ОВДП через банк чи брокера, ви отримаєте трохи менше: посередник бере свою маржу або комісію.</li>
<li>Дохід фізичних осіб від ОВДП не оподатковується ПДФО і військовим збором — на відміну від депозиту, з якого утримують 18% + 5%.</li>
<li>Порівнюйте пропозиції за чистою дохідністю після податків і комісій, а також за строком: гроші в облігаціях «заморожені» до погашення або продаються з дисконтом.</li>
</ul>""",
        "sources": [("Мінфін — результати аукціонів ОВДП", "https://mof.gov.ua/uk/")],
        "read": [("/statti/yak-kupyty-ovdp/", "Як купити ОВДП"), ("/statti/depozyt-chy-ovdp/", "Депозит чи ОВДП")],
    },
    {
        "slug": "infliatsiia-zhovten-2026",
        "tag": "Інфляція",
        "title": "Інфляція в жовтні прискорилася до 11%",
        "desc": "Держстат: за рік ціни зросли на 11,0%, за місяць — на 1,8%. Пальне подорожчало на 53,9% за рік.",
        "date": "2026-11-10",
        "what": """
<p>За даними Держстату, у жовтні 2026 року річна інфляція прискорилася до <span class="num">11,0%</span> (у вересні — 10,0%). За місяць споживчі ціни зросли на 1,8%. Продукти й безалкогольні напої подорожчали за рік на 9,3%, пальне й мастила — на 53,9%. Базова інфляція, яка не враховує найбільш мінливих цін, зросла до 9,7% у річному вимірі. Національний банк наприкінці жовтня підвищив прогноз інфляції на 2026 рік до 12,5%.</p>""",
        "means": """
<ul>
<li>Гроші «під матрацом» за рік втратили близько десятої частини купівельної спроможності.</li>
<li>Оцінюйте депозит за <strong>реальною</strong> дохідністю: ставка мінус податки (23%) мінус інфляція. Наприклад, 14% річних після податків — це приблизно 10,8%, що вже нижче за поточну інфляцію.</li>
<li>Перегляньте бюджет: якщо зросли витрати на пальне чи продукти, збільште й суму фінансової подушки.</li>
</ul>""",
        "sources": [("Держстат — індекси споживчих цін", "https://www.ukrstat.gov.ua/")],
        "read": [("/statti/infliatsiia/", "Інфляція простими словами"), ("/kalkulyatory/depozyt/", "Калькулятор депозиту")],
    },
    {
        "slug": "oblikova-stavka-16-5-do-17-grudnia",
        "tag": "НБУ",
        "title": "Облікова ставка 16,5%: наступне рішення НБУ — 17 грудня",
        "desc": "З 30 жовтня облікова ставка — 16,5%. Що це означає для депозитів і кредитів до наступного засідання.",
        "date": "2026-11-28",
        "what": """
<p>29 жовтня Національний банк утретє поспіль у 2026 році підвищив облікову ставку — з 16% до <span class="num">16,5%</span>; нове значення діє з 30 жовтня. Причини, які назвав регулятор, — посилення цінового тиску та погіршення інфляційних очікувань. За базовим прогнозом НБУ, ставка може залишатися на рівні 16,5% до II кварталу 2027 року. Наступне засідання правління з монетарної політики заплановане на <strong>17 грудня 2026 року</strong>.</p>""",
        "means": """
<ul>
<li><strong>Депозити:</strong> банки зазвичай не поспішають знижувати ставки, поки облікова висока. Якщо відкриваєте вклад, зверніть увагу на строк і можливість дострокового розірвання.</li>
<li><strong>Кредити:</strong> кредити з плаваючою ставкою можуть подорожчати. Перевірте, чи прив'язана ставка вашого кредиту до облікової чи UIRD.</li>
<li>Прогноз НБУ — не обіцянка: його переглядають на кожному засіданні.</li>
</ul>""",
        "sources": [("НБУ — облікова ставка", "https://bank.gov.ua/ua/monetary")],
        "read": [("/statti/oblikova-stavka/", "Облікова ставка НБУ"), ("/kalkulyatory/kredyt/", "Калькулятор кредиту")],
    },
]

NEWS.sort(key=lambda n: n["date"], reverse=True)

DISC = ("Новина має інформаційний і освітній характер і не є фінансовою чи інвестиційною порадою. "
        "Цифри — за даними першоджерел на дату публікації; перевіряйте актуальні умови перед рішенням.")


def _url(B, n=None):
    return f"{B.SITE}/novyny/{n['slug']}/" if n else f"{B.SITE}/novyny/"


def build_item(B, n, others):
    url = _url(B, n)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "NewsArticle", "headline": n["title"], "description": n["desc"], "inLanguage": "uk",
         "datePublished": n["date"], "dateModified": n.get("updated", n["date"]), "mainEntityOfPage": url,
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
        f'<a class="card" href="/novyny/{o["slug"]}/"><span class="tag">{B.esc(o["tag"])} · {B.fmt_date(o["date"])}</span>'
        f'<h3>{B.esc(o["title"])}</h3><p>{B.esc(o["desc"])}</p></a>' for o in others)
    out = B.head(f"{n['title']} — Новини TradFi8", n["desc"], url, ld)
    out += f"""<main>
<div class="wrap">
  <div class="crumbs"><a href="/">Головна</a> › <a href="/novyny/">Новини</a> › {B.esc(n['tag'])}</div>
  <header class="art">
    <span class="tag">{B.esc(n['tag'])}</span>
    <h1>{B.esc(n['title'])}</h1>
    <p class="lead">{B.esc(n['desc'])}</p>
    <p class="meta">Новина · {B.fmt_date(n['date'])}</p>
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
  <div class="cta"><a class="btn" href="/novyny/">Усі новини</a><a class="btn light" href="https://t.me/tradfi8" rel="noopener">Новини в Telegram</a></div>
  <p class="disc">{DISC}</p>
</div>
<section class="more"><h2>Інші новини</h2><div class="cards">
{cards}
</div></section>
</main>
{B.FOOTER}
</body>
</html>
"""
    B.write(f"novyny/{n['slug']}", out)


def build_index(B):
    url = _url(B)
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Новини TradFi8", "url": url,
          "inLanguage": "uk",
          "hasPart": [{"@type": "NewsArticle", "headline": n["title"], "url": _url(B, n), "datePublished": n["date"]}
                      for n in NEWS]}
    desc = "Фінансові новини України простими словами: НБУ, інфляція, ОВДП, депозити, податки — що сталося і що це означає для вас."
    out = B.head("Новини — TradFi8", desc, url, ld, "website")
    tags = []
    for n in NEWS:
        if n["tag"] not in tags:
            tags.append(n["tag"])
    items = "\n".join(
        f'<a class="card" data-tag="{B.esc(n["tag"])}" href="/novyny/{n["slug"]}/"><span class="tag">{B.esc(n["tag"])} · {B.fmt_date(n["date"])}</span>'
        f'<h2 class="ct">{B.esc(n["title"])}</h2><p>{B.esc(n["desc"])}</p></a>' for n in NEWS)
    out += f"""<main>
<div class="wrap">
  <div class="crumbs"><a href="/">Головна</a> › Новини</div>
  <header class="art"><h1>Новини.</h1><p class="lead">Що сталося з грошима в Україні — і що це означає для вас. Коротко, з посиланням на першоджерело. 3–5 новин щотижня.</p></header>
  {B.chips(tags)}
  <div class="list">
{items}
  <p id="empty" class="emptymsg" hidden>Новин за цією темою поки немає.</p>
  </div>
  <p class="disc">{DISC}</p>
</div>
</main>
{B.FOOTER}
{B.FILTER_JS}
</body>
</html>
"""
    B.write("novyny", out)


def build_all(B):
    for i, n in enumerate(NEWS):
        others = [o for o in NEWS if o is not n][:3]
        build_item(B, n, others)
    build_index(B)


def sitemap_urls(B):
    last = max(n.get("updated", n["date"]) for n in NEWS)
    urls = [(_url(B), "0.8", "daily", last)]
    urls += [(_url(B, n), "0.6", "monthly", n.get("updated", n["date"])) for n in NEWS]
    return urls
