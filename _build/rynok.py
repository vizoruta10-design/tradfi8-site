"""Сторінки з таблицями ринку (TRADFI8-1031, етап 2 порталу TRADFI8-1029): /ovdp/, /zoloto/ і коротка адреса /kryptovaliuty/.

Дані — data/ovdp.json і data/zoloto.json, їх готує _build/rynok_data.py з відкритих API НБУ (автопілот новин
запускає його щодня перед збіркою). Тут — лише детермінована розмітка: усі цифри вже в HTML, без JavaScript
і без запитів із браузера, тож сторінки швидкі. Криптовалюти вже мають повну сторінку /kursy-valyut/kryptovaliuty/
(топ-30 від CoinMarketCap, у HTML — топ-10 від CoinGecko), тому /kryptovaliuty/ — службовий переходник (noindex),
а не дубль.
Викликається з build_articles.py:  rynok.build_all(B), rynok.sitemap_urls(B).
"""
import datetime as dt
import json
import os

import kursy_parts as P
import pages_q1

UPDATED = "2026-12-30"  # дата зміни сторінок (дані оновлюються окремо)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OZ = 31.1034768  # грамів у тройській унції
CUR = {"UAH": "₴", "USD": "$", "EUR": "€"}
CUR_NAME = {"UAH": "гривня", "USD": "долар", "EUR": "євро"}
MONTHS_GEN = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня",
              "жовтня", "листопада", "грудня"]
NOTE = "Дані наведено довідково з офіційних відкритих джерел. Інформація має освітній характер і не є фінансовою чи інвестиційною порадою."


