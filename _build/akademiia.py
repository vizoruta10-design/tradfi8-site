"""Академія TradFi8 (TRADFI8-146): безкоштовні курси з фінансової грамотності.

Сторінки: /akademiia/ (усі курси), /akademiia/<курс>/ (програма, прогрес, сертифікат), /akademiia/<курс>/<урок>/.
Прогрес і результати тестів зберігаються лише в браузері (localStorage) — без реєстрації, cookie й трекерів.
Викликається з build_articles.py:  akademiia.build_all(B), де B — модуль build_articles.
Курси — у COURSES; уроки курсу 1 — akademiia_lessons.py, курсу 2 — akademiia_kurs2.py, курсу 3 — akademiia_kurs3.py, курсу 4 — akademiia_kurs4.py, курсу 5 — akademiia_kurs5.py. Після змін запустіть _build/build_articles.py.
"""
import json
import sys

import akademiia_invest
import akademiia_kurs2
import akademiia_kurs3
import akademiia_kurs4
import akademiia_kurs5
import akademiia_lessons

UPDATED = "2026-12-05"

COURSES = [
    {
        "slug": "osnovy",
        "name": "Основи фінансової грамотності",
        "lead": "10 коротких уроків: від фінансових цілей і бюджету до депозитів, ОВДП, інвестицій і захисту від шахраїв. "
                "Після кожного уроку — тест із 3 питань, наприкінці — сертифікат.",
        "level": "Для початківців",
        "title": "Основи фінансової грамотності: безкоштовний курс — TradFi8",
        "desc": "Безкоштовний онлайн-курс фінансової грамотності з нуля: цілі, облік, бюджет 50/30/20, подушка, борги, інфляція, депозити, ОВДП, інвестиції, безпека.",
        "lessons": akademiia_lessons.LESSONS,
        "updated": "2026-11-28",
    },
    {
        "slug": "depozyt-ovdp-aktsii",
        "name": "Депозит, ОВДП чи акції",
        "lead": "8 уроків про інструменти для українця: депозити, гривневі й валютні ОВДП, акції, фонди, валюта й золото — "
                "з податками, ризиками й прикладами розрахунку. Наприкінці — ваш перший портфель і сертифікат.",
        "level": "Після курсу «Основи»",
        "title": "Курс «Депозит, ОВДП чи акції»: 8 уроків безкоштовно — TradFi8",
        "desc": "Безкоштовний курс: як порівняти депозит, ОВДП, акції й фонди — дохідність після податків, ризики, валюта, перший портфель. Тести й сертифікат.",
        "lessons": akademiia_kurs2.LESSONS,
        "updated": "2026-11-29",
    },
    {
        "slug": "kripta-bez-kazyno",
        "name": "Крипта без казино",
        "lead": "8 уроків про криптовалюту без ілюзій: що таке блокчейн, види монет, волатильність, гаманці й seed-фраза, "
                "біржі та P2P, шахрайські схеми, правила в Україні і 7 правил, якщо ви все ж вирішили вкладати.",
        "level": "Після курсів 1–2",
        "title": "Курс «Крипта без казино» — безкоштовно, 8 уроків — TradFi8",
        "desc": "Безкоштовний курс про криптовалюту без ілюзій: блокчейн, біткоїн і стейблкоїни, волатильність, seed-фраза, біржі, шахрайства, правила в Україні.",
        "lessons": akademiia_kurs3.LESSONS,
        "updated": "2026-12-03",
    },
    {
        "slug": "hroshi-dlia-ditei",
        "name": "Гроші для дітей і батьків",
        "lead": "8 уроків для батьків: як говорити з дитиною про гроші за віком, кишенькові, три скарбнички, реклама й правило 24 годин, "
                "дитяча картка й шахраї в іграх, перший заробіток, накопичення до 18 років і сімейна фінансова рада.",
        "level": "Для батьків, разом із дітьми",
        "title": "Гроші для дітей і батьків: безкоштовний курс — TradFi8",
        "desc": "Безкоштовний курс для батьків: кишенькові, три скарбнички, розумні покупки, дитяча картка й безпека, перший заробіток, заощадження до 18 років.",
        "lessons": akademiia_kurs4.LESSONS,
        "updated": "2026-12-04",
    },
    {
        "slug": "pershyi-biznes-i-fop",
        "name": "Перший бізнес і ФОП",
        "lead": "8 уроків для тих, хто починає власну справу: чи потрібен ФОП, групи єдиного податку у 2026 році, реєстрація в Дії, "
                "рахунок ФОП, скільки платити щомісяця, облік і декларація, податковий календар і фінансова гігієна першого року.",
        "level": "Для фрилансерів і підприємців-початківців",
        "title": "Курс «Перший бізнес і ФОП» — безкоштовно, 8 уроків — TradFi8",
        "desc": "Безкоштовний курс про ФОП у 2026 році: групи єдиного податку, ліміти, ЄСВ і військовий збір, реєстрація, рахунок ФОП, декларація, податковий календар.",
        "lessons": akademiia_kurs5.LESSONS,
        "updated": "2026-12-05",
    },
]
LESSONS = [l for c in COURSES for l in c["lessons"]]  # усі уроки (для підсумку збірки)

