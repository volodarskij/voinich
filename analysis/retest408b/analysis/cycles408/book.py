"""Russian illustrated reading. Markup, captions, and windows onto the supplied originals."""
from build import obj
from core import B,read,ROOT
from html import escape as esc
import re
M=obj()
D=M['additions'];O=M['owner'];C=M['cross']
Y='https://collections.library.yale.edu/catalog/2002046'
R='https://manuscriptroadtrip.wordpress.com/2024/09/08/multispectral-imaging-and-the-voynich-manuscript/'
T='https://www.voynich.nu/transcr.html'
Q='https://www.voynich.nu/q20/index.html'
W='https://www.voynich.nu/writing.html'
I='https://www.voynich.nu/software/ivtt/IVTFF_format.pdf'
L='https://la.wikisource.org/wiki/De_viribus_herbarum'
RIT='The Lazarus Project and The Chester F. Carlson Center for Imaging Science at Rochester Institute of Technology'
pages=[]
def ref(link,words):return '<a href="'+esc(link)+'">'+words+'</a>'
def ms(n):return f'<p class="tiny mt">Beinecke Rare Book &amp; Manuscript Library MS 408, {n} · {ref(R,RIT)}</p>'
def pic(v,aspect=None,caption=''):
    p,x,y,angle,span=v[:5]
    aspect=aspect or v[5]
    if p>300000:
        path,w,h,url=M['ms'][str(p)]
    else:
        row=M['files'][str(p+1006000)];path,w,h=row[:3]
        url='https://collections.library.yale.edu/iiif/2/'+str(p+1006000)+'/full/full/0/default.jpg'
    img=f'<img width="{w}" data-src="{esc(path)}" alt="{esc(re.sub("<[^>]+>","",caption) or "MS 408")}" data-span="{span}" data-x="{x}" data-y="{y}" data-angle="{angle}">'
    inner=f'<a class="pic" href="{esc(url)}"><div class="frame" style="aspect-ratio:{aspect}">{img}</div></a>'
    return '<figure>'+inner+'<figcaption>'+caption+'</figcaption></figure>' if caption else inner
def pg(label,foot,html):
    n=len(pages)+1
    pages.append(f'<article id="p{n}"><nav><span>{ref(Y,"BEINECKE MS 408")} &nbsp; / &nbsp; Войнич</span><span>{label}</span></nav><main>{html}</main><footer><span>{foot}</span><b>{n:02d} &nbsp; / &nbsp; @TOTAL@</b></footer></article>')
def numbers(*items):return '<div class="readnums">'+''.join(f'<div><b>{v}</b><small>{x}</small></div>' for v,x in items)+'</div>'
def tile(c,aspect,text):
    return '<div>'+pic(c,aspect)+f'<figcaption>{text}</figcaption></div>'
def trace(pairs):
    return '<div class="trace">'+''.join('<div>'+''.join(f'<span>{esc(s)}</span>' if i<len(t)-1 else f'<strong>{esc(s)}</strong>' for i,s in enumerate(t))+'</div>' for t in pairs)+'</div>'
def strokes():
    return ''.join(f'<div>{pic([76,x,y,0,span],"1.46")}<figcaption><b class="mono">{s}</b><br>{t}</figcaption></div>' for x,y,span,s,t in [(667,477,410,'fachys','запись 1, группа 1'),(1066,526,197,'ar','запись 1, группа 3'),(1865,495,295,'[cth:oto]res','запись 1, группа 7')])
pg('Чтение · 16 декабря 2026','Библиотека Бейнеке Йельского университета · MS 408, f1r',f"""
<h1>Что читается у Войнича</h1>
<p class="cover">По снимкам можно разобрать многие знаки, имя владельца и названия месяцев. Значение основного текста пока установить не удалось.</p>
{pic([76,1474,487,0,2030],6.82,'Первая строка рукописи. Нажмите на любой снимок в этом издании, чтобы открыть его источник.')}
<h3>С чего начинается книга</h3>
<div class="cap">f1r.1 &nbsp; · &nbsp; две транскрипции согласны в девяти группах</div>
<div class="worked" style="font-size:18px;">{M['stable']['f1r.1'][0].replace('·','<span class="warm">·</span>')}</div>
<p class="mt">Это запись знаков в системе EVA. Латинские буквы здесь условны. Сочетание <code>ch</code> может передавать одно начертание. Какими звуками его произносили, неизвестно. Точка отмечает место, где версии расходятся.</p>
<div class="third mt">{strokes()}</div>
<aside><b>Что стоит на месте точки</b>Такэси Такахаси прочёл <code>cthres</code>. Рене Зандберген и Габриэль Ландини допускают также <code>otores</code>. Различить эти варианты важно уже для подсчёта знаков. Перевести ни один из двух пока нельзя.</aside>
<div class="twos">
 <div><h4>Можно прочитать</h4><p class="sm t8">На с. 2 — весь первый лист с одной стороны. На с. 3, 5 и 6 — владельческая запись, календарь и несколько слов на полях.</p></div>
 <div><h4>Можно проверить</h4><p class="sm t8">На с. 4 и 7–13 показаны попытки чтения. Для каждой есть пример, на котором правило перестаёт работать.</p></div>
</div>
""")
entries=[r for r in read('reading.tsv') if r['page']=='f1r']
firm={(r['locus'],int(r['IT_group'])):r['EVA'] for r in read('aligned_words.tsv') if r['locus'].startswith('f1r.')}
def allfirst():
    z=[]
    for j,r in enumerate(entries,1):
        words=[]
        for i,w in enumerate(r['IT'].split(),1):
            t=firm.get((r['locus'],i))
            if t:assert t==w
            words.append(w if t else '<span class="uncertain">'+esc(w)+'</span>')
        cls='begin' if j in [7,11,22] else ''
        z.append(f'<div class="{cls}"><span class="num">{j:02d}</span>'+' '.join(words)+'</div>')
    return '<div class="lines">'+''.join(z)+'</div>'
