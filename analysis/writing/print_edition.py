"""Typeset the print companion. It uses the same narrative, sources and unchanged IIIF details."""
from build import *
import math,sys

IM={}
photos={}
for category in ('margins','qmarks','marks','rare','letters','sights'):
    for v in rows(category):
        photos[v['id']]=(v['image'],v['panel'],v['roi'])
for f in rows('fields'):
    photos['F'+f['sample']]=(f['source'],f['panel'] or f['side'],f['roi'])
for c in rows('clips'):
    photos[c['name']]=('yc_'+c['name']+'.jpg',c['panel'],c['roi'])
for b in rows('book'):
    photos[b['oid']]=(b['image'],b['title'],b['roi'])
for t in rows('thumbnails'):
    for p in t['panels'].split():photos.setdefault(p,(t['filename'],p,t['url']))
def im(k):
    return '<img src="data:image/jpeg;base64,'+IM[photos[k][0]]+'" alt="'+escape(photos[k][1])+'">'
def a(url,title):
    return '<a href="'+escape(url,quote=True)+'">'+title+'</a>'
def strip(spec,ht=140,cap='',tight=False):
    arr=spec.split()
    cols=[]
    for id in arr:
        fn,label,url=photos[id]
        cols.append('<div>'+a(url,'<div class="frame" style="height:'+str(ht)+'px">'+im(id)+'</div>')+
            '<div class="it">'+(id[1:]+' · ' if id[0]=='F' else '')+escape(label)+'</div></div>')
    return '<figure><div class="strip'+(' joined' if tight else '')+'" style="grid-template-columns:repeat('+str(len(arr))+',minmax(0,1fr))">'+''.join(cols)+'</div>'+('<figcaption>'+cap+'</figcaption>' if cap else '')+'</figure>'
def cite(key):
    s=SOURCES[key]
    return a(s['url'],'<sup>'+key+'</sup>')+' '
def chunks():
    out=[]
    for i,(title,part) in enumerate(PARTS):
        t=REF.sub(lambda m:cite(m[1]),part)
        value=markdown.markdown(t,extensions=['tables','extra'])
        els=re.findall(r'<(?:p|h3|ol|ul|table)>.*?</(?:p|h3|ol|ul|table)>',value,re.S)
        assert ''.join(els).replace('\n','')==value.replace('\n',''),(i,title)
        out.append(els)
    return out

def makebar():
    out=[]
    for label,va,m,col in [('Первая строка',175,204,''),('Вторая строка',17,204,' brown')]:
        out.append(f'<div class="line"><span>{label}</span><div><b class="{col}" style="width:{100*va/m}%"></b></div><b>{va} / {m}</b></div>')
    return '<figure class="bars">'+''.join(out)+'<figcaption>Обычные строки на каждой панели. Доля с EVA p или f по ZL3b, без составных cph и cfh. Сверка в top_check.tsv.</figcaption></figure>'

def timeline():
    def oneline(label,times,extra,cls=''):
        inside=''
        for seg in times.split():
            a,b=map(int,seg.split(':')[0].split('-'))
            inside+=f'<b class="{cls}" style="position:absolute;left:{(a-1300)/1.6}%;width:{(b-a)/1.6}%"></b>'
        return f'<div class="line"><span>{label}</span><div>{inside}</div><b>{extra}</b></div>'
    header='<div class="dates"><span>1300</span><span>1340</span><span>1380</span><span>1420</span><span>1460</span></div>'
    axis=''.join(oneline('f'+x['leaf'],x['ranges_95_4_AD_pct'],x['age_BP']+' ± '+x['sd_BP']+' BP') for x in rows('c14') if x['solvent']=='1')
    axis+=oneline('Объединение','1404-1438','516 ± 18 BP','brown')
    return '<figure class="bars">'+header+axis+'<figcaption>Календарные интервалы из отчёта. Полосы обозначают только границы диапазонов. Плотность внутри них неодинакова. '+cite('C14')+'</figcaption></figure>'
