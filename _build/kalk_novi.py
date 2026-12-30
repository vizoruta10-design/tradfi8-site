"""Нові калькулятори (TRADFI8-1032, етап 3 порталу TRADFI8-1029): ОВДП (дохідність до погашення, податки),
іпотека (ануїтет і класична схема, графік) і конвертер валют за курсом НБУ.

Конвертер на сайті вже є — /kursy-valyut/konverter/ (40+ валют НБУ, курси банків, крос-курси). Щоб не робити
дубль (дві однакові сторінки шкодять пошуку), /kalkulyatory/konverter-valiut/ — службовий переходник (noindex)
на нього, а на /kalkulyatory/ — картка конвертера.

Формули в JS (K_MATH) мають збігатися з _build/kalk_formuly.py: тести — _build/test_kalk.py (CI, через
check_site.py) і _build/test_kalk_js.py (локальна звірка JS ↔ Python, потрібен py_mini_racer).
Викликається з pages_q1.py: CALCS(B) + kalk_novi.CALCS(B), kalk_novi.build_extra(B).
"""

K_MATH = r"""
function ovdpFlows(N,c,f,days){
  days=Math.max(1,days);
  if(f<=0)return [[days/365,N]];
  var per=365/f,k=Math.max(1,Math.ceil((days-1e-9)/per)),cp=N*c/100/f,fl=[];
  for(var j=0;j<k;j++)fl.push([(days-(k-1-j)*per)/365,cp+(j===k-1?N:0)]);
  return fl;
}
function ovdpAfterTax(fl,N,cost,tax){
  var tx=tax/100,out=[];
  for(var i=0;i<fl.length;i++){
    var last=i===fl.length-1,cp=fl[i][1]-(last?N:0),net=cp*(1-tx);
    if(last)net+=N-Math.max(0,N-cost)*tx;
    out.push([fl[i][0],net]);
  }
  return out;
}
function pvOf(fl,y){var s=0;for(var i=0;i<fl.length;i++)s+=fl[i][1]/Math.pow(1+y,fl[i][0]);return s}
function ytmOf(fl,cost){
  var lo=-0.99,hi=10;
  if(cost<=0||pvOf(fl,hi)>cost||pvOf(fl,lo)<cost)return null;
  for(var k=0;k<200;k++){var m=(lo+hi)/2;if(pvOf(fl,m)>cost)lo=m;else hi=m}
  return (lo+hi)/2;
}
function ovdpCalc(N,qty,price,c,f,days,comm,tax){
  var cost=price*(1+comm/100),fl=ovdpAfterTax(ovdpFlows(N,c,f,days),N,cost,tax),y=ytmOf(fl,cost),got=0;
  for(var i=0;i<fl.length;i++)got+=fl[i][1];
  return {ytm:y,paid:cost*qty,received:got*qty,income:(got-cost)*qty,coupons:f>0?fl.length:0,dep_equiv:y===null?null:y/0.77};
}
function ipotekaCalc(price,down,rate,years,scheme){
  var S=price*(1-down/100),n=Math.max(1,Math.round(years*12)),i=rate/100/12,bal=S,rows=[],total=0,interest=0;
  var ann=i?S*i/(1-Math.pow(1+i,-n)):S/n;
  for(var m=1;m<=n;m++){
    var pct=bal*i,body=scheme==='ann'?ann-pct:S/n;
    if(m===n)body=bal;
    var pay=body+pct;bal-=body;total+=pay;interest+=pct;
    rows.push([m,pay,pct,body,Math.max(0,bal)]);
  }
  return {loan:S,first:rows[0][1],last:rows[rows.length-1][1],total:total,interest:interest,down:price-S,rows:rows};
}
function yearlyOf(rows){
  var out=[];
  for(var k=0;k<rows.length;k+=12){
    var p=rows.slice(k,k+12),a=0,b=0,c=0;
    for(var j=0;j<p.length;j++){a+=p[j][1];b+=p[j][2];c+=p[j][3]}
    out.push([k/12+1,a,b,c,p[p.length-1][4]]);
  }
  return out;
}
"""

_UI_HEAD = """  function v(id){var x=parseFloat((document.getElementById(id).value||'').replace(',','.'));return isFinite(x)?x:0}
  function f(x){return Math.round(x).toLocaleString('uk-UA')+' ₴'}
  function p(x){return x===null?'—':(x*100).toFixed(2).replace('.',',')+'%'}
  function set(id,t){document.getElementById(id).textContent=t}"""