pg('Транскрипция · f1r',ref(T,'Версии IT2a и ZL3b')+' &nbsp;·&nbsp; Полная параллельная запись в reading.txt',f"""
<h2>Первый лист, лицевая сторона</h2>
<p class="lead">Все 28 записей по версии Такахаси. Подчёркнуты группы, которые нельзя однозначно сопоставить с записью Зандбергена и Ландини.</p>
{allfirst()}
<aside><b>Как читать этот лист</b>Вопросительный знак занимает место неясного символа. Нумерация следует {ref(I,"разметке IVTFF")}. Отдельная запись иногда занимает только правую часть строки. На этом листе в двух версиях однозначно совпали {len(firm)} из {sum(len(r['IT'].split()) for r in entries)} групп Такахаси.</aside>

""")
pg('Владельческая запись · f1r','Сравнение с другими книгами владельца · '+ref('https://voynich.nu/extra/sinapius_books.html','Запись V6'),f"""
<h2>Кому принадлежала книга</h2>
<p class="lead">Под последней строкой видны следы стёртой надписи. Её можно прочитать благодаря многоспектральной съёмке 2014 года.</p>
{pic(O['yale'],6.4,'1 &nbsp; Обычная фотография Йеля. Слева вверху заметно отверстие в пергаменте.')}
<div class="mt">{pic(O['bottom'],5.1,'2 &nbsp; Обработка RIT. По отверстию легко найти то же место в начальном росчерке J.')}</div>
<div class="spread mt"><h3 style="margin:0"><i>Jacobj à Tepenecz</i></h3><span class="cap" style="margin:0">Нижнее поле</span></div>
<p class="t8">«[Книга] Якуба из Тепенца». Слово «книга» добавлено при переводе. Владелец книги и её автор могли быть разными людьми.</p>
<div class="twos mt" style="grid-template-columns:1.55fr 1fr">
 <div><p>{ref('https://pre1600ms.beinecke.library.yale.edu/docs/pre1600.ms408.HTM','Каталог Йеля')} даёт <i>Jacobi de Tepenecz</i>. По снимку я предпочитаю опубликованный Зандбергеном вариант с короткой <i>à</i>. У {ref(R,'Лизы Фейгин Дэвис')} также стоит <i>à</i>, а окончание имени передано как <i>i</i>.</p>
 <p class="sm">Снизу виден предполагаемый номер 19. См. сопоставление книг по ссылке ниже.</p></div>
 <div>{pic(O['number'],2.05,'3 &nbsp; Место под владельческой записью.')}</div>
</div>
<h3>Что видно в правом поле</h3>
<div class="twos" style="grid-template-columns:117px 1fr">
 <div>{pic([3000004,4140,2113,0,490],.76)}</div>
 <div><p>Латинские алфавиты стоят по бокам столбца со знаками Войнича. По предварительному чтению Дэвис, один алфавит сдвинут относительно другого на букву. Часть букв закрывает рисунок с оборота.</p>
 <p class="sm">Перед нами возможная попытка читателя подобрать ключ. Время её появления и связь с именем внизу из снимков не следуют. На соседней странице можно проверить одно применение таблицы.</p></div>
</div>
{ms('f1r')}
""")
def key_table():
    keys='abcdefghiklmnopqrstuxyz';rows='d a r an o in n c ch y l – – f s – – p – – t – –'.split()
    out=[]
    for title,items in [('Левый',keys),('Знак',rows),('Правый',keys[1:]+'a')]:
        out.append('<tr><td>'+title+'</td>'+''.join(f'<td style="padding:5px 1px;text-align:center">{x}</td>' for x in items)+'</tr>')
    return '<table class="mono" style="font-size:14px">'+''.join(out)+'</table>'
