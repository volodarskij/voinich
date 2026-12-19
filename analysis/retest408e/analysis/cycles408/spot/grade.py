"""Resolve the shuffled ratings. Preserve repeated windows with their own ids."""
from pick import *
from collections import defaultdict,Counter
import csv
NOTES={
1:('f38r.5','В одной строке рядом стоят kor и chey. Отражение меняет порядок.'),
4:('f49v.40','Первый штрих в chol, второй в chor на .42.'),
14:('f20v.6','Над отдельно стоящим s с .7 попало начало cheos.'),
17:('f29v.6','Буквы одной группы dchor, между ними o.'),
21:('f66r.41','У начала предполагаемой пары замкнутое o. Следом .42 и далее l.'),
26:('f57v.3','Позиции 16–17. Первый знак неясен. В исходной ориентации над вилкой виден иной штрих.'),
27:('f23v.5','Два shor на строках .5 и .6.'),
28:('f56r.3','Начало chokchol и последняя часть chor в строке ниже.'),
30:('f56r.16','Фрагменты конца kcharg и aiin на .17.'),
37:('f1r.22','Начало shokcheey. Над ch отдельная дуга.'),
43:('f30r.5','Фрагменты chory и chseeor с .6.'),
47:('f32r.2','В okchor это ch. В qokchor строкой ниже взят низ r.'),
52:('f49v.38','Фрагменты cheor и daiin из .40 слились после поворота.'),
59:('f66r.60','Верхняя часть из chees (IT cheer). Низ из lkar (IT ltar) в следующей строке.'),
62:('f29r.8','Вверху shosheky. Нижняя часть из qor на .9.'),
64:('f8r.16','Окончание dar и часть chaiin с .17.'),
66:('f2v.1','На двух строках видны pchor и shol.'),
69:('f8r.14','Части двух высоких составных знаков с .14 и .15.'),
71:('f1v','Дуги под основной частью растения, несколько рядов.'),
74:('f57v.3','Позиции 50–51. Первая форма бледная.'),
78:('f32r.2','Конец okchor перед началом sheor.'),
86:('f115v.19','Фрагменты lxor и lkeey со строки ниже.'),
90:('f7r.1','От shopchey и r на второй строке.'),
92:('f32v.9','Два отрывка из skey и chor на .10.'),
93:('f1r.11','Элементы составного знака в cphesaiin.'),
97:('f15v.1','Вверху ch из choiin. Внизу виден конец r на .2 перед aiin.'),
103:('f100r','Мелкие дуги на зелёной части растения.'),
107:('f66r.37','В столбце за этой парой стоит x.'),
108:('f57v.3','Позиции 33–34.'),
109:('f87r.15','Фрагмент cheol и низ yteeor на .16.'),
113:('f57v.3','Позиции 67–68.'),
118:('f88r.11','Конец ykeor и начало shy. Узнаются сразу две верхние дуги.'),
120:('f49r.19','Отдельное r перед cheey, порядок при отражении изменился.'),
130:('f8v.1','Фрагменты opcheaiin и shor со второй строки.'),
137:('f89r2.8','Конец cheor и начало sain у сгиба.'),
153:('f32v.4','Здесь chr с верхней дугой r. После него ещё chor.'),
161:('f24v.1','На сгибе рядом стоят части chocfhey и ckhor из следующей строки.'),
176:('f4v.13','Между двумя строками вблизи s и chy.'),
178:('f10r.8','Две строки, chor и shor.'),
184:('f1v','Дуги у растения, то же место, что на карточке 71.'),
188:('f100r','Зелёный лист с повторяющимися дугами, ср. 103.'),
193:('f49r.9','Стык в повторе shor shor ниже kshey.'),
209:('f85r2','Край фотографии и переплёта, видимых знаков здесь нет.'),
214:('f20v.5','Части fshodchy и shos из двух строк.'),
215:('f54v.4','Фрагменты chody и qokar из двух строк.'),
224:('f83v.33','В начале строки различается shey с верхним штрихом над ch.'),
233:('f1r.11','Конец es (IT cphodales) и daiin в строке ниже.'),
240:('f17r.10','Конец chear, рядом другой штрих снизу из otchol.')}
def grade():
    marks=[]
    for f in ['ratings','more']:
        with (H/(f+'.csv')).open() as g:
            for r in csv.DictReader(g):
                assert int(r['first'])==len(marks)+1
                marks.extend(r['judgments'].split())
    cards=rows('cards')+rows('extra_cards')
    assert len(cards)==len(marks)
    ranks=defaultdict(list)
    for r in rows('ranks')+rows('extra_ranks'):ranks[r['id']].append(r)
    floors={r['mode']:float(r['limit']) for r in rows('limits')}
    out=[];counts=[];seen=[];imgs={int(r['image'])-1006000:r['pages'] for r in read('images.tsv')}
    for i,(r,j) in enumerate(zip(cards,marks),1):
        assert i==int(r['id'])
        p=int(r['pilot'])
        ref=p-100 if p>100 else 0
        src='repeat' if ref else 'positive' if p==1 else 'negative' if p==-1 else 'other'
        a=sorted(ranks[str(i)],key=lambda t:(-floors[t['mode']],int(t['overall'])))
        rank=' '.join(t['mode']+'.'+t['overall'] for t in a)
        ge=' '.join(t['mode'] for t in a if float(t['score'])>=floors[t['mode']] and src=='other')
        address,note=NOTES.get(ref or i,('',''))
        if j in ('P','M'):assert address
        if address:assert address.split('.')[0] in imgs[int(r['page'])],(i,address,imgs[int(r['page'])])
        # Do not silently drop adjacent views from different runs.
        position=[float(r[k]) for k in ('x','y','u','v')]
        dup=next((k for k,g in seen if g['page']==r['page'] and g['kind']==r['kind'] and g['mirror']==r['mirror'] and separate(position,[float(g[u]) for u in ('x','y','u','v')])<18),0)
        if not dup:seen.append((i,r))
        out.append([i,src,'match' if j=='P' else 'review' if j=='M' else 'reject',j,rank,a[0]['score'],r['page'],r['mirror'],r['kind'],*[round(float(r[k]),2) for k in ('cx','cy','clockwise','span')],address,note,ge,ref,dup,'first' if i<=141 else 'more',int(j=='P' and not ref)])
    table('judgments','id source decision initial rank best page mirror kind x y angle width address note above repeated duplicate batch confirmed',out)
    for batch in ('first','more','both'):
        for src in ('other','negative','positive','repeat'):
            v=[r for r in out if r[1]==src and batch in ('both',r[-2])]
            if not v:continue
            counts.append([batch,src,len(v),len(set(r[6] for r in v)),sum(not r[-3] for r in v),*[sum(r[3]==ch for r in v) for ch in 'PMATO F'.replace(' ','')]])
    table('decisions','batch group n pages distinct P M A T O F',counts)
if __name__=='__main__':grade()