def _load(name):
    try:
        with open(os.path.join(ROOT, "data", name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _n(x, d=2):
    if x is None:
        return "—"
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def _dmy(iso):
    return f"{iso[8:10]}.{iso[5:7]}.{iso[0:4]}" if iso else "—"


def _date_uk(iso):
    return f"{int(iso[8:10])} {MONTHS_GEN[int(iso[5:7]) - 1]} {iso[0:4]}"


def _plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def _term(days):
    """392 → «1 рік 1 міс.» (строк до погашення простими словами)."""
    if not days:
        return "—"
    months = round(days / 30.44)
    if months < 12:
        return f"{max(months, 1)} міс."
    y, m = divmod(months, 12)
    s = f"{y} {_plural(y, 'рік', 'роки', 'років')}"
    return s + (f" {m} міс." if m else "")


def _chg(new, old, pct=True):
    """Зміна ціни металу: зростання — зелене, падіння — червоне (як ціни криптовалют, kursy_parts.pct_plain)."""
    if new is None or not old:
        return "—"
    p = (new - old) / old * 100
    if abs(p) < 0.005:
        return '<span class="fx0">0,00%</span>'
    return P.pct_plain(p) if pct else _n(new - old)


def _page(B, path, h1, title, desc, lead, meta, faq, crumbs, body, dataset=None):
    url = f"{B.SITE}/{path}/"
    graph = [{"@type": "WebPage", "name": h1, "url": url, "inLanguage": "uk", "dateModified": UPDATED,
              "description": desc, "publisher": {"@id": f"{B.SITE}/#org"}},
             pages_q1.faq_ld(faq), pages_q1.crumbs_ld(B, crumbs)]
    if dataset:
        graph.insert(1, dict({"@type": "Dataset", "url": url, "inLanguage": "uk", "isAccessibleForFree": True,
                              "creator": {"@type": "Organization", "name": "TradFi8", "url": B.SITE + "/"}}, **dataset))
    ld = {"@context": "https://schema.org", "@graph": graph}
    crumbs_html = " › ".join(f'<a href="{u.replace(B.SITE, "")}">{B.esc(n)}</a>' for n, u in crumbs[:-1]) + f" › {B.esc(crumbs[-1][0])}"
    out = B.head(title, desc, url, ld, "website")
    out += f"""<main id="fx-page">
<link rel="stylesheet" href="/assets/kursy.css">
<div class="wrap">
  <div class="crumbs">{crumbs_html}</div>
  <header class="art"><h1>{B.esc(h1)}</h1><p class="lead">{lead}</p>
  {SUBNAV(path)}</header>
  <p class="fxmeta">{meta}</p>

  {body}

  {pages_q1.faq_html(B, faq)}
  {B.TG_CTA}
  {B.BYLINE}
  <p class="disc">{NOTE}</p>
</div>
</main>
{B.FOOTER}
</body>
</html>
"""
    B.write(path, out)


def SUBNAV(path):
    items = [("depozyty", "Депозити"), ("ovdp", "ОВДП"), ("zoloto", "Золото й метали"), ("kursy-valyut/kryptovaliuty", "Криптовалюти"),
             ("kursy-valyut", "Курси валют")]
    cur = ' aria-current="page"'
    out = [f'<a class="chip"{cur if p == path else ""} href="/{p}/">{n}</a>' for p, n in items]
    return '<nav class="chips static fxnav" aria-label="Ринок: таблиці">' + "".join(out) + "</nav>"


# ---------- /ovdp/ ----------

def _mln(x, cur):
    return f"{_n(x / 1e6, 0)} млн {CUR.get(cur, cur)}" if x else "—"


def _ovdp_row(a, with_date=False):
    cur = a["cur"]
    rng = f'{_n(a["min"])}–{_n(a["max"])}%' if a.get("min") is not None and a.get("max") is not None else "—"
    first = f'<td>{_dmy(a["date"])}</td>' if with_date else ""
    return (f'<tr>{first}<th scope="row">{a["isin"]}</th><td>{CUR_NAME.get(cur, cur)}</td>'
            f'<td>{_term(a.get("days"))}<small class="hide-s"> · {a.get("days") or "—"} дн.</small></td>'
            f'<td class="hide-s">{_dmy(a["repay"])}</td><td><b>{_n(a.get("avg"))}%</b></td>'
            f'<td class="hide-s">{rng}</td><td class="hide-s">{_mln(a.get("sold"), cur)}</td></tr>')


def _ovdp_body(O):
    if not O or not O.get("auctions"):
        return '<p>Дані про аукціони тимчасово недоступні. Результати розміщень публікує <a href="https://mof.gov.ua/uk/ovdp" rel="noopener">Мінфін</a>.</p>'
    A = O["auctions"]
    last_d = A[0]["date"]
    last = [a for a in A if a["date"] == last_d]
    rows_last = "\n".join(_ovdp_row(a) for a in sorted(last, key=lambda a: (a["cur"] != "UAH", a.get("days") or 0)))
    demand = sum(a.get("submit") or 0 for a in last if a["cur"] == "UAH")
    sold = sum(a.get("sold") or 0 for a in last if a["cur"] == "UAH")
    dem = (f'<p class="note">Попит на гривневі облігації цього аукціону — {_mln(demand, "UAH")}, продано {_mln(sold, "UAH")}. '
           'Коли попит більший за пропозицію, Мінфін може не підвищувати ставки.</p>') if demand and sold else ""

    # Остання дохідність за кожним строком і валютою + як вона змінилась за місяць.
    groups = {}
    for a in A:  # A — від найновіших
        k = (a["cur"], a.get("bucket") or _term(a.get("days")))
        groups.setdefault(k, []).append(a)
    chips = []
    for (cur, _), lst in sorted(groups.items(), key=lambda kv: (kv[0][0] != "UAH", kv[1][0].get("days") or 0)):
        a = lst[0]
        if (dt.date.fromisoformat(last_d) - dt.date.fromisoformat(a["date"])).days > 60:
            continue  # давно не розміщували — у зведенні не показуємо
        month_ago = (dt.date.fromisoformat(a["date"]) - dt.timedelta(days=28)).isoformat()
        base = next((b for b in lst if b["date"] <= month_ago), None)
        if base and a.get("avg") is not None and base.get("avg") is not None:
            d = a["avg"] - base["avg"]
            ch = (f'<span class="fx0">без змін за місяць</span>' if abs(d) < 0.005 else
                  f'<span class="{"fxdn" if d > 0 else "fxup"}">{"+" if d > 0 else "−"}{_n(abs(d))} п.п. за місяць</span>')
        else:
            ch = '<span class="fx0">нове розміщення</span>'
        chips.append(f'<div><span>{CUR_NAME.get(cur, cur).capitalize()}, ≈{_term(a.get("days"))}</span>'
                     f'<b>{_n(a.get("avg"))}%</b> {ch}<small>аукціон {_dmy(a["date"])}</small></div>')

    hist = "\n".join(_ovdp_row(a, True) for a in A[:40])
    return f"""<section class="calcbox" id="dokhidnist" aria-labelledby="h-sum">
    <h2 id="h-sum">Дохідність ОВДП зараз: за строком і валютою</h2>
    <div class="fxmkt">{"".join(chips)}</div>
    <p class="note">Середньозважена дохідність останнього розміщення кожного строку, % річних. Зміна — у відсоткових пунктах (п.п.) щодо розміщення місяць тому.</p>
  </section>

  <section class="calcbox" id="auktsion" aria-labelledby="h-last">
    <h2 id="h-last">Останній аукціон Мінфіну — {_date_uk(last_d)}</h2>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Випуск (ISIN)</th><th scope="col">Валюта</th><th scope="col">Строк</th><th scope="col" class="hide-s">Погашення</th><th scope="col">Дохідність</th><th scope="col" class="hide-s">Діапазон заявок</th><th scope="col" class="hide-s">Продано</th></tr></thead>
    <tbody>{rows_last}</tbody></table></div>
    {dem}
  </section>

  <section class="calcbox" id="istoriia" aria-labelledby="h-hist">
    <h2 id="h-hist">Історія розміщень ОВДП</h2>
    <p>Останні {min(len(A), 40)} розміщень на первинних аукціонах. Так видно, як держава змінює ставки позичання слідом за <a href="/statti/oblikova-stavka/">обліковою ставкою НБУ</a>.</p>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Аукціон</th><th scope="col">Випуск (ISIN)</th><th scope="col">Валюта</th><th scope="col">Строк</th><th scope="col" class="hide-s">Погашення</th><th scope="col">Дохідність</th><th scope="col" class="hide-s">Діапазон заявок</th><th scope="col" class="hide-s">Продано</th></tr></thead>
    <tbody>{hist}</tbody></table></div>
  </section>

  <section class="calcbox" id="yak-chytaty" aria-labelledby="h-how">
    <h2 id="h-how">Як читати ці цифри</h2>
    <ul>
      <li><strong>Дохідність</strong> — середньозважена <a href="/slovnyk/dokhidnist-do-pohashennia/">дохідність до погашення</a> на первинному аукціоні, % річних. На аукціонах купують банки — первинні дилери; у банку чи застосунку для людей ставка того самого випуску зазвичай трохи нижча, бо посередник бере свою маржу.</li>
      <li><strong>Строк</strong> — скільки залишилось до повернення номіналу (погашення). Довші облігації зазвичай дохідніші, але гроші «заморожено» надовше: продати раніше можна лише за ринковою ціною.</li>
      <li><strong>Валюта</strong> — у гривневих ОВДП дохідність вища, у доларових і євро — нижча, бо немає ризику девальвації для того, хто рахує у валюті.</li>
      <li><strong>Податки.</strong> За чинним Податковим кодексом дохід фізичних осіб за ОВДП не оподатковується, а з відсотків за депозитом утримують 23%. Порівняння — у статті <a href="/statti/depozyt-chy-ovdp/">«Депозит чи ОВДП»</a>.</li>
    </ul>
    <div class="fxlinks">
      <a href="/statti/ovdp/"><b>Що таке ОВДП</b>як працюють і які ризики</a>
      <a href="/statti/yak-kupyty-ovdp/"><b>Як купити ОВДП</b>крок за кроком</a>
      <a href="/statti/ovdp-chy-valiutnyi-depozyt/"><b>ОВДП чи валютний депозит</b>що вигідніше для доларів</a>
      <a href="/akademiia/depozyt-ovdp-aktsii/ovdp-detalno/"><b>Урок Академії «ОВДП детально»</b>безкоштовно, з тестом</a>
    </div>
  </section>"""


FAQ_OVDP = [
    ("Яка зараз дохідність ОВДП?",
     "Дивіться таблицю «Дохідність ОВДП зараз» угорі сторінки: там середньозважена дохідність останнього розміщення для кожного строку й валюти з датою аукціону. Цифри беремо з відкритих даних Національного банку про результати розміщення облігацій."),
    ("Чому в банку ставка за ОВДП нижча, ніж на аукціоні?",
     "На первинних аукціонах Мінфіну облігації купують банки — первинні дилери. Людям вони перепродають ті самі випуски з невеликою націнкою, тому дохідність для покупця в застосунку зазвичай трохи нижча за аукціонну."),
    ("Як часто відбуваються аукціони ОВДП?",
     "Зазвичай щовівторка за графіком Мінфіну. Результати Національний банк публікує в той самий день, а гроші за облігації сплачують наступного робочого дня."),
    ("Чи оподатковується дохід від ОВДП?",
     "За чинним Податковим кодексом процентний і дисконтний дохід фізичних осіб за державними облігаціями не оподатковується ні податком на доходи, ні військовим збором."),
]


# ---------- /zoloto/ ----------

def _change_since(pts, days):
    if not pts:
        return None
    last_d, last = pts[-1]
    target = (dt.date.fromisoformat(last_d) - dt.timedelta(days=days)).isoformat()
    base = next((v for d, v in reversed(pts) if d <= target), None)
    return (last - base) / base * 100 if base else None


def _zoloto_body(Z):
    if not Z or not Z.get("metals"):
        return '<p>Дані тимчасово недоступні. Облікову ціну металів публікує <a href="https://bank.gov.ua/ua/markets/exchangerates" rel="noopener">НБУ</a>.</p>'
    rows = ""
    for m in Z["metals"]:
        nxt = (f'<td class="hide-s">{_n(m["next"])} <small>на {_dmy(m["next_date"])[:5]}</small></td>' if m.get("next")
               else '<td class="hide-s">—</td>')
        rows += (f'<tr><th scope="row">{m["name"]} <small>{m["cc"]}</small></th><td><b>{_n(m["rate"])}</b></td>'
                 f'<td>{_n(m["rate"] / OZ)}</td><td>{_chg(m["rate"], m.get("prev"))}</td>{nxt}</tr>')
    H = Z.get("history", {})
    xau = H.get("XAU") or []
    per = [(7, "за тиждень"), (30, "за місяць"), (365, "за рік")]
    chips = "".join(f'<div><span>Золото {t}</span><b>{P.pct_plain(_change_since(xau, d))}</b></div>' for d, t in per
                    if _change_since(xau, d) is not None)
    # НБУ встановлює ціну й на вихідні (вона дорівнює п'ятничній) — у таблиці лише робочі дні.
    work = [(d, v) for d, v in xau if dt.date.fromisoformat(d).weekday() < 5]
    last15 = list(reversed(work[-16:]))
    hist = ""
    for i, (d, v) in enumerate(last15[:15]):
        prev = last15[i + 1][1] if i + 1 < len(last15) else None
        hist += f'<tr><th scope="row">{_dmy(d)}</th><td><b>{_n(v)}</b></td><td>{_n(v / OZ)}</td><td>{_chg(v, prev)}</td></tr>'
    return f"""<section class="calcbox" id="metaly" aria-labelledby="h-met">
    <h2 id="h-met">Облікова ціна банківських металів НБУ на {_dmy(Z["date"])}</h2>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Метал</th><th scope="col">₴ за унцію</th><th scope="col">₴ за 1 г</th><th scope="col">Зміна за день</th><th scope="col" class="hide-s">Наступна ціна</th></tr></thead>
    <tbody>{rows}</tbody></table></div>
    <p class="note">Гривень за 1 тройську унцію (31,1 г) і за 1 грам. Зміна — щодо попередньої облікової ціни. «Наступна ціна» з’являється, коли НБУ вже встановив ціну на наступний робочий день.</p>
  </section>

  <section class="calcbox" id="zmina" aria-labelledby="h-chg">
    <h2 id="h-chg">Як змінилася ціна золота</h2>
    <div class="fxmkt">{chips}</div>
    <div class="fxscroll"><table class="fxt"><thead><tr><th scope="col">Дата</th><th scope="col">₴ за унцію</th><th scope="col">₴ за 1 г</th><th scope="col">Зміна</th></tr></thead>
    <tbody>{hist}</tbody></table></div>
    <p class="note">Облікова ціна золота НБУ за останні 15 робочих днів. У гривні на неї впливають і світова ціна золота в доларах, і курс долара.</p>
  </section>

  <section class="calcbox" id="shcho-tse" aria-labelledby="h-how">
    <h2 id="h-how">Що означає облікова ціна і скільки коштує злиток</h2>
    <ul>
      <li><strong>Облікова ціна</strong> — довідкова ціна металу, яку щодня встановлює НБУ (від світової ціни і курсу долара). За нею банки ведуть облік, але не продають.</li>
      <li><strong>Злиток чи «металевий рахунок» у банку</strong> коштує дорожче за облікову ціну: банк додає спред між купівлею і продажем, а дрібні злитки мають ще й націнку за виготовлення. Продати назад можна дешевше, ніж купили.</li>
      <li><strong>Золото не приносить відсотків.</strong> Дохід буває лише від зміни ціни, а вона може і падати — див. таблицю «Як змінилася ціна». Тому золото — частина довгих заощаджень, а не подушка безпеки.</li>
    </ul>
    <div class="fxlinks">
      <a href="/slovnyk/bankivski-metaly/"><b>Банківські метали</b>термін у словнику</a>
      <a href="/akademiia/depozyt-ovdp-aktsii/valiuta-i-zoloto/"><b>Урок «Валюта і золото»</b>як зберігати заощадження</a>
      <a href="/kursy-valyut/nbu/"><b>Курс НБУ</b>усі валюти й архів за датою</a>
      <a href="/statti/infliatsiia/"><b>Інфляція</b>чому гроші дешевшають</a>
    </div>
  </section>"""


FAQ_ZOLOTO = [
    ("Скільки коштує 1 грам золота сьогодні?",
     "У таблиці вгорі сторінки — облікова ціна НБУ за 1 тройську унцію і за 1 грам на сьогодні. Ціна злитка в банку буде вищою: до облікової ціни банк додає свій спред і націнку за виготовлення."),
    ("Що таке облікова ціна банківських металів?",
     "Це довідкова ціна золота, срібла, платини й паладію в гривнях, яку щодня встановлює Національний банк з урахуванням світових цін і курсу гривні. Вона потрібна для обліку, тому купити метал саме за нею не вийде."),
    ("Чи вигідно зберігати гроші в золоті?",
     "Золото не приносить відсотків і може дешевшати, тож це не заміна депозиту чи ОВДП, а спосіб розподілити частину довгих заощаджень. Перед покупкою порахуйте різницю між ціною купівлі і продажу в банку — це ваша втрата одразу після купівлі."),
    ("Що таке тройська унція?",
     "Тройська унція — міжнародна одиниця маси дорогоцінних металів, 31,1035 грама. У ній вказують світову ціну золота й облікову ціну НБУ."),
]


def _redirect_stub(B, path, target, title, desc):
    """Коротка адреса без дублю: noindex, перехід на основну сторінку (як переходник /telegram/)."""
    url = f"{B.SITE}/{path}/"
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "inLanguage": "uk",
          "isPartOf": {"@type": "WebSite", "name": "TradFi8", "url": B.SITE + "/"}}
    out = B.head(title, desc, url, ld, "website")
    out = out.replace('<meta name="viewport"', '<meta name="robots" content="noindex, follow">\n'
                      f'<meta http-equiv="refresh" content="0;url={target}">\n<meta name="viewport"', 1)
    out += f"""<main>
<div class="wrap">
  <h1>{B.esc(title)}</h1>
  <p class="lead">Ціни криптовалют тепер на сторінці <a href="{target}">«Курс криптовалют сьогодні»</a> — відкриваємо її…</p>
  <p class="disc">Ціни наведено довідково. Інформація має освітній характер і не є фінансовою чи інвестиційною порадою.</p>
</div>
</main>
{B.FOOTER}
</body>
</html>
"""
    B.write(path, out)


def build_all(B):
    home = ("Головна", B.SITE + "/")
    O = _load("ovdp.json")
    upd = O["updated"] if O else None
    last = O["last_auction"] if O else None
    meta = (f'Оновлено: {_dmy(upd)} о {upd[11:16]} (Київ). Останній аукціон: {_dmy(last)}. ' if upd else "") + \
        ('Джерело: <a href="https://bank.gov.ua/ua/open-data/api-dev" rel="noopener">НБУ, відкриті дані</a> '
         '(результати розміщення ОВДП Мінфіну). Довідково, не є фінансовою порадою.')
    _page(B, "ovdp", "ОВДП сьогодні: дохідність на аукціонах Мінфіну",
          "ОВДП сьогодні: дохідність облігацій на аукціонах Мінфіну — TradFi8",
          "Дохідність ОВДП на останньому аукціоні Мінфіну за строком і валютою: гривня, долар, євро. Історія розміщень, дати погашення, обсяги. Дані НБУ, оновлення щодня.",
          "Дохідність державних облігацій на первинних аукціонах Мінфіну: останнє розміщення за кожним строком, історія за пів року й пояснення, як читати цифри.",
          meta, FAQ_OVDP, [home, ("ОВДП сьогодні", f"{B.SITE}/ovdp/")], _ovdp_body(O),
          {"name": "Результати розміщення ОВДП на аукціонах Мінфіну",
           "description": "Дата аукціону, ISIN, валюта, строк, дата погашення, середньозважена дохідність і обсяг продажу ОВДП за пів року.",
           "isBasedOn": ["https://bank.gov.ua/NBU_ovdp?json"],
           "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{B.SITE}/data/ovdp.json"}]})

    Z = _load("zoloto.json")
    zu = Z["updated"] if Z else None
    zmeta = (f'Оновлено: {_dmy(zu)} о {zu[11:16]} (Київ). ' if zu else "") + \
        ('Джерело: <a href="https://bank.gov.ua/ua/markets/exchangerates" rel="noopener">НБУ</a> '
         '(облікова ціна банківських металів). Довідково, не є фінансовою порадою.')
    _page(B, "zoloto", "Ціна золота сьогодні: облікова ціна НБУ",
          "Ціна золота сьогодні за НБУ: грам і унція в гривнях — TradFi8",
          "Облікова ціна золота, срібла, платини й паладію НБУ на сьогодні: за унцію і за 1 грам у гривнях, зміна за день, тиждень, місяць і рік, історія за 15 днів.",
          "Скільки коштує золото за обліковою ціною Національного банку: унція і грам у гривнях, зміна ціни й пояснення, чим облікова ціна відрізняється від ціни злитка в банку.",
          zmeta, FAQ_ZOLOTO, [home, ("Ціна золота", f"{B.SITE}/zoloto/")], _zoloto_body(Z),
          {"name": "Облікова ціна банківських металів НБУ",
           "description": "Облікова ціна золота, срібла, платини й паладію НБУ в гривнях за тройську унцію, історія за рік.",
           "isBasedOn": ["https://bank.gov.ua/ua/markets/exchangerates"],
           "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{B.SITE}/data/zoloto.json"}]})

    _redirect_stub(B, "kryptovaliuty", "/kursy-valyut/kryptovaliuty/", "Курс криптовалют сьогодні",
                   "Ціни біткоїна, ефіру й інших найбільших криптовалют у доларах і гривнях — на сторінці «Курс криптовалют сьогодні».")


def sitemap_urls(B):
    return [(f"{B.SITE}/ovdp/", "0.8", "daily", UPDATED), (f"{B.SITE}/zoloto/", "0.8", "daily", UPDATED)]