pg('Проверка · Подвижный алфавит','Таблица и все варианты · ALPHABET.md, wheel_fachys.tsv, twin_first.tsv',f"""
<h2>Как из <i>fachys</i> получаются два слова</h2>
<p class="lead">Если превратить столбцы на поле в таблицу сдвигов, одно решение кажется убедительным ровно до следующего слова.</p>
{key_table()}
<p class="sm t8">Это рабочая реконструкция. Прочерк означает пропуск. На десятом месте принято k, сочетания an и in считаются за знак, в конце условно замыкаем алфавит. При выборе между колонками группа <code>ar</code> дала бы <code>bc</code>, <code>bd</code>, <code>cc</code> или <code>cd</code>.</p>
<h3>Сдвигать букву после каждого знака</h3>
<p>Пронумеруем 23 буквы слева от 0 до 22. Прибавим к первой 3, а к каждой следующей на 10 больше. После 22 счёт продолжается с нуля. Сдвиги 3 и 10 подобраны по результату.</p>
<div class="mt">{trace([('f','o + 3','r'),('a','b + 13','p'),('ch','i + 0','i'),('y','k + 10','u'),('s','p + 20','m')])}</div>
<p class="mt">Вышло <code>rpium</code>. Ни одно из 1 058 сочетаний начала, шага и направления не даёт для <code>fachys</code> совпадения в словаре из 51 277 латинских словоформ. При чтении <code>y</code> как <code>i</code> вместо <code>k</code> тоже нет совпадений.</p>
<aside class="warn"><b>Одно послабление даёт выбор из 17 слов</b>Без строки <code>f</code> получим <code>?pium</code>. Подойдут <i>apium</i> и <i>opium</i>, оба есть в {ref(L,'одном латинском травнике')}. Первый вариант ставит знак <code>f</code> в строку <code>x</code>, второй — в <code>l</code>. Обе строки уже заняты.</aside>
<table class="mono"><tr><th>Правило</th><th>fachys</th><th>ykal</th><th>ar</th><th>ataiin</th></tr>
<tr><td>Начинать заново</td><td>apium / opium</td><td class="warm">n?bx</td><td>eq</td><td>elb?c</td></tr>
<tr><td>Продолжать счёт</td><td>apium / opium</td><td class="warm">r?fb</td><td>co</td><td>zfu?x</td></tr></table>
<p class="sm t8">В словаре нет ни одного слова, которое могло бы занять второе место в строке.</p>
<h3>Если разрешить любой старт для каждого слова</h3>
<p>На f1r больше всего совпадений дают обратный порядок и нулевой шаг. С этой настройкой на других страницах ZL подошли 1 764 из 9 923 групп. Из 199 случайных алфавитов 36 сработали не хуже. Нужные шаг и направление нашлись во всех 48 контрольных опытах с зашифрованной латынью.</p>
<p class="tiny t8">Длина от 4 до 12 единиц. Известны хотя бы четыре позиции. Искусственные образцы проверяют работу с готовыми номерами строк. IT даёт 1 855 из 10 341, не хуже в 40 из 199 опытов.</p>
""")
def calendar():
    blocks=[]
    for pgname,s,name,month,p,x,y,z,u,v,w,_ in M['cal']:
        blocks.append(f"""<div class="cell"><div>{pic([p,x,y,0,z],1)}</div><div>
        <p class="spread"><b>{s}</b><span class="tiny">{pgname}</span></p>
        <div class="sample">{pic([p,u,v,0,w],2.42)}</div><p><strong><i>{name}</i></strong> &nbsp; {month}</p></div></div>""")
    return '<div class="cal">'+''.join(blocks)+'</div>'
pg('Приписки · f70v2–f73v',ref(W,'Таблица чтений Зандбергена')+' &nbsp;·&nbsp; Порядок знаков, слева направо по рядам',f"""
<h2>Двенадцать помет, десять месяцев</h2>
<p class="lead">Латинские буквы добавлены позднее. Рядом с двумя Овнами дважды записан апрель. Два Тельца получили один и тот же май.</p>
{calendar()}
<p class="sm mt">Скобки показывают предполагаемое раскрытие сокращений. На f73v чтение декабря особенно неуверенное. На f72r2 и f72r3 сохранены необычные написания из таблицы Зандбергена. По языку этих приписок нельзя определить язык основной записи.</p>
""")
pg('Приписки · f4r, f49v, f116v','Латинские буквы, отдельные цифры и возможный немецкий текст',f"""
<h2>«Красный» и «тогда возьми»</h2>
<p class="lead">У трёх записей на полях разная степень ясности.</p>
<div class="twos" style="grid-template-columns:132px 1fr;align-items:center">
 {pic(D['rot'])}
 <div><div class="cap">f4r &nbsp; · &nbsp; рядом со стеблем</div>
 <h4><i>rot</i> &nbsp; «красный»</h4>
 <p class="t8">Буквы идут сверху вниз. {ref(W,"Рене Зандберген")} предлагает немецкое чтение. Возможно, это подсказка художнику. Участок стебля под буквами остался светлым.</p></div>
</div>
<hr>
<div class="twos" style="grid-template-columns:1fr 1.15fr">
 <div><div class="third">{''.join(pic(D[n],.54) for n in ('left','middle','right'))}</div><figcaption>f49v · три отрезка одной вертикальной колонки.</figcaption></div>
 <div><div class="cap">f49v &nbsp; · &nbsp; цифры 1–5</div>
 <h4>Первый ряд пронумерован</h4><p class="t8">Цифры отмечают порядковые места пяти знаков. Похожая последовательность повторяется ниже дважды, уже без цифр.</p>
 <p class="sm">Если рядом с первым знаком стоит 1, отсюда ещё не следует, что знак означает «один» в остальном тексте.</p></div>
</div>
<h3>Что можно перевести внизу f116v</h3>
{pic(D['nim'],5.98,'Правая часть нижней строки. Предположительно <i>so nim … mich</i>.')}
<p class="mt">Немецкое <i>so nim</i> можно передать как «тогда возьми». В {ref(Q,'чтении Рихарда Саломона')} дальше подразумевается «козье молоко». Для <i>mi(l)ch</i> он восполняет букву <i>l</i>. У {ref('https://www.voynich.ninja/printthread.php?page=11&amp;tid=4364'.replace('&amp;','&'),'Дэвис')} встречается осторожное <i>gas mich</i>.</p>
<div class="twos mt" style="align-items:center;grid-template-columns:1fr 1.25fr">
 <div class="third">{''.join(tile([3000000,x,y,0,176],1,s) for x,y,s in [(3193,1315,'Рядом l'),(4246,1317,'Место l?'),(4318,1317,'Рядом h')])}</div>
 <p class="sm">Проверены пять каналов в девяти положениях окна. Во всех 45 случаях след слабее каждого из шести высоких образцов. Это не исключает стёртую букву, слабые чернила или сокращение.</p>
</div>
{ms('f116v')}
""")

