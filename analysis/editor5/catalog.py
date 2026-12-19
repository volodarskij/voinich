"""Concordance and requests for original Yale IIIF regions, no image processing."""
from sources import *
MEDIA=BASE/'atlas'/'yale'
EXTRAS=[
('44','new','f82v.5.w4','1603,622','tall','k','В слове qokedal узкая k с открытым просветом петли. По обеим шкалам она первая среди 283 k руки 2 на бифолии M3.','Этот ранг разделяет с ней вся начальная строка в более слабой форме. Двойного контура не видно.'),
('45','new','f111r.41.w5','1235,2358','frame','k','Старая рамка захватила части двух строк. После ограничения её нижним знаком из 820 других k по отдельным шкалам 673 и 760 стоят выше.','Пример ложного совпадения из-за координат.'),
('46','new','f65v.5.w6','2257,2680','tall','k','Все пять k в строке 5 близки по форме к образцам руки 5. По обеим шкалам это самая близкая из 203 k руки 3 на бифолии H2.','Обычный текст страницы. Изолированного изменения здесь не выделяется.'),
('47','new','f22v.1.w8','2445,498','above','.','Отдельная открытая дужка над o в последней группе qo’d. Слева похожая дужка над sh.','Здесь нет пометы corr?. Тот же способ записи в ZL у f50v.8 пресекает уверенную атрибуцию тёмного места как правки.'),
('48','new','f99r.16.w7','1583,945','above','.','Над соединением q и o короткий штрих. Заметен и длинный хвост другой строки справа. В предыдущей группе видна последовательность sheol.','У ZL и IT нет апострофа в qoeol. Датировка и функция короткого штриха неизвестны.'),
('49','new','f104v.27.w6','1441,1912','above','.','Над qo в qokchedy виден отдельный наклонный след. Перед ним три подряд sheol.','У ZL и IT нет апострофа. Это может быть точка или капля. Связь с sheol на других строках не повторилась.')]
ADDS={
13:('above','Два надстрочных знака в последней группе. В ZL стоят два апострофа.','Одной высоты недостаточно для различения обычной дужки и вставки.'),
49:('above','Открытая дужка над qo перед k. В ZL стоит апостроф.','У этой формы есть параллели без помет об исправлении.'),
56:('above','Небольшой отделённый штрих внутри группы с редкими знаками.','В ZL встречается апостроф, однозначного прежнего чтения нет.'),
133:('above','На f49r такое написание qo повторяется в трёх строках. Здесь хвостик предыдущего знака находится выше.','Графический вариант вероятен. Последовательность нанесения не видна.'),
417:('support','Сквозь отверстие видны два элемента другой строки.','Положение в межстрочье обманчиво. Точное совмещение оборота алгоритмом не подтверждено.'),
441:('support','Тёмный овал со светлым краем у внешнего поля.','С обратной стороны есть отверстие. У края листа совмещение менее надёжно.'),
442:('support','Сквозная прорезь между строками, видна с обеих сторон листа.','Проверочный пример для совмещения оборота.'),
444:('layout','Верхняя часть высокого знака t отделена от ножек.','Обычная составная буква может сработать в поиске как отдельный надстрочный знак.')}
def cases():
    cases=read(IN/'review.tsv')
    header=list(cases[0])
    cases.extend(dict(zip(header,a))for a in EXTRAS)
    for m in read(OUT/'above_review.tsv'):
        n=int(m['seq'])
        if n not in ADDS:continue
        kind,obs,lim=ADDS[n]
        xx,yy=round(float(m['cx'])),round(float(m['cy']))
        closest=min((w for w in words(m['line'])if w[2]),key=lambda w:max(0,w[2][0]-xx,xx-w[2][2]))
        cases.append(dict(zip(header,[str(50+list(ADDS).index(n)),'new',closest[0],f'{xx},{yy}',kind,'.',obs,lim])))
    rz={a['nearest']:a for a in read(OUT/'located.tsv')};zl={a['word']:a for a in read(OUT/'zl_marks.tsv')}
    rev={a['id']:a for a in read(OUT/'reverse.tsv')}
    for c in cases:
        wid=c['word'];q=word(wid);p=wid.split('.')[0];f=fol(p);i=c['id']
        a=zl.get(wid,{})
        if i=='23':a=zl['f24v.6.w4']
        if i=='01':
            c['kind']='support'
            c['observation']='Тёмный овал между ch и o совпадает с отверстием на f1r.23. Это видно при совмещении двух сторон листа.'
            c['limit']='Отверстие не датирует соседние штрихи. ZL ставит corr? после всей группы, и предмет сомнения не уточнён.'
        if i=='07':
            c['focus_xy']='2688,860'
            c['limit']='В f22v.1 встречается то же qo’d с открытой дужкой. Здесь над o плотная капля. Оба объяснения остаются возможными.'
        if i=='16':c['limit']+=' На обороте в этой области располагается окрашенная часть рисунка.'
        if i=='23':c['limit']='Возможна вставка, возможно изначальное расположение. ZL и IT меняют порядок s и a. По форме s пятая рука маловероятна в пределах данного теста.'
        if i=='47':c['limit']='Пометы corr? нет. Параллель даёт ещё одно объяснение для тёмного места в f50v.8.'
        key={'44':'A','45':'C','46':'B','47':'D','48':'P90','49':'P105','54':'U417','55':'U441','56':'U442'}.get(i,i)
        yield dict(**c,p=p,hand=f['hand'] or '?',sheet=f['bifolio'],eva=q[3],box=boxstr(q[2]),ZL=a.get('mark',''),ZL_word=a.get('word',''),RZ=rz.get(wid,{}).get('clip',''),reverse=key if key in rev else '',seq=next((str(k)for j,k in enumerate(ADDS)if str(j+50)==i),''))
