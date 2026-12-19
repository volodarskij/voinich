from interline import *
def recheck():
    src=read(OUT/'above.tsv')
    sel=[];test=[]
    for r in src:
        p=r['p'];f=fol(p)
        li=next(i for i,l in enumerate(f['lines']) if l[0]==r['line'])
        x,y,X,Y=ibox(r['box']);cx=(x+X)/2;cy=(y+Y)/2;h=float(r['xh'])
        draw=any(q[2][0]<cx<q[2][2] and q[2][1]<cy<q[2][3] for q in f['regions'])
        same=[(j,g,b,t) for j,g,b,t,*_ in f['glyphs'] if b and f['words'][j][1]==li]
        under=[(g,t)for j,g,b,t in same if b[0]-.9*h<=cx<=b[2]+.9*h]
        above=[g for j,g,b,t,*_ in f['glyphs'] if b and f['words'][j][1]!=li and b[0]-.8*h<cx<b[2]+.8*h and b[1]-.1*h<cy<b[3]+.25*h]
        reason='once' if int(r['stable'])<2 else 'drawing' if draw else 'no_support' if not under else 'adjacent' if above else 'review'
        test.append(dict(id=r['id'],p=p,line=r['line'],box=r['box'],reason=reason,below='.'.join(g for g,t in under),other='.'.join(above)))
        if reason=='review':
            sel.append(dict(order=f['order'],id=r['id'],p=p,line=r['line'],box=r['box'],xh=r['xh'],cx=cx,cy=cy,under='.'.join(g for g,t in under),h=r['h'],stable=r['stable'],elev=r['elev']))
    result=[dict(seq=i+1,**a)for i,a in enumerate(sorted(sel,key=lambda u:(u['order'],u['cy'],u['cx'])))]
    write(OUT/'above_filter.tsv',test);write(OUT/'above_review.tsv',result)
    print(Counter(r['reason'] for r in test))
def make_contact(directory):
    dims=(6,9,198,112);nx,ny,w,h=dims
    a=read(OUT/'above_review.tsv')
    for num in range((len(a)-1)//(nx*ny)+1):
        html=f'''<!doctype html><meta charset="utf-8"><style>*{{margin:0}}body{{display:grid;grid-template-columns:repeat({nx},{w}px);gap:2px;background:white;font:12px sans-serif}}div{{position:relative;width:{w}px;height:{h}px;overflow:hidden}}img{{position:absolute;max-width:none}}header{{padding:1px}}aside{{position:absolute;box-sizing:border-box;border:1px solid #00686e99}}</style>'''
        for a1 in a[num*nx*ny:(num+1)*nx*ny]:
            b=ibox(a1['box']);p=a1['p'];sc=min(.99,22/float(a1['xh']),h*.7/(b[3]-b[1]))
            x,y=float(a1['cx']),float(a1['cy'])+8
            html+=f'<section><header>{a1["seq"]} · {a1["line"]} {a1["under"]}</header><div><img src="{scan(p).as_uri()}" style="width:{fol(p)["width"]*sc}px;left:{w/2-x*sc}px;top:{h/2-y*sc}px"><aside style="left:{w/2+(b[0]-x)*sc-2}px;top:{h/2+(b[1]-y)*sc-2}px;width:{(b[2]-b[0])*sc+4}px;height:{(b[3]-b[1])*sc+4}px"></aside></div></section>'
        (directory/f'edabove{num}.html').write_text(html)
    print(nx*(w+2)+5,ny*(h+20)+4)
if __name__=='__main__':recheck()