pg('Последний лист · f116v','Проверка формы · cross_diagnostic.tsv, ligature.tsv, cnn_answers.tsv',f"""
<h2>Крестик над словом</h2>
<p class="lead">В предпоследней строке один из крестиков поднят над остальными. Если отделить его от букв, можно предположить имя Мария.</p>
{pic(C['line'],8.25,'На последнем участке Жоржи Столфи читает <code>… morix + vix + abta + ma⁺ria +</code>.')}
<div class="twos mt">{pic(C['ma'],3.12,'Обычный снимок Йеля.')}{pic(C['rit'],3.12,'Обработка RIT, PSC.')}</div>
<h3>Чем перекрестие отличается от буквы</h3>
<p>Знак после <code>ma</code> поднят примерно на высоту буквы. Нижний штрих обрывается до середины строки. В {ref('https://simoneresearch.com/research/voynich/claims/ledger/page/f116v/','другой сверке')} знак включили в слово и получили чтение вроде <i>matira</i>.</p>
<p>Я проверил по 22 окружностям, разделены ли четыре плеча знака светлыми промежутками. На снимке Йеля это видно 16 раз подряд, у пяти соседних букв максимум 4. На двух обработках RIT — 19 и 4 раза. Сравнение предварительное.</p>
<div class="quads mt">{''.join(tile(C[n],1.93,s) for n,s in [('one','1 · marix (?)'),('two','2 · morix (?)'),('three','3 · ma⁺ria (?)'),('rival','4 · строкой выше')])}</div>
<p class="sm mt">Фрагменты <code>ri</code> в 1 и 2 — лучшие совпадения друг для друга во всех трёх представлениях. При поиске их общего рисунка среди трёх строк вариант 3 занял места 3, 5 и 129. На снимке Йеля ближе вариант 4. Я сохраняю плюс, но имя остаётся под вопросом.</p>
<h3>Две группы другим письмом</h3>
<div class="twos" style="grid-template-columns:230px 1fr;align-items:center">
 {pic(D['last'],2.95,'Слева · <code>[a:o]ror sheey</code>')}
 <p>Перед предполагаемым немецким отрывком на с. 6 стоят знаки Войнича. В ZL и у Столфи — <code>oror sheey</code>. У первой буквы заметен выступ справа внизу, возможна <code>a</code>. Вторая круглая буква перед <code>r</code> гораздо увереннее читается как <code>o</code>.</p>
</div>
{ms('f116v')}
""")
def similar():
    r=[('same','f104r.28','aror,sheey','В IT группы слиты. Запятая в ZL означает неуверенный пробел.'),
       ('other','f79v.39','sheey or or','Обе транскрипции дают две отдельные группы or.'),
       ('second','f76r.55','sheey or [a:o]r','В конце у ZL стоит ar, у IT — or.'),
       ('third','f112v.3','sheey or ar','Обе версии согласны в последней паре.')]
    return ''.join(f'<div class="twos mt" style="grid-template-columns:245px 1fr;align-items:center">{pic(D[t],3.52)}<div><div class="spread"><b>{addr}</b><code>{s}</code></div><p class="sm t8">{descr}</p></div></div>' for t,addr,s,descr in r)
