"""Identifiers and native scans. Run from here or import; no implicit network calls."""
import csv, json, zipfile, re, hashlib, os
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from PIL import Image
BASE=Path(__file__).resolve().parent
ROOT=BASE.parents[1]
OUT=BASE/'output'
IN=BASE/'input'
OUT.mkdir(exist_ok=True)
ZL=ROOT/'data/ZL3b-n.txt'
EX=ROOT/'analysis/stage30/refs/explorer.zip'
SCAN=IN/'full'
def write(path,rows):
    rows=list(rows)
    with path.open('w',encoding='utf-8',newline='') as h:
        w=csv.DictWriter(h,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)
def read(path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
@lru_cache(maxsize=256)
def fol(p):
    with zipfile.ZipFile(EX) as z:
        return json.loads(z.read('data/v1/folio/'+p+'.json'))
@lru_cache(None)
def pages():
    with zipfile.ZipFile(EX) as z:
        return sorted([Path(x).stem for x in z.namelist() if '/folio/' in x and x.endswith('.json')],key=lambda p:fol(p)['order'])
def sid(p):
    return fol(p)['service'].rsplit('/',1)[1]
def url(p,xyxy=None):
    if xyxy:
        x,y,X,Y=xyxy;box=f'{x},{y},{X-x},{Y-y}'
    else:box='full'
    return fol(p)['service']+f'/{box}/full/0/default.jpg'
@lru_cache(256)
def scan(p):
    f=fol(p)
    for d in ['editor5/input/full','stage38/cache','stage34/hand/cache','vectors/scans','stage32/radial','stage35/trace/scans','stage60']:
        for name in (sid(p),p,f['image']):
            path=BASE.parent/d/(name+'.jpg')
            if path.exists():
                with Image.open(path) as im:
                    if im.size==(f['width'],f['height']):return path
    raise FileNotFoundError(p)
def boxstr(b):
    return ','.join(map(str,b)) if b else ''
def ibox(s):
    return list(map(int,s.split(','))) if s else None
def nearest(p,X,Y,n=1):
    def ds(w):
        x,y,r,b=w[2]
        return max(0,x-X,X-r)**2+max(0,y-Y,Y-b)**2+.03*((X-(x+r)/2)**2+(Y-(y+b)/2)**2)
    return sorted((w for w in fol(p)['words'] if w[2]),key=ds)[:n]
def words(loc):
    return [w for w in fol(loc.split('.')[0])['words'] if w[0].startswith(loc+'.w')]
def word(wid):
    return next(w for w in fol(wid.split('.')[0])['words'] if w[0]==wid)
def lines():
    for line in ZL.read_text().splitlines():
        m=re.match(r'<(\w+\.\d+),([^>]+)>\s*(.*)',line)
        if m:yield m.groups()
def marks():
    for l,typ,t in lines():
        clean=re.sub(r'<[%$]>','',t)
        for tag in re.finditer(r'<!([^>]+)>',clean):
            m=tag[1]
            if m not in ('corr?','erased?','bar over o','mark above o','s above last a','subscript','k on top of e','s above e','raised','small e','spots near dom','bar interrupted','separated ch','funny d','funny o, @246;?'):continue
            before,after=clean[:tag.start()],clean[tag.end():]
            remove=lambda s:re.sub(r'<![^>]+>','',s).replace('<->','.')
            i=len(re.split('[.,]',remove(before)))
            ws=words(l)
            parts=re.split('[.,]',remove(clean))
            w=ws[i-1] if i<=len(ws) else None
            yield dict(locus=l,mark=m,idx=i,zl=parts[i-1],word=w[0] if w else '',eva=w[3] if w else '',lengths=f'{len(ws)}/{len(parts)}',box=boxstr(w[2]) if w else '',source=clean)
def manifest():
    rows=[];dims={}
    for p in pages():
        f=fol(p);fn=scan(p)
        if sid(p) not in dims:
            dims[sid(p)]=sha(fn)
        else:assert dims[sid(p)]==sha(fn)
        rows.append(dict(page=p,hand=f['hand'] or '?',bifolium=f['bifolio'],language=f['language'],section=f['section'],width=f['width'],height=f['height'],sid=sid(p),sha256=dims[sid(p)],url=url(p),N_words=len(f['words']),N_glyphs=len(f['glyphs'])))
    print(len(rows),'pages/panels',len(dims),'images',sum(r['N_words'] for r in rows),'word boxes incl. null')
    return rows
if __name__=='__main__':
    write(OUT/'coverage.tsv',manifest())
    write(OUT/'zl_marks.tsv',marks())
