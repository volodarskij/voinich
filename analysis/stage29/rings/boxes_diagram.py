"""Vector scatterplot of Explorer box centres. Credits in boxes_report.md and ../refs/NOTICE.md."""
from boxes import ARCH,DIR,center
from xml.sax.saxutils import escape
import zipfile,json
with zipfile.ZipFile(ARCH) as z:
    pg=json.loads(z.read('data/v1/folio/f73v.json'))
points={w[0]:w[2] for w in pg['words'] if w[1] in (4,21)}
labels={l[0]:l[3] for l in pg['lines'][5:21]}
def xy(box):
    x,y=center(box)
    return round(330+(x-1677)*.25,1),round(370+(y-1703.5)*.25,1)
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 748" width="1120" height="748" font-family="DejaVu Sans, sans-serif"><rect width="1120" height="748" fill="#fcfbf7"/>']
blue='#155f9b';orange='#b13b18';ink='#192e3c';muted='#53616a'
def text(x,y,label,font=17,color=ink,bold=False,anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" font-size="{font}" font-weight="{700 if bold else 400}" fill="{color}" text-anchor="{anchor}">{escape(label)}</text>')
def circle(x,y,r,c):
    svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
def segment(a,b,c,style=''):
    svg.append(f'<line x1="{a[0]}" x2="{b[0]}" y1="{a[1]}" y2="{b[1]}" stroke="{c}" stroke-width="1.8" {style}/>')
text(48,47,'f73v   Где повторяются две соседние подписи',26,ink,True)
text(49,78,'Центры рамок на диаграмме Стрельца. Показан наружный ряд фигур и две его границы.',16,muted)
for deg,t in [((330,106),'12'),((605,375),'3'),((330,656),'6'),((57,375),'9')]:
    text(*deg,t,15,muted,False,'middle')
for r in [155,247]:
    svg.append(f'<circle cx="330" cy="370" r="{r}" fill="none" stroke="#dde0de" stroke-width="1.5"/>')
for k in ['f73v.5.w2','f73v.5.w14','f73v.22.w10']:
    segment((330,370),xy(points[k]),blue if k.endswith('w2') else orange,'stroke-dasharray="5 5"')
for k,b in points.items():
    x,y=xy(b)
    color={'f73v.5.w2':blue,'f73v.5.w14':orange,'f73v.22.w10':orange}.get(k)
    circle(x,y,9 if color else 4.5,color or '#a1abb0')
for k,b in labels.items():
    x,y=xy(b)
    idx=k.split('.')[1]
    if idx in ['12','13','14']:
        circle(x,y,14,{'12':blue,'13':orange,'14':ink}[idx])
        text(x,y+4.8,idx,13,'white',True,'middle')
    else:
        svg.append(f'<rect x="{x-4.5}" y="{y-4.5}" width="9" height="9" rx="1" fill="{ink}"/>')
circle(330,370,4,ink)
text(668,145,'12   ykeody',22,blue,True)
text(668,181,'До повтора в наружной строке — 122°.')
text(668,209,'Обе транскрипции согласны в чтении.')
text(668,279,'13   oteody',22,orange,True)
text(668,314,'В наружной строке повтор в 18,6°')
text(668,341,'от подписи 13, но всего в 0,7° от 12.')
text(668,386,'Во внутренней строке повтор в 13,4°')
text(668,413,'от подписи 13 и в 9,9° от 14.')
text(668,458,'IT читает подпись 13 как okeody.',16,muted)
circle(676,534,5,'#a1abb0')
text(696,539,'Слова круговых строк',16)
svg.append(f'<rect x="671" y="558" width="10" height="10" fill="{ink}"/>')
text(696,568,'Подписи фигур',16)
text(668,609,'Цветом отмечены точные повторы ZL.',16,muted)
text(668,634,'Номера соответствуют строкам ZL.',16,muted)
segment((48,676),(1072,676),'#d3d8d6')
text(48,703,'Схема по машинной разметке. Simone Systems Research, Voynich Explorer 1.3.1 (CC BY 4.0).',13,muted)
text(48,725,'Ryan Allen, Voynich glyph map, ryanallen.com/voynich · Beinecke Rare Book and Manuscript Library, Yale University · ZL3b',13,muted)
svg.append('</svg>')
(DIR/'boxes_f73v.svg').write_text('\n'.join(svg))