SOON = []

DISC = ("Матеріали Академії TradFi8 мають освітній характер і не є фінансовою чи інвестиційною порадою. "
        "Приклади в гривнях умовні; актуальні ставки, податки й правила перевіряйте в першоджерелах.")

STYLE = """<style>
.akprog{height:8px;background:var(--gray);border-radius:8px;overflow:hidden;margin:14px 0 6px}
.akprog i{display:block;height:100%;width:0;background:#30d158;transition:width .4s}
.lessons{list-style:none;counter-reset:l;margin:20px 0}
.lessons li{counter-increment:l;margin:0 0 10px}
.lessons a{display:flex;gap:14px;align-items:center;background:var(--gray);border-radius:16px;padding:14px 18px;color:var(--ink)}
.lessons a:hover{text-decoration:none;background:#ececf0}
.lessons a::before{content:counter(l);flex:0 0 32px;height:32px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;font-weight:600}
.lessons li.done a::before{content:"✓";background:#30d158;color:#fff}
.lessons small{display:block;color:var(--muted);font-size:14px}
.keys{background:#eef6ff;border-radius:20px;padding:20px 24px;margin:30px 0}
.keys h2{font-size:19px;margin:0 0 8px}
.quiz{border:1px solid var(--line);border-radius:20px;padding:22px 24px;margin:30px 0}
.quiz h2{font-size:22px;margin:0 0 6px}
.quiz fieldset{border:0;margin:18px 0 0}
.quiz legend{font-weight:600;margin-bottom:8px}
.quiz label{display:flex;gap:10px;align-items:flex-start;padding:8px 0;font-size:16px;cursor:pointer}
.quiz input{width:20px;height:20px;margin-top:2px;flex:0 0 20px;accent-color:#0a84ff}
.quiz .why{font-size:15px;margin-top:4px;color:var(--muted)}
.quiz .why.ok{color:#1a7f37}.quiz .why.no{color:#b3261e}
.quiz .btn{margin-top:18px;border:0;cursor:pointer;font:inherit;font-size:17px}
.qres{font-weight:600;margin-top:14px}
.lnav{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;margin:30px 0}
.cert{display:none;border:3px double #0066cc;border-radius:20px;padding:36px 28px;text-align:center;margin:30px 0}
.cert.on{display:block}
.cert .big{font-size:28px;font-weight:700;letter-spacing:-.02em;margin:10px 0}
.namef{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
.namef input{font:inherit;font-size:17px;padding:10px 14px;border:1px solid var(--line);border-radius:12px;min-width:240px;flex:1}
.namef .btn{border:0;cursor:pointer;font:inherit;font-size:17px}
.soon{border-style:dashed}
@media print{.nav,footer,.noprint,.crumbs,header.art{display:none!important}.cert.on{display:block;border-color:#000;margin:0}}
</style>"""