OVDP_JS = """<script>
(function(){
""" + K_MATH + _UI_HEAD + """
  function calc(){
    var r=ovdpCalc(v('o_nom'),Math.max(1,Math.round(v('o_qty'))),v('o_price'),v('o_cpn'),Math.round(v('o_freq')),v('o_days'),v('o_comm'),Math.min(v('o_tax'),99));
    set('o_ytm',p(r.ytm)); set('o_paid',f(r.paid)); set('o_recv',f(r.received)); set('o_inc',f(r.income));
    set('o_dep',p(r.dep_equiv)); set('o_n',r.coupons?String(r.coupons):'немає (дисконтна)');
  }
  [].forEach.call(document.querySelectorAll('#calc input'),function(i){i.addEventListener('input',calc);i.addEventListener('change',calc)});
  calc();
})();
</script>"""

IPO_JS = """<script>
(function(){
""" + K_MATH + _UI_HEAD + """
  function calc(){
    var sch=document.querySelector('input[name="i_sch"]:checked').value,
        r=ipotekaCalc(v('i_price'),Math.min(v('i_down'),99),v('i_rate'),Math.max(1,v('i_years')),sch),
        monthly=document.getElementById('i_month').checked;
    set('i_loan',f(r.loan)); set('i_first',f(r.first)); set('i_last',f(r.last)); set('i_over',f(r.interest));
    set('i_total',f(r.total+r.down));
    var rows=monthly?r.rows:yearlyOf(r.rows),h='';
    for(var k=0;k<rows.length;k++){var x=rows[k];h+='<tr><td>'+x[0]+'</td><td class="r">'+f(x[1])+'</td><td class="r">'+f(x[2])+'</td><td class="r">'+f(x[3])+'</td><td class="r">'+f(x[4])+'</td></tr>'}
    set('i_unit',monthly?'Місяць':'Рік'); document.getElementById('i_rows').innerHTML=h;
  }
  [].forEach.call(document.querySelectorAll('#calc input'),function(i){i.addEventListener('input',calc);i.addEventListener('change',calc)});
  calc();
})();
</script>"""


def _radio(name, value, label, checked=False):
    return (f'<label class="chk"><input type="radio" name="{name}" value="{value}"'
            f'{" checked" if checked else ""}> {label}</label>')


