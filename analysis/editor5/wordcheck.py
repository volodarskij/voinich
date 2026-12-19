"""Literal concordance and deletion of one shared reading at a time."""
from plume import *
from wordform import VOC
def run():
    data=[]
    for src,path in [('ZL',ZL),('IT',IT)]:
        literal=Counter((r['line'],r['bare'])for r in text_rows(path))
        for title,items in [('first',read(OUT/'plate.tsv')),('all',[r for r in read(OUT/'word_boxes.tsv')if r['main']=='1'])]:
            count=Counter((r['word'].rsplit('.',1)[0],r['eva']) for r in items)
            for (line,v),k in sorted(count.items()):
                z=literal[line,v]
                data.append(dict(src=src,set=title,line=line,eva=v,explorer=k,literal=z,shortfall=max(0,k-z)))
    write(OUT/'word_concordance.tsv',data)
    cand=read(OUT/'word_single.tsv')
    out=[]
    for m in ('grid','turn','ratio','glyphs'):
        for f in ('1','0'):
            for drop in VOC:
                by=defaultdict(list)
                for t in cand:
                    if t['mode']==m and t['first']==f and t['eva']!=drop:by[t['p']].append(float(t['norm']))
                eligible=[p for p in by if len(by[p])==3]
                for i,p in enumerate(sorted(eligible,key=lambda p:sum(by[p])),1):
                    out.append(dict(mode=m,first=f,omit=drop,rank=i,p=p,h=fol(p)['hand'],distance=round(float(np.mean(by[p])),6)))
    write(OUT/'word_drop.tsv',out)
if __name__=='__main__':run()