def makefolio():
    sheets=rows('sheets');marks=rows('qmarks')
    h='<p>В каждой строке пары перечислены от наружного сгиба к внутреннему. Зачёркнутые числа означают утрату. Ссылка в правом столбце ведёт к фотографии номера тетради. '+cite('LD26')+cite('PAGES')+cite('Y3')+'</p>'
    out='<table class="coll"><thead><tr><th>Тетрадь</th><th>Двойные листы</th><th>Знак</th></tr></thead><tbody>'
    for i in range(1,21):
        l=[x for x in sheets if int(x['quire'])==i]
        m=next((x for x in marks if int(x['quire'])==i),None)
        def pair(t):
            return '<span class="fold">'+'/'.join('<s>'+k+'</s>' if k in t['missing'].split(',') else k for k in t['key'].split('/'))+'</span>'
        out+='<tr><td>'+str(i)+'</td><td>'+' '.join(map(pair,l))+'</td><td>'+(a(m['roi'],m['panel']) if m else '—')+'</td></tr>'
    return h+out+'</tbody></table>'+strip('Q01 Q09 Q14 Q19 Q20',77,'Метки 1, 9, 14, 19, 20. Окончания и положение различаются.')
def labplate(low):
    items=[]
    for f in rows('fields')[low-1:low+9]:
        k=f['sample'];lab=next(v for v in rows('mccrone_eds') if v['id']==k)
        mark=''
        if f['width']:
            w=int(f['width'])*100/444;h=int(f['height'])*100/296
            mark=f'<i style="left:{50-w/2}%;top:{50-h/2}%;width:{w}%;height:{h}%;transform:rotate({-int(f["rotation_deg"])}deg)"></i>'
        page=f['panel'] or f['side']
        caption='<strong>'+k+' · '+page+'</strong><br>'+escape(lab['spot'])
        if k=='16':caption+='<br>Без привязки'
        elif k=='7':caption+='<br>Менее уверенно'
        elif f['locus']:caption+='<br>'+f['locus']
        items.append('<div class="labrow">'+a(f['roi'],'<div class="labpic">'+im('F'+k)+mark+'</div>')+
              '<div>'+caption+'<br>'+a(f['micro'] or lab['table_url'],'Источник ↗')+'</div></div>')
    return '<p>Рамка соответствует полю микроскопа, точка внутри него не указана. Общие кадры у проб 11 и 12, 17 и 18. Подпись и фотография ведут к разным источникам. '+cite('MC')+cite('MCm')+cite('Y3')+'</p><div class="labgrid">'+''.join(items)+'</div>'

def spectra(cols):
    h='<p>Массовая доля в процентах. Прочерк означает, что элемент в данной таблице не указан. Нажмите на номер спектра для перехода к скану. Привязка № 16 к месту на f116v не установлена. '+cite('MCa')+cite('MCb')+'</p>'
    out='<table class="eds"><thead><tr><th>Рис.</th>'+''.join('<th>'+k+'</th>'for k in cols)+'</tr></thead><tbody>'
    for v in rows('mccrone_eds'):
        out+=('<tr class="core">' if v['id'] in ['1','6','9','13'] else '<tr>')+'<td>'+a(v['eds_url'],v['fig'])+'</td>'+''.join('<td>'+(v[k+'_wt_pct'].replace('.',',') or '—')+'</td>' for k in cols)+'</tr>'
    return h+out+'</tbody></table><figcaption>Подсвечены четыре уверенно локализованные пробы основного текста. Таблица со значениями σ для каждого элемента доступна в HTML и в mccrone_eds.tsv.</figcaption>'

def sources_sheet(keys):
    return '<div class="refs">'+''.join('<div class="ref"><b>'+s['id']+'</b><section><strong>'+a(s['url'],escape(s['work']))+'</strong><br>'+escape(s['author']+' · '+s['date']+' · '+s['kind'])+'</section></div>' for s in (SOURCES[k]for k in keys))+'</div>'