def CALCS(B):
    fld = B.fld
    return [
        {
            "slug": "ovdp", "name": "Калькулятор ОВДП",
            "title": "Калькулятор ОВДП: дохідність до погашення і дохід «на руки» — TradFi8",
            "h1": "Калькулятор ОВДП.",
            "lead": "Порахуйте дохідність державних облігацій до погашення: скільки заплатите, скільки купонів і номіналу отримаєте і яку ставку депозиту це нагадує.",
            "desc": "Калькулятор ОВДП онлайн: дохідність до погашення (YTM) за ціною купівлі, купоном і строком, дохід у гривнях, комісія брокера, податки. Порівняння з депозитом.",
            "form": f"""<div class="fields">{fld('o_nom','Номінал однієї облігації, ₴',1000,'1')}{fld('o_qty','Кількість облігацій, шт.',10,'1')}{fld('o_price','Ціна купівлі однієї облігації, ₴',1000,'0.01')}{fld('o_cpn','Купон, % річних від номіналу',16,'0.01')}{fld('o_freq','Купонів на рік (0 — дисконтна)',2,'1')}{fld('o_days','Днів до погашення',730,'1')}{fld('o_comm','Комісія банку чи брокера, %',0,'0.01')}{fld('o_tax','Податок з доходу, % (фізособам — 0)',0,'0.5')}</div>
    <div class="res res4"><div><b id="o_ytm"></b>дохідність до погашення, річних</div><div><b id="o_paid"></b>заплатите разом з комісією</div><div><b id="o_recv"></b>отримаєте купонами й номіналом</div><div><b id="o_inc"></b>чистий дохід</div></div>
    <p class="note">Купонних виплат до погашення: <b id="o_n"></b>. Щоб депозит дав стільки ж «на руки» після податків 23%, його ставка має бути ≈ <b id="o_dep"></b> річних.</p>""",
            "js": OVDP_JS,
            "body": """
<h2>Як рахує калькулятор</h2>
<p><strong>Дохідність до погашення</strong> (англ. <em>yield to maturity</em>, YTM) — це річна ставка, за якої всі майбутні виплати облігації (купони й номінал) у сьогоднішніх грошах дорівнюють ціні, яку ви платите. Калькулятор шукає цю ставку підбором: <em>ціна = Σ виплата / (1 + YTM)<sup>роки до виплати</sup></em>. Результат — ефективна річна ставка, тобто вже з урахуванням того, що купони приходять кілька разів на рік.</p>
<p>Купони вважаються рівномірними: за двох купонів на рік — кожні 182–183 дні, останній купон приходить разом із номіналом у день погашення. Точний графік виплат конкретного випуску є в оголошенні Мінфіну про розміщення та в застосунку банку.</p>
<p><strong>Ціна купівлі</strong> — сума, яку ви фактично платите за одну облігацію, разом із накопиченим купонним доходом (банк чи брокер показують її перед покупкою). Через накопичений купон ціна часто вища за номінал 1 000 ₴, і це нормально: перший купон поверне цю різницю.</p>

<h2>Приклад</h2>
<p>10 облігацій номіналом 1 000 ₴, купон 16% річних двічі на рік, до погашення 2 роки (730 днів), без комісії:</p>
<table>
<tr><th>Ціна купівлі</th><th class="r">Дохідність до погашення</th><th class="r">Чистий дохід</th></tr>
<tr><td>1 000 ₴ (за номіналом)</td><td class="r">16,64%</td><td class="r">3 200 ₴</td></tr>
<tr><td>Те саме з податком 23% (для порівняння з депозитом)</td><td class="r">12,70%</td><td class="r">2 464 ₴</td></tr>
</table>
<p>Чотири купони по 80 ₴ на облігацію дають 320 ₴, а на 10 облігацій — 3 200 ₴. Дохідність 16,64% більша за купон 16%, бо купон за перші пів року можна знову вкласти. Депозит мав би дати таку саму суму «на руки» за ставки приблизно 21,6% річних: з відсотків за вкладом утримують 23% податків.</p>
<p>Актуальну дохідність ОВДП на останніх аукціонах Мінфіну дивіться на сторінці <a href="/ovdp/">«ОВДП сьогодні»</a>.</p>

<h2>Податки й комісії</h2>
<ul>
<li><strong>Податки.</strong> За чинними нормами Податкового кодексу проценти й дисконт за державними облігаціями для фізичних осіб не оподатковуються ні податком на доходи, ні військовим збором. Тому в полі податку стоїть 0. Поле залишено, щоб порівняти облігацію з депозитом або порахувати інший випадок.</li>
<li><strong>Комісія.</strong> Банки й брокери можуть брати комісію за купівлю, за рахунок у цінних паперах чи за продаж до погашення. Вкажіть її у відсотках від ціни: навіть 1% на короткому строку помітно зменшує дохідність.</li>
<li><strong>Продаж до погашення.</strong> Калькулятор рахує дохід, якщо тримати облігацію до кінця. Якщо продати раніше, ціну визначить ринок, і вона може бути як вищою, так і нижчою.</li>
</ul>
<p>Як купити ОВДП крок за кроком — у статті <a href="/statti/yak-kupyty-ovdp/">«Як купити ОВДП»</a>. Що вигідніше — у статті <a href="/statti/depozyt-chy-ovdp/">«Депозит чи ОВДП»</a>.</p>
""",
            "faq": [
                ("Чому дохідність до погашення відрізняється від купона?",
                 "Купон рахують від номіналу, а дохідність — від ціни, яку ви заплатили. Якщо ціна вища за номінал, дохідність нижча за купон, якщо нижча — вища. Крім того, дохідність ефективна: вона враховує, що купони приходять кілька разів на рік."),
                ("Чи оподатковується дохід від ОВДП?",
                 "Для фізичних осіб — ні: за чинними нормами Податкового кодексу проценти й дисконт за державними облігаціями не оподатковуються ні податком на доходи, ні військовим збором. Тому за замовчуванням податок у калькуляторі — 0%."),
                ("Що таке дисконтна облігація?",
                 "Облігація без купонів: її купують дешевше за номінал, а в день погашення отримують повний номінал. Дохід — це різниця. У калькуляторі поставте 0 у полі «Купонів на рік»."),
                ("Чи підходить калькулятор для валютних ОВДП?",
                 "Так, якщо вводити всі суми в доларах чи євро. Дохідність буде у валюті облігації. Значки ₴ у результатах тоді читайте як валюту облігації."),
            ],
            "related": [("/ovdp/", "ОВДП сьогодні: дохідність на аукціонах"),
                        ("/statti/ovdp/", "ОВДП простими словами"),
                        ("/statti/depozyt-chy-ovdp/", "Депозит чи ОВДП")],
        },
        {
            "slug": "ipoteka", "name": "Іпотечний калькулятор",
            "title": "Іпотечний калькулятор: платіж, переплата і графік — TradFi8",
            "h1": "Іпотечний калькулятор.",
            "lead": "Порахуйте щомісячний платіж за іпотекою за ануїтетною і класичною схемою, переплату за весь строк і графік погашення за роками чи місяцями.",
            "desc": "Іпотечний калькулятор онлайн: перший внесок, ставка, строк, ануїтет або класична схема (платіж зменшується), переплата і графік платежів. Без реклами банків.",
            "form": f"""<div class="fields">{fld('i_price','Вартість житла, ₴',2000000,'10000')}{fld('i_down','Перший внесок, %',20,'1')}{fld('i_rate','Ставка, % річних',15,'0.1')}{fld('i_years','Строк, років',20,'1')}</div>
    <div class="radios" role="radiogroup" aria-label="Схема погашення">{_radio('i_sch','ann','Ануїтет — рівні платежі',True)}{_radio('i_sch','cls','Класична — платіж щомісяця зменшується')}</div>
    <div class="res res4"><div><b id="i_loan"></b>сума кредиту</div><div><b id="i_first"></b>перший платіж</div><div><b id="i_last"></b>останній платіж</div><div><b id="i_over"></b>переплата відсотками</div></div>
    <p class="note">Разом із першим внеском житло обійдеться в <b id="i_total"></b> (без страхування, оцінки й нотаріуса).</p>
    <h2 class="sched">Графік погашення</h2>
    <label class="chk"><input id="i_month" type="checkbox"> Показати помісячно</label>
    <div class="schedwrap"><table><thead><tr><th id="i_unit">Рік</th><th class="r">Платежі</th><th class="r">Відсотки</th><th class="r">Тіло кредиту</th><th class="r">Залишок боргу</th></tr></thead><tbody id="i_rows"></tbody></table></div>""",
            "js": IPO_JS,
            "body": """
<h2>Як рахує калькулятор</h2>
<p>Сума кредиту — вартість житла мінус перший внесок. Місячна ставка — річна, поділена на 12.</p>
<p><strong>Ануїтет</strong> — однаковий платіж щомісяця: <em>платіж = кредит × i / (1 − (1 + i)<sup>−n</sup>)</em>, де <em>i</em> — місячна ставка, а <em>n</em> — кількість місяців. На початку більша частина платежу йде на відсотки, а наприкінці — на тіло кредиту.</p>
<p><strong>Класична схема</strong> (диференційовані платежі): щомісяця ви повертаєте рівну частку тіла кредиту (<em>кредит / n</em>) плюс відсотки на залишок боргу. Перші платежі найбільші, потім вони зменшуються, а загальна переплата менша, ніж за ануїтету.</p>

<h2>Приклад</h2>
<p>Житло за 2 000 000 ₴, перший внесок 20% (400 000 ₴), кредит 1 600 000 ₴ на 20 років під 15% річних:</p>
<table>
<tr><th>Схема</th><th class="r">Перший платіж</th><th class="r">Останній платіж</th><th class="r">Переплата</th></tr>
<tr><td>Ануїтет</td><td class="r">21 069 ₴</td><td class="r">21 069 ₴</td><td class="r">3 456 472 ₴</td></tr>
<tr><td>Класична</td><td class="r">26 667 ₴</td><td class="r">6 750 ₴</td><td class="r">2 410 000 ₴</td></tr>
</table>
<p>Класична схема на старті дорожча на ≈5 600 ₴ на місяць, але за 20 років економить понад мільйон гривень відсотків. Ануїтет легше витримати в перші роки, і зазвичай саме його пропонують банки.</p>

<h2>Що врахувати, крім ставки</h2>
<ul>
<li><strong>Платіж і дохід.</strong> Банки дивляться, яку частку доходу родини забиратиме платіж. Залиште запас: зарплата може змінитися, а платіж — ні. Спершу варто мати <a href="/kalkulyatory/podushka/">фінансову подушку</a>.</li>
<li><strong>Додаткові витрати.</strong> Страхування житла й життя, оцінка, нотаріус, державне мито й разові комісії банку додають до вартості кредиту. Порівнюйте пропозиції за реальною річною ставкою, яку банк зобов'язаний вказати в договорі. Як її читати — у статті <a href="/statti/realna-stavka-kredytu/">«Реальна ставка кредиту»</a>.</li>
<li><strong>Фіксована чи плаваюча ставка.</strong> Якщо ставка прив'язана до облікової ставки НБУ чи індексу, платіж може змінитися. Див. <a href="/statti/oblikova-stavka/">«Облікова ставка НБУ простими словами»</a>.</li>
<li><strong>Дострокове погашення.</strong> Внесок понад графік зменшує або строк, або платіж. Більше економить зменшення строку.</li>
<li><strong>Державні програми.</strong> Пільгова іпотека (наприклад, «єОселя») має власні ставки й вимоги до позичальника та житла. Умови перевіряйте на офіційних ресурсах програми.</li>
<li><strong>Податкова знижка.</strong> Частину сплачених відсотків за іпотекою на перше житло можна повернути через податкову знижку. Див. <a href="/statti/podatkova-znyzhka/">«Податкова знижка»</a>.</li>
</ul>
""",
            "faq": [
                ("Що вигідніше: ануїтет чи класична схема?",
                 "За однакової ставки класична схема дає меншу переплату, бо борг зменшується швидше. Але перші платежі в ній вищі. Ануїтет дорожчий загалом, зате рівний платіж легше планувати. Порівняйте обидві схеми в калькуляторі."),
                ("Чи враховує калькулятор страхування й комісії?",
                 "Ні. Він рахує лише платежі за тілом кредиту й відсотками. Страхування, оцінка, нотаріус і разові комісії банку додаються окремо, тож реальна вартість кредиту буде вищою."),
                ("Чому сума в банку може відрізнятися?",
                 "Банки рахують відсотки за фактичною кількістю днів у місяці, можуть мати інший день платежу чи округлення. Калькулятор дає наближений результат для порівняння варіантів."),
            ],
            "related": [("/statti/realna-stavka-kredytu/", "Реальна ставка кредиту"),
                        ("/statti/kredytna-istoriia/", "Кредитна історія"),
                        ("/statti/podatkova-znyzhka/", "Податкова знижка")],
        },
    ]