pg('Похожие группы · f116v и четыре параллели','Основание проверки · reverse_pages.tsv, reverse_prediction.tsv',f"""
<h2>Можно ли читать справа налево?</h2>
<p class="lead">Похожая запись нашлась на четырёх страницах. Первое совпадение идёт в том же порядке, три других напоминают перестановку.</p>
{pic(D['end'],7.2,'f116v · [a:o]ror sheey. Чтобы получить обратный порядок групп, пришлось бы разделить [a:o]ror надвое.')}
{similar()}
<aside><b>Как проверить догадку</b>Если цепочка <code>sheey or</code> указывает на эту формулу, в других примерах после неё ожидается <code>or</code> либо <code>ar</code>. Если снять пробелы, в двух других местах на <b style="display:inline">f43v.11</b> идёт <code>air</code>, на <b style="display:inline">f86v3.13</b> — <code>sheey</code>. Не угадано ни одно продолжение.</aside>
<h3>Насколько устойчива первая буква</h3>
<p>При обучении пяти моделей я исключил проверяемые страницы и весь третий почерк. На 1 358 примерах третьего почерка средняя по двум классам точность различения <code>a</code> и <code>o</code> перед <code>r</code> составила 96,3%.</p>
<p class="sm t8">На обычном снимке первая буква f116v определена как <code>a</code> в 34 из 81 положения рамки. На пяти каналах RIT — в 35, 27, 29, 52 и 0 случаях. Вторая круглая буква дала <code>o</code> во всех положениях. Это повторные измерения одних чернил. Они не показывают вероятность расшифровки.</p>
{ms('f1r и f116v')}
""")
def tenrows():
    rows=''
    for i,r in enumerate(M['examples']):
        context=re.search(r'\[(.*?)\]',r['context'])[1]
        rows+=f"""<tr><td>{r['locus']}</td><td>{['Март','Апрель','Май','Июнь','Июль','Август','Сентябрь','Октябрь','Ноябрь','Декабрь'][i]}</td><td>{context}</td><td>{r['mapping']}</td><td><code>{r['target']}</code></td></tr>"""
    return '<table class="align"><tr><th>Адрес</th><th>Месяц</th><th>Отрезок</th><th>Замены</th><th>Выходит</th></tr>'+rows+'</table>'
pg('Проверка · Подстановка по месяцам','Ключ № 1 · ten_maps.tsv, ten_hits.tsv и tables_report.tsv',f"""
<h2>Десять месяцев одним ключом</h2>
<p class="lead">Можно подобрать таблицу, которая найдёт каждый месяц рядом с нужным знаком зодиака. Посмотрим, куда ещё она его поставит.</p>
<p class="mb">В версии Такахаси каждый знак заменяю одной или двумя буквами. Сочетания <code>ch</code>, <code>sh</code> и знаки с перекладиной считаю за единицу. Иду слева направо внутри записи IVTFF. Можно начать посреди группы и пересечь пробел. Пробелы здесь обозначены точками.</p>
{tenrows()}
<p class="sm mt">Это выбранные отрезки внутри более длинных записей. Слова из поздних помет упрощены. Например, <i>jong</i> передаётся как <i>iong</i>. Набор букв выбирался по этим же рисункам.</p>
<div class="twos mt">
 {pic(M['cr'][0],3.35,'f70v2.21 · <code>dai<b>r.sh</b>chey</code> даёт <i>mars</i>.')}
 {pic(M['cr'][1],3.35,'f71r.12 · <code>oteo<b>s.ockhe</b>y</code> даёт <i>aberil</i>.')}
</div>
<aside class="warn"><b>Повторные рисунки опровергают этот выбор</b>На другом Овне, f70v1.1, вместо ожидаемого апреля находится март. На втором Тельце, f72r1.12, вместо мая — октябрь. В зодиаке таблица даёт 11 подходящих вхождений и 18 ошибочных. Ни одно верное название не совпадает с целой группой или несколькими целыми группами.</aside>
<p class="sm">Первая строка книги под этим ключом начинается так — <code>aydeptab tiodng dma dbrdnonoue rseng</code>. Получить связный текст не удалось.</p>
""")

pg('Испытания · Перенос на другие рисунки','Расчёты · spellings.tsv, double_shuffles.tsv, shuffle_joint.tsv, forced.tsv',f"""
<h2>Куда исчезает апрель</h2>
<p class="lead">В приписках одно и то же название можно увидеть дважды. Подобранный по десяти месяцам ключ должен объяснить оба рисунка.</p>
<div class="twos">{pic(O['april1'],2.38,'f70v1 · первый Овен. Чтение <i>aberil</i>.')}{pic(O['april2'],2.38,'f71r · второй Овен. Чтение <i>aberil</i>.')}</div>
<p class="mt">После петли <i>b</i> дважды виден маленький поднятый знак. Ключ со с. 9 находит апрель в основном письме только на втором рисунке. Он зависит от чтения <code>ockhe</code> у Такахаси. В ZL здесь <code>ockhhy</code>.</p>
{numbers(('28','разных таблиц в IT при чтении сентября как septebr'),('264','в ZL при septeb, включая 4 со стыком кольца'),('0','таблиц, дающих названия на всех 12 рисунках'))}
<p>При смене транскрипции ни одна из 292 таблиц не сохранила все десять месяцев. Даже соединяя конец кольцевой надписи с её началом, прочесть все 12 помет не удалось.</p>
<h3>Сколько даёт свободный подбор</h3>
<p>Я 199 раз перемешал названия, сохраняя пары Овнов и Тельцов. Каждый раз заново подбирал таблицы. Ниже — число успешных попыток.</p>
<table class="digits mt"><tr><th>Правило поиска</th><th>Есть таблица</th><th>Есть 28 или больше</th></tr>
<tr><td>Только выбранный вариант IT</td><td>36</td><td>5</td></tr>
<tr><td>Все 24 исходных варианта</td><td>76</td><td>24</td></tr></table>
<p class="sm t8">Первые 24 варианта различают список названий, издание, направление и составные знаки. Перестановки не покрывают последующий расширенный поиск по 288 вариантам.</p>
<aside class="warn"><b>Цена двух обязательных замен</b>Во всех 28 таблицах IT знаки <code>q</code> и <code>t</code> дают <code>br</code>. В ясных строках вне зодиака нижняя граница — 33,9 таких пар на 1 000 букв. В {ref('https://universaldependencies.org/treebanks/fro_profiterole/index.html','старофранцузском корпусе PROFITEROLE')} — 0,84. Это возражение касается только данных таблиц и корпуса.</aside>
{ms('f70v1 и f71r')}
""")
def paired_table():
    out=''
    for i,rec in enumerate(M['blocks'][:2]):
        raw=rec['eva_forward']
        out+=f'<div class="mt spread"><b>{rec["locus"]}</b><span class="mono">{raw}</span><b>{rec["output"].upper()}</b></div>'
        out+=trace([(x,M['paired']['ZL'][x].upper() or '·') for x in raw[::-1]])
    return out
