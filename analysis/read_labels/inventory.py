"""Find the coordinates and coverage of the proposed and competing divisions."""
from common import np, group, read, write, HERE, rows, META
from breaks import tests
import json,zipfile,collections
ARCHIVE=HERE.parent/'stage30/refs/explorer.zip'
NATIVE=HERE.parent/'stage38/cache'
def folio(ar,p):
    return json.loads(ar.read('data/v1/folio/'+p+'.json'))
def machines(f):
    words={r[0]:(idx,r) for idx,r in enumerate(f['words'])}
    glyphs=group(f['glyphs'],lambda g:g[0])
    def get(n,w,i):
        wd=words.get(n+'.w'+str(i))
        if not wd or wd[1][3]!=w:return None
        id_,r=wd
        seq=glyphs[id_]
        if ''.join(g[1] for g in seq)!=w:return None
        return seq
    return get
def separate(seq):
    k=0
    for a,b in zip(seq,seq[1:]):
        k+=len(a[1])
        yield k,a,b
def accessible(data):
    with zipfile.ZipFile(ARCHIVE) as ar:
        for page,g in group(data,lambda r:r.page).items():
            f=folio(ar,page)
            lookup=machines(f)
            for c in g:
                if c.kind.startswith('L') or len(c.splits)!=1:continue
                seq=lookup(c.name,c.word,c.ix)
                if not seq:
                    yield [c.kind,c.name,c.ix,c.word,'missing','-','-',int((NATIVE/(page+'.jpg')).exists())]
                    continue
                pair=next(((a,b) for k,a,b in separate(seq) if k==c.splits[0]),None)
                if not pair:
                    yield [c.kind,c.name,c.ix,c.word,'composite','-','-',int((NATIVE/(page+'.jpg')).exists())]
                    continue
                a,b=pair
                yield [c.kind,c.name,c.ix,c.word,a[3]+'/'+b[3],a[1],b[1],int((NATIVE/(page+'.jpg')).exists())]

def main():
    data=tests(read('ZL'),{r.name:r for r in read('IT')})
    cov=list(accessible(data))
    write('coverage.tsv','subset address group word tiers left right scan',cov)
    for k,g in group(cov,lambda r:r[0]).items():print(k,collections.Counter((r[4],r[7]) for r in g))
if __name__=='__main__':main()