CONV_CARD = ('<a class="card" href="/kursy-valyut/konverter/"><span class="tag">Калькулятор</span>'
             '<h2 class="ct">Конвертер валют</h2><p>Перерахуйте суму за офіційним курсом НБУ (40+ валют) або за курсом банків для долара і євро, з крос-курсами.</p></a>')


def build_extra(B):
    """Коротка адреса /kalkulyatory/konverter-valiut/ → /kursy-valyut/konverter/ (без дубля сторінки)."""
    path, target = "kalkulyatory/konverter-valiut", "/kursy-valyut/konverter/"
    title = "Конвертер валют за курсом НБУ"
    desc = "Конвертер валют за офіційним курсом НБУ і курсом банків — на сторінці «Конвертер валют онлайн»."
    url = f"{B.SITE}/{path}/"
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": url, "inLanguage": "uk",
          "isPartOf": {"@type": "WebSite", "name": "TradFi8", "url": B.SITE + "/"}}
    out = B.head(title, desc, url, ld, "website")
    out = out.replace('<meta name="viewport"', '<meta name="robots" content="noindex, follow">\n'
                      f'<meta http-equiv="refresh" content="0;url={target}">\n<meta name="viewport"', 1)
    out += f"""<main>
<div class="wrap">
  <h1>{B.esc(title)}</h1>
  <p class="lead">Конвертер валют — на сторінці <a href="{target}">«Конвертер валют онлайн»</a>. Відкриваємо її…</p>
  <p class="disc">Курси наведено довідково. Інформація має освітній характер і не є фінансовою порадою.</p>
</div>
</main>
{B.FOOTER}
</body>
</html>
"""
    B.write(path, out)