pg('Обе стороны одного листа · f73r и f73v','Сопоставление · fixed_readings.tsv, exchange_summary.tsv, anchor.tsv',f"""
<h2>Скорпион и Стрелец</h2>
<p class="lead">Второй пример выглядит ещё точнее. Два отрывка на одном листе дают названия знаков зодиака с историческими написаниями.</p>
<div class="twos">{pic(M['figs'][0],3.02,'f73r.22 · надпись у Скорпиона.')}{pic(M['figs'][1],3.02,'f73v.5 · надпись у Стрельца.')}</div>
<p class="mt">В {ref('https://ica.themorgan.org/manuscript/page/7/128487','каталоге Библиотеки Моргана')} для австрийской схемы около 1425 года, MS M.722, f. 18r, указаны <i>Scorpius</i> и <i>Sagitarius</i> с одной <i>t</i>. Берём отрезки ZL справа налево. На этот раз каждая буква EVA отдельна. Пропускаем <code>a i o</code>, отмеченные точками.</p>
{paired_table()}
<h3>Оставим ключ и сменим транскрипцию</h3>
<table><tr><th>Лист</th><th>Тот же отрезок в IT</th><th>Получено</th><th>Причина</th></tr>
<tr><td>f73r.22</td><td><code>cheydaiinqo<span class="warm">i</span></code></td><td>CORPIUS</td><td>Знак i пропущен</td></tr>
<tr><td>f73v.5</td><td><code>cheoraloke<span class="warm">d</span>alot</code></td><td>SARITARIUS</td><td>d даёт R вместо G</td></tr></table>
<aside><b>Ни одного из восьми оставшихся знаков</b>Поиск с первой таблицей не дал подходящих названий на других зодиакальных рисунках. Для неизвестных знаков даже разрешалось выбирать новые значения. Та же попытка с названиями Солнца и Луны на f68 тоже не дала результата.</aside>
<div class="twos" style="align-items:center">
 {pic(M['figs'][2],3.22,'f73v.5 · другое место той же надписи.')}
 <p class="sm">При отдельном подборе слева направо <code>ikchyytedar</code> даёт <i>Sagittarius</i>, а <code>ikchytedar</code> — <i>Sagitarius</i>. Подстановка с двумя <i>t</i> не объясняет <i>Scorpio</i> на обороте. Несколько красивых чтений требуют разных ключей.</p>
</div>
""")
def rims():
    rows=[('otaldy','f67r1.8','f70v2.17','Рыбы'),('oteey dar','f67r1.13','f73r.22','Скорпион'),('ykeeody','f67r1.16','f73v.18','Стрелец')]
    return ''.join(f'<div class="pairs">{pic(k[0],3.38)}<div class="mono"><b>{w}</b><br>{a} → {b}<br><span class="sm">{s}</span></div>{pic(k[1],3.38)}</div>' for k,(w,a,b,s) in zip(M['rays'],rows))
pg('Кольца · f67r1 и f69v','Проверки · rays_distance.tsv, scores.tsv, radial.tsv и local_predictions.tsv',f"""
<h2>Три совпадения на круге</h2>
<p class="lead">Отдельные надписи у лучей f67r1 действительно находятся в зодиаке. Можно ли по ним установить, откуда начинать отсчёт?</p>
<div class="spread cap"><span>Слева · лучи</span><span>Справа · зодиак</span></div>
{rims()}
<p class="sm">Поиск допускает различия в пробелах. В ZL первая и третья записи совпадают с целой подписью, вторая — с началом кольца у Скорпиона. Совпадение формы само по себе не доказывает тождество значения.</p>
<h3>Поворот не меняет расстояния</h3>
<p>Если дать Рыбам номер 1, у трёх подписей на лучах позиции 1, 6 и 9, а в зодиаке — 1, 9 и 10. У первой пары кратчайший путь по кругу занимает 5 шагов вместо 4. У двух других пар получаются 4 вместо 3 и 3 вместо 1.</p>
<aside><b>Из трёх совпадений можно совместить только одно</b>Проверены все 12 начал и оба направления. Более широкий поиск по шести круговым сериям допускает 288 совмещений. Из 19 999 случайных перестановок зодиака не хуже лучшего совпадения ZL сработало примерно 89%. Для IT — 79%.</aside>
<h3>Двадцать восемь позиций на f69v</h3>
<div style="display:grid;grid-template-columns:repeat(5,1fr);gap:8px">{''.join(tile(p,2.52,f'<b>{q}</b> · {v}') for p,q,v in zip(M['pipes'],['.5','.14','.18','.27','.29'],['okeody','okeod','okeod','oke[o:a]d','okeody']))}</div>
<p class="mt">У записей .14 и .18 одинаковые знаки <code>okeod</code>. Их разделяют четыре шага. При непрерывном цикле из семи дней эти позиции не могли бы обозначать один и тот же день недели. Это исключает только такое правило. У .27 возможна также <code>a</code>, результат от этого не зависит.</p>
<p class="sm t8">Первая из 28 подписей имеет адрес f69v.4. При сравнении пробелы сняты.</p>
""")

