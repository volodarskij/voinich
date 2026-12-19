"""Numerical audit of existing manuscript images. All rectangles are x,y,width,height."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,sys,hashlib,heapq
ROOT=Path(__file__).resolve().parent
A=ROOT.parents[1]
sys.path.insert(0,str(A/'stage30'))
sys.dont_write_bytecode=True
import iv
# IVTFF ZL locus, token, reading, word viewport, optional neck viewport, marker x.
CONTEXT={'f82r':(290,1890,1700,2200),'f76v':(1130,530,2280,1540),'f105r':(250,1220,1400,1510),'f81r':(428,900,1440,1200),'f26r':(266,960,1030,1190),'f56r':(845,396,1330,612)}
ROIS=[
('f82r.25',2,'qoesedy',(432,2039,218,78),(545,2058,25,17),553),
('f82r.24',4,'sal',(925,1989,158,78),(970,2006,25,17),976),
('f82r.26',5,'ches',(1122,2110,153,78),(1220,2130,33,19),1235),
('f82r.25',4,'sheedy',(850,2050,205,78),(881,2072,25,17),890),
('f82r.1',1,'qosheedy',(303,397,228,78),(398,423,25,17),408),
('f81r.6',3,'eses',(663,1050,143,78),(704,1079,25,17),716),
('f81r.6',3,'eses',(663,1050,143,78),(768,1080,25,17),784),
('f26r.10',1,'shese',(325,1080,152,78),(426,1120,25,17),436),
('f76v.6',4,'qoeeedy',(1244,623,204,78),None,1363),
('f76v.17',7,'qoeeedy',(1966,1432,214,78),None,2074),
('f105r.14',2,'qoeeedy',(544,1388,202,78),None,649)]
def path_threshold(im,b,diagonal):
    x,y,w,h=b
    p=im.convert('L').load()
    q=[(p[a,y],a,y) for a in range(x,x+w)]
    heapq.heapify(q)
    seen=set()
    while q:
        d,i,j=heapq.heappop(q)
        if (i,j) in seen:continue
        if j==y+h-1:return d
        seen.add((i,j))
        for u in range(max(x,i-1),min(x+w,i+2)):
            for v in range(max(y,j-1),min(y+h,j+2)):
                if not diagonal and u!=i and v!=j:continue
                if (u,v) not in seen:heapq.heappush(q,(max(d,p[u,v]),u,v))
def save(name,lines):
    with (ROOT/name).open('w',encoding='utf-8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows(lines)
def get():
    src={r[0]:r for r in csv.reader((A/'stage38/originals.tsv').read_text().splitlines(),delimiter='\t')}
    pages={}
    for key in CONTEXT:
        f=key.split('.')[0]
        if f in pages:continue
        img=A/f'stage38/cache/{f}.jpg'
        assert hashlib.sha256(img.read_bytes()).hexdigest()==src[f][-1]
        pages[f]=Image.open(img).convert('RGB')
    save('sources.tsv',[['folio','url','width','height','sha256']]+[[f,*src[f][3:]] for f in pages])
    hits=[['edition','locus','n','word','hand']]
    for edition in ('ZL','IT'):
        rows={r.name:r for r in iv.read(edition) if r.kind.startswith('P')}
        if edition=='ZL':
            for key,n,w,*_ in ROIS:assert rows[key].words[n-1]==w
        for key,r in rows.items():
            for n,w in enumerate(r.words,1):
                if 'ese' in w or w=='qoeeedy':hits.append([edition,key,n,w,r.hand])
        for w in ('qoesedy','qoeeedy','ese'):
            print(edition,w,sum(e==edition and (item==w if w!='ese' else w in item) for e,_,_,item,_ in hits))
    save('words.tsv',hits)
    table=[['locus','n','word','x','y','w','h','x_mark','x_neck','y_neck','w_neck','h_neck','threshold8','threshold4']]
    for key,n,w,box,b,m in ROIS:
        im=pages[key.split('.')[0]]
        values=([*b,path_threshold(im,b,True),path_threshold(im,b,False)] if b else ['']*6)
        table.append([key,n,w,*box,m,*values])
        print(key,w,*values)
    save('regions.tsv',table)
    for f,box in CONTEXT.items():
        pages[f].crop(box).save(ROOT/(f+".png"))
    return pages

def panel(pages):
    """Contact sheet of source pixels at integer zoom. Marks outside the images only."""
    from functools import lru_cache
    @lru_cache(None)
    def font(n,bold=False):
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',n)
    paper='#f8f6f1'; ink='#132f35'; accent='#943c20'; note='#45565f'
    pic=Image.new('RGB',(1490,1778),paper)
    d=ImageDraw.Draw(pic)
    def text(x,y,s,n=24,c=ink,bold=False):
        d.text((x,y),s,font=font(n,bold),fill=c,anchor='lt')
    def image(i,x,y,k):
        key,n,w,(a,b,c,h),neck,m=ROIS[i]
        page=pages[key.split('.')[0]]
        patch=page.crop((a,b,a+c,b+h))
        pic.paste(patch.resize((c*k,h*k),Image.Resampling.NEAREST),(x,y))
        mark=x+(m-a)*k
        d.polygon([(mark-9,y-14),(mark+9,y-14),(mark,y-2)],fill=accent)
        if i==5:
            mark=x+(ROIS[6][-1]-a)*k
            d.polygon([(mark-9,y-14),(mark+9,y-14),(mark,y-2)],fill=accent)
    def rule(y):d.line((50,y,1440,y),fill='#b9c3be',width=2)
    text(50,34,'f82r    /    Крючок над средней дугой',42,ink,True)
    text(50,103,'f82r.25 · слово 2      qoesedy',26,accent,True)
    image(0,50,154,4)
    text(965,113,'Что видно на снимке',27,ink,True)
    for j,s in enumerate(['Узкая перемычка связывает','верхний завиток с дугой.','Её видимость зависит от того,','какие пиксели считать тёмными.']):
        text(965,157+j*32,s,24,note)
    text(965,312,'Порог яркости',22,ink,True)
    for j,limit in enumerate((130,155)):
        x=965+j*222
        a,b,c,h=ROIS[0][4]
        m=pages['f82r'].convert('L').crop((a,b,a+c,b+h)).point(lambda p:0 if p<=limit else 255)
        pic.paste(m.resize((c*6,h*6),Image.Resampling.NEAREST),(x,350))
        text(x,466,('130  ·  разрыв','155  ·  связь')[j],21,accent,True)
    rule(508)
    text(50,527,'Тот же лист',31,ink,True)
    text(810,527,'Дуги и крючки на других листах',31,ink,True)
    rows=[(1,5),(2,7),(4,8),(3,9),(None,10)]
    labels=['','sal   ·   строкой выше','ches   ·   строкой ниже','sheedy   ·   в той же строке','qosheedy   ·   в IT qocseedy','eses   ·   два крючка','','shese   ·   сочетание ese','qoeeedy   ·   рука 2','qoeeedy   ·   рука 2','qoeeedy   ·   рука 3']
    for j,pair in enumerate(rows):
        for x,i in zip((50,810),pair):
            if i is None:continue
            key,n,w,box,b,m=ROIS[i]
            y=586+j*222
            text(x,y,f'{key} · {n}',22,accent,True)
            text(x+175,y,labels[i],22,ink)
            image(i,x,y+42,2)
    text(50,1508,'Треугольники отмечают место сравнения.',23,ink,True)
    text(50,1552,'Масштаб сверху ×4, в таблице ×2.',23,note)
    text(50,1590,'Маски справа вверху показывают только',23,note)
    text(50,1628,'участок перемычки размером 25 × 17 пикселей.',23,note)
    rule(1700)
    text(50,1720,'Yale University Library  ·  Beinecke MS 408    /    Нумерация ZL    /    Порядок нанесения чернил по снимку не установлен.',21,note)
    pic.save(ROOT/'compare.png')
if __name__=='__main__':panel(get())