KEY = "tf8-akad-"


def _course_url(B, c):
    return f"{B.SITE}/akademiia/{c['slug']}/"


def _course_ld(B, c):
    return {"@type": "Course", "@id": _course_url(B, c) + "#course", "name": c["name"], "description": c["lead"],
            "url": _course_url(B, c), "inLanguage": "uk", "isAccessibleForFree": True, "educationalLevel": "Beginner",
            "provider": {"@type": "Organization", "name": "TradFi8", "sameAs": B.SITE + "/"},
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "UAH", "category": "Free"},
            "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "Online", "courseWorkload": "PT1H"},
            "syllabusSections": [{"@type": "Syllabus", "name": l["title"], "description": l["desc"]} for l in c["lessons"]]}


def _crumbs(B, items):
    import pages_q1
    return pages_q1.crumbs_ld(B, items)


# SEO: Google обрізає <title> довший за ~60 символів (беклог п. 22, 13.12.2026).
# H1 і назва уроку на сторінці не змінюються — лише <title>.
SEO_TITLES = {
    "shakhraistvo": "Шахрайство в крипті: 6 схем, які варто впізнавати",
    "skilky-platyty": "Скільки платить ФОП: єдиний податок, військовий збір і ЄСВ",
}


def lesson_seo_title(i, l, limit=62):
    if l["slug"] in SEO_TITLES:
        return SEO_TITLES[l["slug"]]
    t = l["title"]
    for cand in (f"Урок {i + 1}. {t} — Академія TradFi8", f"{t} — TradFi8", t):
        if len(cand) <= limit:
            return cand
    return t.split(":")[0].strip() + " — TradFi8"


def _page(B, path, title, desc, ld, inner, js=""):
    out = B.head(title, desc, f"{B.SITE}/{path}/", ld, "website")
    out += f"""{STYLE}
<main>
<div class="wrap">
{inner}
  <p class="disc">{DISC}</p>
</div>
</main>
{B.FOOTER}
{js}
</body>
</html>
"""
    B.write(path, out)


# ---------- /akademiia/ ----------
def build_hub(B):
    url = f"{B.SITE}/akademiia/"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": "Академія TradFi8", "url": url, "inLanguage": "uk", "dateModified": UPDATED,
         "hasPart": [{"@id": _course_url(B, c) + "#course"} for c in COURSES]},
        *[_course_ld(B, c) for c in COURSES],
        _crumbs(B, [("Головна", B.SITE + "/"), ("Академія", url)])]}
    soon = "\n".join(f'<div class="card soon"><span class="tag">Скоро</span><h2 class="ct">{B.esc(n)}</h2><p>{B.esc(d)}</p></div>'
                     for n, d in SOON)
    cards = "\n".join(
        f'    <a class="card" href="/akademiia/{c["slug"]}/"><span class="tag">Курс {n} · {len(c["lessons"])} уроків · безкоштовно</span>\n'
        f'      <h2 class="ct">{B.esc(c["name"])}</h2><p>{B.esc(c["lead"])}</p>\n'
        f'      <div class="akprog" aria-hidden="true"><i data-prog="{c["slug"]}" data-n="{len(c["lessons"])}"></i></div></a>'
        for n, c in enumerate(COURSES, 1))
    inner = f"""  <div class="crumbs"><a href="/">Головна</a> › Академія</div>
  <header class="art"><h1>Академія TradFi8.</h1>
    <p class="lead">Безкоштовні курси з фінансової грамотності українською. Короткі уроки, тести й сертифікат. Без реєстрації: прогрес зберігається у вашому браузері.</p>
    <p class="meta">Оновлено {B.fmt_date(UPDATED)}</p></header>
  <div class="list">
{cards}
{soon}
  </div>
  <h2>Рубрика «Інвест-кейси»</h2>
  <div class="list">
    <a class="card" href="/akademiia/invest-keisy/"><span class="tag">Навчальні кейси · калькулятор</span>
      <h2 class="ct">Квартира під оренду й поділ на смарт-квартири</h2><p>Рахуємо угоди з нерухомістю: перший внесок, кредит, ремонт, оренда, податки й грошовий потік. Урок за ідеями «Багатого тата» і три кейси: Львів, Київ, Луцьк.</p></a>
  </div>
  <div class="box"><h3>Як навчатися</h3><ul>
    <li>Один урок — близько 5 хвилин разом із тестом. Зручно проходити по уроку на день.</li>
    <li>Після уроку — тест із 3 питань. Урок зараховано, коли всі відповіді правильні.</li>
    <li>Пройшли всі уроки — отримайте сертифікат (його можна надрукувати чи зберегти як PDF).</li>
    <li>Нові уроки й курси анонсуємо в <a href="https://t.me/tradfi8" rel="noopener">Telegram-каналі TradFi8</a>.</li>
  </ul></div>"""
    js = """<script>
(function(){try{[].forEach.call(document.querySelectorAll('[data-prog]'),function(el){
var d=JSON.parse(localStorage.getItem('""" + KEY + """'+el.getAttribute('data-prog'))||'{}');
el.style.width=Math.round(Object.keys(d).length/(+el.getAttribute('data-n'))*100)+'%';});}catch(e){}})();
</script>"""
    _page(B, "akademiia", "Академія TradFi8 — безкоштовні курси з фінансової грамотності",
          "Безкоштовні онлайн-курси з фінансової грамотності українською: бюджет, подушка, борги, депозити, ОВДП, інвестиції, безпека. Тести й сертифікат.",
          ld, inner, js)