def region(p,x,y,w,h):
    f=fol(p);l=max(0,min(int(x-w/2),f['width']-w));t=max(0,min(int(y-h/2),f['height']-h))
    return [l,t,l+w,t+h]
N_SAMPLES=['f65v.1.w4','f65v.2.w1','f58r.9.w8','f58v.7.w2','f94r.5.w1','f95v2.4.w1','f41v.3.w8','f48r.2.w1','f57r.9.w8','f66r.62.w9','f66v.4.w2','f66v.13.w3']
K_SAMPLES=['f4v.14.w3','f15r.14.w2','f13r.7.w2','f38v.4.w1','f82v.5.w4','f65v.5.w6','f111r.41.w5','f66v.1.w1','f66r.50.w9','f57r.3.w1','f41r.1.w3','f58r.21.w4','f94r.5.w8','f8r.2.w5']
PANELS={'best':('f66v',[864,357,2786,750]),'peer':('f57r',[289,170,2314,550]),'second':('f8r',[276,1039,2161,1595]),'herbal3':('f94r',[332,417,2294,841]),'plant':('f65v',[839,2205,2707,2863]),'opening':('f82v',[833,470,2521,819]),'wordpair':('f1r',[445,1748,1115,1986]),'fault':('f111r',[1013,2200,1525,2444]),
        'neighbours':('f104v',[711,1820,1755,2030]),'neighbours2':('f99r',[834,847,1882,1067]),'field':('f17r',[554,115,2094,364]),
        'inside':('f66r',[336,1004,1888,1325]),'parallel':('f58r',[523,709,2315,1044]),'other':('f41v',[649,2280,2619,2654]),
        'q50':('f50v',[2252,682,2800,1008]),'q22':('f22v',[2021,380,2569,706]),'f1recto':('f1r',[516,2500,790,2670]),'f1verso':('f1v',[2222,2503,2496,2673])}
def assets():
    def entry(id,p,b,who,x=None,y=None):
        return dict(id=id,p=p,hand=fol(p)['hand']or '?',sheet=fol(p)['bifolio'],sid=sid(p),word=who,xyxy=boxstr(b),
                    width=b[2]-b[0],height=b[3]-b[1],x=x if x is not None else '',y=y if y is not None else '',url=url(p,b))
    for c in read(OUT/'catalog.tsv'):
        p=c['p'];x,y=map(int,c['focus_xy'].split(','));b=region(p,x,y,518 if c['group']!='margin' else 738,222 if c['group']!='margin' else 278)
        yield entry('case'+c['id'],p,b,c['word'],x,y)
    for a in read(OUT/'reverse.tsv'):
        if a['use']=='0' and a['id'] not in ('U417','U441','10'):continue
        p=a['q'];x,y=int(a['X']),int(a['Y']);b=region(p,x,y,518,222)
        yield entry('rev'+a['id'],p,b,'',x,y)
    for id,(p,b) in PANELS.items():yield entry(id,p,b,'')
    signs=read(OUT/'glyphs.tsv')
    for ch,wids in [('n',N_SAMPLES),('k',K_SAMPLES)]:
        for i,w in enumerate(wids,1):
            t=next(r for r in signs if r['word']==w and r['g']==ch)
            a,b,c,d=ibox(t['box']);p=t['p']
            if w=='f111r.41.w5':a,b,c,d=1213,2332,1258,2387
            x,y=(a+c)//2,(b+d)//2
            yield entry(ch+str(i),p,region(p,x,y,166,106),w,x,y)
    for m in read(OUT/'plumes_text.tsv'):
        if m['src']=='ZL' and m['bare']=='qod':
            x,y,X,Y=ibox(m['box']);p=m['p'];x,y=(x+X)//2,Y-55
            yield entry('qod'+p,p,region(p,x,y,259,155),m['word'],x,y)
def make():
    write(OUT/'catalog.tsv',cases())
    req=list(assets());assert len(req)==len(set(r['id']for r in req))
    for a in req:
        x,y,X,Y=ibox(a['xyxy']);f=fol(a['p'])
        assert min(x,y)>=0 and X<=f['width'] and Y<=f['height'],a
    write(OUT/'regions.tsv',req)
    return req
if __name__=='__main__':print(len(make()))
