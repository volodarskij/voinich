"""Hold out other glyph classes before testing nearest pages."""
from extra import once
from shapes import *
GROUPS={'all6':('e','sh','q','l','i','p'),'base5':('e','sh','q','l','i'),'frequent3':('e','q','l')}
def single(p):
    f=fol(p);z=cv.imread(str(scan(p)),1)[:,:,1].copy();blur=cv.GaussianBlur(z,(3,3),.65)
    a=[]
    for j,wi,w,l,g,bb,tier,cf,manual in stripinfo(f):
        if g not in GROUPS['all6'] or tier!='T1' or l[1]!='P' or l[0] in SKIP or manual:continue
        v=once(z,blur,bb)
        if v is not None:a.append((dict(p=p,sheet=f['bifolio'],hand=f['hand'],line=l[0],word=w[0],j=j,g=g,box=boxstr(bb)),v))
    return a
def cohort():
    return sorted(set(r['p']for r in read(OUT/'neighbor_pages.tsv')))
def build():
    with Pool(4) as pool:
        out=[s for a in pool.map(single,cohort()) for s in a]
    write(OUT/'unused.tsv',[r for r,g in out])
    np.savez_compressed(IN/'unused.npz',f=np.stack([g for r,g in out]))
    print(len(out),Counter(r['g'] for r,g in out if r['p']=='f65v'))
if __name__=='__main__':build()