# ---------- /akademiia/osnovy/ ----------
def build_course(B, c):
    url = _course_url(B, c)
    ld = {"@context": "https://schema.org", "@graph": [
        _course_ld(B, c),
        _crumbs(B, [("Головна", B.SITE + "/"), ("Академія", B.SITE + "/akademiia/"), (c["name"], url)])]}
    items = "\n".join(
        f'    <li data-l="{l["slug"]}"><a href="/akademiia/{c["slug"]}/{l["slug"]}/"><span>{B.esc(l["title"])}'
        f'<small>{l["minutes"]} хв · {B.esc(l["desc"])}</small></span></a></li>' for l in c["lessons"])
    inner = f"""  <div class="crumbs noprint"><a href="/">Головна</a> › <a href="/akademiia/">Академія</a> › {B.esc(c['name'])}</div>
  <header class="art"><span class="tag">{c['level']} · {len(c["lessons"])} уроків · безкоштовно</span>
    <h1>{B.esc(c['name'])}</h1>
    <p class="lead">{B.esc(c['lead'])}</p>
    <p class="meta">Оновлено {B.fmt_date(c['updated'])}</p></header>
  <div class="noprint">
  <p id="pt">Пройдено 0 з {len(c["lessons"])} уроків</p>
  <div class="akprog" aria-hidden="true"><i id="pb"></i></div>
  <ol class="lessons">
{items}
  </ol>
  <div class="cta"><a class="btn" id="go" href="/akademiia/{c['slug']}/{c["lessons"][0]['slug']}/">Почати курс</a></div>
  <div class="box" id="getcert" hidden><h3>Курс пройдено! 🎉</h3><p>Введіть ім'я для сертифіката і натисніть «Надрукувати» — у вікні друку можна обрати «Зберегти як PDF».</p>
    <div class="namef"><input id="nm" type="text" maxlength="60" aria-label="Ваше ім'я" placeholder="Ім'я та прізвище"><button class="btn" id="pr" type="button">Надрукувати сертифікат</button></div></div>
  </div>
  <div class="cert" id="cert"><p class="tag">TradFi8 · Академія</p><p class="big">Сертифікат</p>
    <p>засвідчує, що</p><p class="big" id="cn">—</p><p>успішно пройшов(-ла) безкоштовний курс</p>
    <p class="big">«{B.esc(c['name'])}»</p><p>{len(c["lessons"])} уроків і {len(c["lessons"])} тестів · <span id="cd"></span></p><p class="note">tradfi8.com.ua/akademiia/</p></div>"""
    js = """<script>
(function(){var K='""" + KEY + c["slug"] + """',N=""" + str(len(c["lessons"])) + """,d={};try{d=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
var n=0,next=null;[].forEach.call(document.querySelectorAll('[data-l]'),function(li){if(d[li.getAttribute('data-l')]){li.classList.add('done');n++}else if(!next){next=li.querySelector('a').getAttribute('href')}});
document.getElementById('pt').textContent='Пройдено '+n+' з '+N+' уроків';document.getElementById('pb').style.width=Math.round(n/N*100)+'%';
var go=document.getElementById('go');if(n>0&&next){go.textContent='Продовжити курс';go.href=next}if(n>=N){go.style.display='none';document.getElementById('getcert').hidden=false}
document.getElementById('pr').addEventListener('click',function(){var v=document.getElementById('nm').value.trim();if(!v){document.getElementById('nm').focus();return}
document.getElementById('cn').textContent=v;document.getElementById('cd').textContent=new Date().toLocaleDateString('uk-UA');
document.getElementById('cert').classList.add('on');window.print()});})();
</script>"""
    _page(B, f"akademiia/{c['slug']}", c["title"], c["desc"], ld, inner, js)