def draft():
    els=chunks()
    log=[None,None];chapters=[]
    def add(i,start=0,end=None,header='',special=None):
        num=f'{i+1:02d}'
        if not start:chapters.append((num,PARTS[i][0],len(log)+1))
        label='Глава '+num+(' · продолжение' if start else '')
        out=''
        for j in range(start,len(els[i]) if end is None else end):
            if special and j in special:out+=special[j]
            out+=els[i][j]
        if special and -1 in special:out+=special[-1]
        log.append((label,header or PARTS[i][0],out))
    add(0,special={2:strip('f26r f47r f78r f86v3',157,'На этих панелях удалось сопоставить пробы № 1, 6, 9 и 13 с основным письмом. Для f86v3 показан весь кадр развёртки.')})
    add(1,0,4,special={3:strip('V17 V18 V21',145,'Растяжение кожи, остаток шва и проколы у разрыва.'),-1:strip('V19 V20',165,'Один дефект на двух сторонах. Детали рисунков учитывают положение отверстия.')})
    add(1,5,header='Что датировала Аризонская лаборатория',special={7:timeline()})
    add(2,0,6,special={3:strip('F1 F6 F9 F13',107,'Участки основного письма. Точное положение полей микроскопа показано в приложении.')})
    add(2,7,header='Что входило в чернила',special={12:strip('F15 F19 F20',104,'Цифры фолиации, метка тетради и латинская буква на поле.')})
    add(3,special={1:strip('F4 F10 F3 F11 F8',83,'Две синие области, две зелёные и один красно-бурый корень. Номера относятся к пробам.')})
    add(4,special={1:strip('V11 V12',136,'Зелёная краска в области номера и цветное пятно под строками. Вывод об очерёдности требует увеличения.')})
    add(5,special={3:strip('V24 V38',146,'На одной панели видны красная строка и красные группы по краю схемы.'),-1:strip('V34 V36 V37',130,'Кольца и радиальные надписи с разным направлением.')})
    add(6,0,4,special={-1:strip('H1k1 H2k1 H3k1 H4k1 H5k1',104,'Слева направо — примеры k у предполагаемых рук от 1 до 5.')+strip('H1iin1 H2iin1 H3iin1 H4iin1 H5iin1',104,'В том же порядке — варианты обратного росчерка в окончании iin.')})
    add(6,4,8,'Где расходятся почерк, цвет и класс текста',{4:strip('V29 V43',133,'Место предполагаемой смены руки и разные окончания в пределах одной страницы.')})
    add(6,9,header='Проверка почерков по форме',special={-1:strip('H1f1 H2f1 H3f1 H4f1 H5f1',110,'Знак EVA f в руках 1–5. Выбранные изображения иллюстрируют признаки, а не определяют атрибуцию.')})
    add(7,0,7,special={5:makebar()})
    add(7,8,header='Как оставляли место для рисунка',special={8:strip('V25 V39',163,'Обычные строки обходят стебель. У f65v абзацы сдвинуты к середине.'),9:strip('f88v f105r',135,'Фрагменты с ровным левым столбцом и коротким дополнительным рядом. Порядок их нанесения не установлен.')})
    add(8,special={3:strip('M39 M40 R14',72,'Две разные пометы на f112r.1 и возможное fe на f103r.8.')})
    add(9,special={5:strip('Q01 Q09 Q14 Q20',91,'Сравните начертания номеров тетрадей 1, 9, 14 и 20.')})
    add(10,0,7,special={1:strip('V01 V02',207,'Два фрагмента у сгиба 78/81. В нынешней книге между ними вложен двойной лист 79/80.',True)})
    add(10,8,14,'Проверка порядка на двух транскрипциях',{9:strip('V27 V28',114,'Два необычных начала строки. Предложенные первые страницы из таблиц 15 и 14.')})
    add(10,15,header='Можно ли узнать вторую половину?',special={16:strip('f26r f29v f30v f31v f32v',120,'Пример выбора по тексту. В обеих транскрипциях для f26r первой оказывается настоящая пара f31v.')})
    add(11,0,7,special={3:strip('A03 A07 A09 A45',105,'Гипотеза о названиях цветов опирается на отдельные, местами плохо различимые буквы.'),6:strip('A31 A32 A34 A36 A42',90,'Часть названий месяцев, от марта до декабря.')})
    add(11,8,header='Приписки и владельческие записи',special={9:strip('A14 A23 A46',135,'В верхнем поле f17r, у нижнего края f66r и на f116v соседствуют разные виды письма.'),-1:strip('A01 A02',150,'Правая колонка и след владельческого имени. Для изучения слабых букв нужны также кадры RIT.')})
    add(12)
    add(13)
    add(14)
    extra=[
        ('Карта тетрадей',makefolio()),
        ('Места отбора · № 1–10',labplate(1)),
        ('Места отбора · № 11–20',labplate(11)),
        ('Состав частиц · 1 из 2',spectra([x['symbol']for x in rows('elements')[:10]])),
        ('Состав частиц · 2 из 2',spectra([x['symbol']for x in rows('elements')[10:]]))]
    for j,(title,body) in enumerate(extra,1):
        chapters.append(('A'+str(j),title,len(log)+1))
        log.append(('Приложение · '+str(j),title,body))
    chapters.append(('И','Публикации и открытые данные',len(log)+1))
    keys=list(SOURCES)
    for n in range(0,len(keys),13):
        log.append(('Реестр · '+str(n+1)+'–'+str(min(n+13,len(keys)))+' из '+str(len(keys)),'Публикации и открытые данные',sources_sheet(keys[n:n+13])))
    toc=''.join(a('#pg'+str(page),'<span>'+no+'</span><span>'+escape(title)+'</span><b>'+str(page)+'</b>') for no,title,page in chapters)
    log[0]=('Библиотека Бейнеке · Йельский университет','Как писали<br>манускрипт Войнича',
            '<div class="subtitle">Пергамен, чернила, почерки и сборка книги</div><div class="front">'+a(photos['V25'][2],im('V25'))+'</div>'+
            '<figcaption>f26r · Письмо по обе стороны развилки растения</figcaption><div class="coverline">Досье о создании рукописи MS 408<br>15 декабря 2026 года</div>')
    log[1]=('Навигация','Содержание','<div class="toc">'+toc+'</div><p class="side">Ссылки в оглавлении переходят к главам. Коды в тексте и названия в реестре открывают интернет-источники. Нажмите на фотографию, чтобы открыть соответствующий фрагмент Йеля. Все иллюстрации взяты из MS 408. Подробные таблицы и поиск собраны в автономном HTML-атласе.</p>')
    html=[]
    for number,(label,title,body) in enumerate(log,1):
        top=a('#pg2','MS 408 &nbsp; / &nbsp; '+label)
        kind='cover' if number==1 else ('works' if label.startswith('Реестр') else '')
        html.append(f'<section class="page {kind}" id="pg{number}"><header>{top}<span>ВОЙНИЧ</span></header>'+
            f'<main><div class="inner"><h1>{title}</h1>{body}</div></main><footer><span>Beinecke Rare Book and Manuscript Library, Yale University, MS 408</span><b>{number} / {len(log)}</b></footer></section>')
    return '<!doctype html><html lang="ru"><meta charset="utf-8"><title>Как писали манускрипт Войнича · MS 408</title><style>'+(HERE/'print_edition.css').read_text()+'</style><body>'+''.join(html)+'</body></html>'

if __name__=='__main__':
    IM.update(imagery(ROOT/(NAME+'.html')))
    Path(sys.argv[1]).write_text(draft(),encoding='utf-8')
