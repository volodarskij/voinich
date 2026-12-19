"""View unmodified local images with a 100 px grid, in photographic order."""
from joins import META
from loci import BASE, table
import csv
PAGES=[p for p in META if META[p]['quire']=='T' and p!='f116v']
# Start of photographic strip. No paragraph segmentation used for stars.
START=[80,300,70,160,20,130,40,220,10,205,20,220,10,190,0,290,0,150,0,250,0,164,0]
W=460
S=.5


def main():
    marks=BASE/'markers.tsv'
    stars=[]
    if marks.exists():stars=list(csv.DictReader(marks.open(),delimiter='\t'))
    template="""<!doctype html><meta charset="utf-8"><title>MS 408 · Поля</title>
    <style>
    body{margin:0;color:#132f42;background:#fafafa;font:12px monospace}
    section{display:flex;width:max-content;padding-bottom:5px}
    article{width:268px;margin-right:2px}
    h3{margin:0;text-align:center;padding:4px;font-size:15px}
    div{overflow:hidden;position:relative;margin-left:35px}
    img,i,b,s,u,span{position:absolute}
    i{border-top:1px solid #08588952;width:100%;left:0;pointer-events:none}
    b{border-left:1px solid #08588952;height:100%;top:0;pointer-events:none}
    aside{position:relative}
    s{left:0;transform:translateY(-50%);text-decoration:none}
    u{font-weight:bold;font-size:11px;top:8px;transform:translateX(-50%);background:#fafafacf;text-decoration:none}
    span{border:1px solid #007381;border-radius:50%;width:18px;height:18px;color:#0b455c;transform:translate(-50%,-50%);font-weight:bold;box-shadow:0 0 0 1px #fff9}
    span em{font-style:normal;position:absolute;left:25px;background:#fff9;padding:0 2px}
    span.red{border-color:#9c1b09;color:#7e2115}
    body.off span{display:none}
    body.clean b,body.clean i,body.clean s,body.clean u{display:none}
    </style>
    <body class="off"><button onclick="document.body.classList.toggle('off')">Метки</button>
    <button onclick="document.body.classList.toggle('clean')">Координаты</button>
    Beinecke Rare Book and Manuscript Library, Yale University · MS 408. Абсолютные координаты исходного снимка."""
    for k in range(0,len(PAGES),5):
        body='<section id="g'+str(k//5)+'">'
        for p,start in list(zip(PAGES,START))[k:k+5]:
            if p=='f112v':start=435
            w=int(META[p]['width']);h=int(META[p]['height'])
            body+=f'<article><h3>{p} · {start}—{start+W}</h3><aside>'
            for y in range(100,h,100):body+=f'<s style="top:{y*S}px">{y}</s>'
            body+=f'<div style="width:{W*S}px;height:{h*S}px">'
            body+=f'<img alt="{p}" src="../stage38/cache/{p}.jpg" style="left:{-start*S}px;width:{w*S}px">'
            for y in range(100,h,100):body+=f'<i style="top:{y*S}px"></i>'
            for x in range(100,start+W,100):
                if x<start:continue
                body+=f'<b style="left:{(x-start)*S}px"></b>'
                for y in [10,590,1190,1750]:
                    body+=f'<u style="left:{(x-start)*S}px;top:{y}px">{x}</u>'
            for r in stars:
                if r['page']!=p:continue
                x=float(r['x']);y=float(r['y'])
                cls='red' if r['class']=='1' else ''
                body+=f'<span class="{cls}" style="top:{y*S}px;left:{(x-start)*S}px"><em>{r["number"]}</em></span>'
            body+='</div></aside></article>'
        template+=body+'</section>'
    (BASE/'mark_rulers.html').write_text(template,encoding='utf8')


if __name__=='__main__':main()