# ---------- уроки ----------
QUIZ_JS = """<script>
(function(){var f=document.getElementById('quiz');if(!f)return;var K=f.getAttribute('data-k'),L=f.getAttribute('data-l');
f.addEventListener('submit',function(e){e.preventDefault();var ok=0,sets=f.querySelectorAll('fieldset');
[].forEach.call(sets,function(s){var c=s.querySelector('input:checked'),w=s.querySelector('.why'),good=c&&c.value===s.getAttribute('data-a');
if(good)ok++;w.hidden=false;w.className='why '+(good?'ok':'no');w.textContent=(c?(good?'Правильно. ':'Неправильно. '):'Оберіть відповідь. ')+(c?s.getAttribute('data-e'):'')});
var r=document.getElementById('qres');
if(ok===sets.length){r.textContent='Усі відповіді правильні — урок зараховано ✅';try{var d=JSON.parse(localStorage.getItem(K)||'{}');d[L]=1;localStorage.setItem(K,JSON.stringify(d))}catch(x){}}
else{r.textContent='Правильно '+ok+' з '+sets.length+'. Перечитайте урок і спробуйте ще раз.'}});})();
</script>"""


def quiz_html(B, c, l):
    sets = []
    for i, (q, opts, ans, why) in enumerate(l["quiz"]):
        name = f"q{i}"
        labels = "".join(f'<label><input type="radio" name="{name}" value="{j}">{B.esc(o)}</label>' for j, o in enumerate(opts))
        sets.append(f'<fieldset data-a="{ans}" data-e="{B.esc(why)}"><legend>{i + 1}. {B.esc(q)}</legend>{labels}'
                    f'<p class="why" hidden></p></fieldset>')
    return (f'<form class="quiz noprint" id="quiz" data-k="{KEY}{c["slug"]}" data-l="{l["slug"]}">'
            f'<h2>Перевірте себе</h2><p class="note">3 питання. Урок зараховано, коли всі відповіді правильні.</p>'
            + "".join(sets) + '<button class="btn" type="submit">Перевірити</button><p class="qres" id="qres" aria-live="polite"></p></form>')