pg('Два письма · f66r и f116v','Точные соответствия · BRIDGE.md, bridge.tsv, bridge_omit.tsv',f"""
<h2>Пропущенные знаки меняют ответ</h2>
<p class="lead">Мог ли читатель вписать рядом перевод латинскими буквами?</p>
<div class="twos" style="grid-template-columns:1.55fr 1fr">
 {pic(D['caption'],2.26,'f66r · подпись над фигурой и помета слева.')}
 <div>{pic(D['german'],1.88,'f66r · увеличенный фрагмент.')}
 <p class="sm t8">{ref('https://www.voynich.nu/q08/index.html','Два спорных варианта')} — <i>der musdel</i> у Саломона и <i>der musmel</i> у Зандбергена.</p></div>
</div>
<h3>Чего не хватает в версии Такахаси</h3>
{pic(D['line66'],7.0)}
<div class="twos mt" style="grid-template-columns:1fr 2.5fr;align-items:center">
 {pic(D['daiin'],2.02)}
 <div><p class="worked">ZL &nbsp;otcheo,<span class="warm">daiin</span> chty ykees,cheg<br>IT &nbsp;otcheo &nbsp;&nbsp;&nbsp;&nbsp;&nbsp; chty ykchscheg</p>
 <p class="sm t8">Между <code>otcheo</code> и <code>chty</code> видны ещё знаки. Группу <code>daiin</code> отметили также Карриер, Гроув и Столфи.</p></div>
</div>
<h3>Попробуем прочитать <i>so nim</i> на f116v</h3>
<p>Сохраним пробел между двумя группами, показанными внизу с. 7. Каждому знаку разрешим постоянную замену любой длины, включая пропуск. Это лишь проба. Перед <i>so nim</i> на снимке видны и другие буквы.</p>
<div class="twos mt">
 <div class="piece"><h4><code>oror</code> не даёт <i>so</i></h4>
 <p class="sm t8">Здесь два раза подряд стоит <code>or</code>. Повторятся и результаты замены. В <i>so</i> буквы разные.</p></div>
 <div class="piece"><h4>А если <code>aror</code>?</h4>
 <p class="sm t8">Два <code>r</code> придётся пропустить. Латинскую <i>o</i> должен дать знак <code>a</code> или <code>o</code>. Оба есть на f66r, а в <i>der musdel</i> и <i>der musmel</i> нет буквы <i>o</i>.</p></div>
</div>
<aside class="warn"><b>Откуда без <code>daiin</code> берутся 55 решений</b>Пусть в <code>aror sheey</code> знак <code>a</code> даёт <i>so</i>, <code>sh</code> — <i>nim</i>. В версии IT заменим <code>k</code>, <code>s</code>, <code>g</code> на <i>der</i>, <i>mus</i>, <i>del</i>, всё остальное пропустим. Девять букв можно разделить на три части 55 способами, если допустить пустые части. Стоит вернуть хотя бы <code>a</code> из пропущенной группы, и все решения исчезают.</aside>
""")

