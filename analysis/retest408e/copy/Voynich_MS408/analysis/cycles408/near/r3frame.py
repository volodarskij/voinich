"""Index to the second pchod panel. All photographs remain unmodified."""
from r3 import *
SMALL=[[5072,1398,-19],[5443,1398,-27],[5454,1544,-16],[6269,1211,68],[6439,854,78],[6770,2037,158],[6450,2093,162],[6586,2410,151],[5585,2571,67],[5661,2090,55],[5354,2685,54],[5311,2406,48]]
SC=[
 (25,146,40,223,224,347),(18,136,82,302),(36,130,45,331),(16,144,88,312),(0,146,63,330),
 (-1,170,11,205,206,363),(-1,152,69,117,118,301),(11,170,60,350),(14,156,34,101,102,347),
 (15,165,51,329),(12,147,72,345),(4,148,49,351)]
# Independent thumbnails in the two opposing arcs reveal two occurrences of
# oteeody with a single word between them. The old centres overlapped.
OLD={(1,18):([196,7185,1938,-96,.99,957,628],53,280,318,428),
     (1,19):([196,7185,1938,-96,.99,957,628],278,557,286,381),
     (1,20):([196,7185,1938,-96,.99,957,628],560,811,269,413),
     (1,37):([196,4690,1688,90,.98,957,628],112,310,229,343),
     (1,38):([196,4690,1688,90,.98,957,628],315,555,234,342),
     (1,1):([196,4690,1688,90,.98,957,628],564,744,263,377)}
def more():
    for k,item in enumerate(SMALL,10):
        top,bot,*cur=SC[k-10]
        yield k,[196,*item,1.38,379,171],top,bot,list(zip(cur[::2],cur[1::2]))
def arc(g):
    for k,t,u,v,b,z in json.loads((N.parent/'concordance.json').read_text())['rows']:
        if k not in ('f68r3.1','f68r3.22'):continue
        n=int(k.split('.')[-1])
        for j,(s,_,prior) in enumerate(z,1):
            a,b,c,d=prior
            if (n,j) in OLD:
                view,l,r,t,y=OLD[n,j]
                middle=physical(view,(l+r)*.5,(t+y)*.5)
                ang,rad=degrees(*middle,g)
                wd=(r-l)/view[4];ht=(y-t)/view[4]
            else:
                x=(a+c)*.5;y=(b+d)*.5
                ang,rad=degrees(x,y,g)
                co=abs(math.cos(math.radians(ang)));si=abs(math.sin(math.radians(ang)))
                wd=(c-a)*co+(d-b)*si+22
                ht=94 if n==1 else 82
            x,y=polar(ang,rad,g)
            here=rec([196,x,y,-ang,1.,wd,ht],0,wd,0,ht)
            yield [k,j,s,*here,1]
def main():
    dots,lines=group_table(more())
    g=list(versions())[5][1]
    pats,rays=group_table(views())
    rows=[*pats,*dots,*arc(g)]
    rows.sort(key=lambda t:(int(t[0].split('.')[1]),t[1]))
    assert len(set((q[0],q[1]) for q in rows))==len(rows)
    print(len(rows),sum(not q[13] for q in rows))
    tbl('r3_all','locus group normalized image x y angle width height x0 y0 x1 y1 prior',rows)
    tbl('r3_small','number image x y angle width height n',lines)
    # Named labels near a single large star or the seven-point cluster.
    sparse=[]
    for j,u,v in [(10,237,399),(11,361,419),(13,748,420),(14,819,280),(15,1043,754),
                  (16,904,752),(17,966,877),(18,469,1003),(19,495,797),(20,438,899),(21,332,912)]:
        x,y=physical(CV,u,v)
        sparse.append([j,x,y,'cluster' if j==11 else 'single',int(j in (10,13,14,15,16,17,18,19,21))])
    tbl('sparse','line x y kind attached',sparse)
    g=list(versions())[5][1]
    stat=[]
    for q in rows:
        k,i,w,img,x,y,a,wd,ht=q[:9]
        if k in ('f68r3.1','f68r3.22'):
            t,r=degrees(x,y,g)
            stat.append([k,i,w,t,r,wd,ht])
    tbl('circle_words','locus i reading angle radius width height',stat)
if __name__=='__main__':main()