def build_lesson(B, c, i, l):
    path = f"akademiia/{c['slug']}/{l['slug']}"
    url = f"{B.SITE}/{path}/"
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "LearningResource", "name": l["title"], "description": l["desc"], "url": url, "inLanguage": "uk",
         "learningResourceType": "Lesson", "educationalLevel": "Beginner", "isAccessibleForFree": True,
         "timeRequired": f"PT{l['minutes']}M", "position": i + 1, "datePublished": c.get("published", c["updated"]), "dateModified": c["updated"],
         "isPartOf": {"@id": _course_url(B, c) + "#course"},
         "author": {"@type": "Organization", "name": "Редакція TradFi8", "url": B.SITE + "/pro-redaktsiiu/"}},
        _crumbs(B, [("Головна", B.SITE + "/"), ("Академія", B.SITE + "/akademiia/"), (c["name"], _course_url(B, c)), (l["title"], url)])]}
    keys = "".join(f"<li>{B.esc(k)}</li>" for k in l["keys"])
    links = " · ".join(f'<a href="{u}">{B.esc(t)}</a>' for u, t in l["links"])
    prev_a = (f'<a class="btn light" href="/akademiia/{c["slug"]}/{c["lessons"][i - 1]["slug"]}/">← Урок {i}</a>'
              if i else f'<a class="btn light" href="/akademiia/{c["slug"]}/">← До програми</a>')
    next_a = (f'<a class="btn" href="/akademiia/{c["slug"]}/{c["lessons"][i + 1]["slug"]}/">Урок {i + 2} →</a>'
              if i + 1 < len(c["lessons"]) else f'<a class="btn" href="/akademiia/{c["slug"]}/">Отримати сертифікат →</a>')
    inner = f"""  <div class="crumbs"><a href="/">Головна</a> › <a href="/akademiia/">Академія</a> › <a href="/akademiia/{c['slug']}/">{B.esc(c['name'])}</a> › Урок {i + 1}</div>
  <header class="art"><span class="tag">Урок {i + 1} з {len(c["lessons"])}</span>
    <h1>{B.esc(l['title'])}</h1>
    <p class="lead">{B.esc(l['desc'])}</p>
    <p class="meta">{l['minutes']} хв з тестом · оновлено {B.fmt_date(c['updated'])}</p>
    <div class="akprog" aria-hidden="true"><i style="width:{round((i + 1) / len(c["lessons"]) * 100)}%"></i></div></header>
  <article class="body">
{l['body'].strip()}
  </article>
  <section class="keys"><h2>Головне з уроку</h2><ul>{keys}</ul></section>
  {quiz_html(B, c, l)}
  <p class="relline"><b>Поглибити тему:</b> {links}</p>
  <div class="lnav">{prev_a}{next_a}</div>
  {B.BYLINE}"""
    _page(B, path, lesson_seo_title(i, l), l["desc"], ld, inner, QUIZ_JS)


def sitemap_urls(B):
    urls = [(f"{B.SITE}/akademiia/", "0.9", "weekly", UPDATED)]
    for c in COURSES:
        urls.append((_course_url(B, c), "0.9", "weekly", c["updated"]))
        urls += [(f"{_course_url(B, c)}{l['slug']}/", "0.7", "monthly", c["updated"]) for l in c["lessons"]]
    return urls + akademiia_invest.sitemap_urls(B)


def build_all(B):
    for c in COURSES:
        slugs = [l["slug"] for l in c["lessons"]]
        if len(slugs) != len(set(slugs)):
            raise SystemExit(f"Академія, курс {c['slug']!r}: slug уроку повторюється")
        for l in c["lessons"]:
            for q, opts, ans, _ in l["quiz"]:
                if not 0 <= ans < len(opts):
                    raise SystemExit(f"Академія, урок {l['slug']!r}: неправильний номер відповіді в тесті: {q!r}")
    build_hub(B)
    for c in COURSES:
        build_course(B, c)
        for i, l in enumerate(c["lessons"]):
            build_lesson(B, c, i, l)
        json.dumps(_course_ld(B, c))  # перевірка, що розмітка серіалізується
    akademiia_invest.build_all(B, sys.modules[__name__])  # рубрика «Інвест-кейси» (TRADFI8-147)