pg('Испытания · Скрытые ответы','Опыты · BLIND.md, BLIND2.md, BLIND3.md и таблицы blind*_summary.tsv',f"""
<h2>Когда ключ действительно известен</h2>
<p class="lead">Какая часть проверки отличает сообщение от имитации? Для ответа я подготовил искусственные задачи со скрытыми ответами.</p>
<p>В надписи у рисунков я вставил названия месяцев в шифре. Нужно было прочитать ещё пять слов. Засчитывались лишь буквы, одинаковые во всех решениях.</p>
<h3>Первый набор · 120 задач</h3>
<table class="digits">
<tr><th>Что было заложено</th><th>Задач</th><th>Подошёл ключ</th><th>Прочитано строк</th></tr>
<tr><td>Одна буква на знак</td><td>24</td><td>24</td><td>0</td></tr>
<tr><td>Одна или две буквы</td><td>24</td><td>24</td><td>2</td></tr>
<tr><td>Два чередующихся алфавита</td><td>24</td><td>14</td><td>0</td></tr>
<tr><td>Свой ключ для каждого имени</td><td>24</td><td>14</td><td>0</td></tr>
<tr><td>Названия при чужих рисунках</td><td>24</td><td>14</td><td>0</td></tr></table>
<p class="sm t8">Два рисунка проверялись после подбора по остальным десяти. В последних двух строках 28 из 48 имитаций прошли проверку, хотя вставки и пять слов не были связаны единым ключом.</p>
<h3>Второй набор · 144 новые задачи</h3>
<p>Я потребовал, чтобы на обоих Овнах и на обоих Тельцах повторялись сами знаки названия. Этого оказалось мало. Ещё помогли две сильные подсказки об устройстве искусственного шифра. Разным знакам нужны разные замены, и каждая используемая буква должна встречаться как отдельная замена.</p>
{numbers(('20 из 48','новых строк прочитано полностью при этих подсказках'),('0 из 48','прошедших имитаций без общего ключа во втором наборе'),('0 из 24','прочитанных строк, если у одной буквы две формы знака'))}
<aside><b>Что вышло на самой рукописи</b>Есть четыре способа отложить одного Овна и одного Тельца. В двух случаях по IT нашлись таблицы для оставшихся десяти рисунков. Ни одна не прочла верно оба дополнительных месяца. Другие написания, иной порядок и шифр другого устройства этими опытами не исключаются.</aside>
<p class="sm"><b>Третий набор.</b> Без вставленных названий ключ к десяти месяцам нашёлся в 3 из 48 задач. Два отложенных рисунка отсеяли все три. На 48 образцах с настоящим шифром на искусственном фоне подсказки помогли полностью прочитать 14 строк.</p>
<p class="sm">Задачи, прогнозы и ответы разделены программно. Все части опыта подготовил один исследователь. Подсказки второго опыта выбраны после разбора первого.</p>
""")
def sources(title,*paras):
    return '<div class="refs"><h3>'+title+'</h3><div>'+''.join('<p>'+t+'</p>' for t in paras)+'</div></div>'
pg('Источники и границы результата','MS 408 &nbsp;·&nbsp; Наблюдения, вычисления и материалы для повторения',f"""
<h2>Как проверить чтение</h2>
<p class="lead">Совпадение транскрипций помогает установить форму. Значение требует отдельной проверки на новом примере.</p>
{sources('Оригиналы',f'Библиотека Бейнеке Йельского университета, {ref(Y,"MS 408, полная цифровая копия")}. Буква r означает лицевую сторону листа, v — оборот. Цифра после точки указывает на подпись, строку или её часть.',
 f'{ref(R,"Съёмка 2014 года и разбор Дэвис")}. Beinecke Rare Book &amp; Manuscript Library MS 408, f1r, f70v1, f71r, f116v. {RIT}.')}
{sources('Знаки',f'{ref(T,"IVTFF, ZL3b и IT2a")}. Рене Зандберген и Габриэль Ландини, Такэси Такахаси. Использованы также чтения из интерлинеара Ландини и Столфи. {ref(I,"Руководство по формату")}.',
 'Из 5 386 адресов 5 214 представлены в обеих версиях. Совпадения обязательны при всех оптимальных сопоставлениях и двух ценах замены. Так выделены 29 533 пары групп. Источники могут содержать общие ошибки.')}
{sources('Разметка', f'{ref("https://simoneresearch.com/research/voynich/explorer/limitations/","Voynich Explorer")} · Simone Systems Research. Ryan Allen, {ref("https://ryanallen.com/voynich/glyph-map.html","Voynich glyph map, ryanallen.com/voynich")}. The Voynichese Project, Л. Розанова и А. Темерев. Окна по приблизительным координатам, часть центров и повороты уточнены вручную. Разметка {ref("https://creativecommons.org/licenses/by/4.0/","CC BY 4.0")}.')}
{sources('Приписки',f'{ref(W,"Реестр дополнительных записей")} · {ref(Q,"История чтения f116v")} · {ref("https://voynich.nu/extra/sinapius_books.html","Книги Якуба из Тепенца")} · {ref("https://herculeaf.wordpress.com/2023/08/28/f116v-most-likely-readings-based-on-glyph-shapes/","Сравнение букв f116v")} · {ref("https://www.voynich.nu/data/beta/LSI_ivtff_0d.txt","Заметки Столфи")}.')}
{sources('Сопоставления', f'{ref("https://ica.themorgan.org/manuscript/page/7/128487","The Morgan Library, MS M.722")} · {ref(L,"De viribus herbarum")} и фрагменты Плиния, Цельса и Исидора, латинская Wikisource. Нормализованные выдержки из Wikisource под {ref("https://creativecommons.org/licenses/by-sa/4.0/","CC BY-SA 4.0")}. Список с редакциями в sources.tsv. {ref("https://github.com/UniversalDependencies/UD_Old_French-PROFITEROLE","UD Old French PROFITEROLE")} использован для подсчёта частот.')}
{sources('В комплекте','<b>index.html</b> открывает рукопись, поиск и таблицы. <b>reading.txt</b> показывает оба издания, <b>agreed.txt</b> сохраняет только согласованные группы. Файлы лежат в папке analysis/cycles408. Проверочные таблицы, исходный код и порядок запуска — там же, в README.md.')}
<aside><b>Какое свидетельство изменит результат</b>Помог бы длинный отрывок на двух письмах. По одной части можно вывести правило, для второй заранее записать продолжение и сверить с оригиналом.</aside>
""")

