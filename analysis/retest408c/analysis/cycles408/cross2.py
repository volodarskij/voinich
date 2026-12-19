"""Diagnostic after noticing false positives on round letters."""
from cross import photos,names,write,read,np
def shade(a,s,x,y):
    i=round(s*2);d=round(s*13)
    def mean(xx,yy):return float(np.mean(a[yy-i:yy+i+1,xx-i:xx+i+1]))
    bg=np.mean([mean(x+j,y+k) for j in (-d,d) for k in (-d,d)])
    return (bg-mean(x,y))/bg
def calc():
    out=[];comp=[]
    for src,s,xy,a in photos():
        rows=[r for r in read('cross_points.tsv') if r['source']==src and r['reach']=='22']
        p=[(int(r['x']),int(r['y'])) for r in rows]
        # Centres of two flanking signs on the preceding line, measured manually.
        te=((1439,361),(1567,363)) if src=='Yale' else ((4066,1011),(4309,1016))
        for i,r in enumerate(rows):
            x,y=p[i]
            q=shade(a,s,x,y);score=min(float(r['minimum']),q)
            other={1:(p[0],p[2]),2:(p[1],p[3]),3:(p[2],p[4]),4:(p[3],p[6]),
                 5:(p[4],p[6]),7:te,8:(p[3],p[4]),9:(p[1],p[2]),10:(p[2],p[3]),11:(p[4],p[6])}
            if i in other:
                (x1,y1),(x2,y2)=other[i];level=y1+(x-x1)*(y2-y1)/(x2-x1)
                # evaluate independently on far (left and right) flank offsets for the last 2 centres
                gap=(level-y)/s
            else:gap=''
            out.append((src,r['type'],names[i],x,y,r['minimum'],q,score,gap))
        u=out[-len(rows):]
        sel=lambda label:[v[-2] for v in u if v[1]==label]
        d=sel('divider');l=sel('letter');m=sel('target')[0]
        comp.append([src,min(d),max(d),min(l),max(l),m,sum(v>=m for v in l),
             max(abs(v[-1]) for v in u if v[1]=='divider' and v[-1]!=''),u[5][-1]])
    write('cross_center.tsv','source type point x y before center after above_RIT',out)
    write('cross_compare.tsv','source min_divider max_divider min_letter max_letter target letters_as_high max_displacement above_RIT',comp)
if __name__=='__main__':calc()
