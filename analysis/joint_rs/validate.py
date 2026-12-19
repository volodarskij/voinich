from manuscript import *
import numpy as np
from zipfile import ZipFile
def load(name):return tsv(OUT/(name+'.tsv'))
def scores():
    out=[];null=[]
    for stem in ('blind','main26','main23','main22','late','alt','pages','null'):
        s=load(stem+'_summary');r=load(stem+'_audit')
        def total(col):return sum(int(x[col]) for x in s)
        assert total('exact')+total('one_error')==len(r)
        assert total('passed')==sum(int(x['passed']) for x in r)
        rich=[x for x in r if len(set(x['fit']))>4]
        out.append([stem,len(s),total('starts'),total('unique6'),total('exact'),total('one_error'),len(rich),total('with_tail'),total('passed'),max(int(x['longest']) for x in s)])
        if stem not in ('main26','null'):continue
        for rep in ([0] if stem=='main26' else range(1,20)):
            group=[x for x in r if rep==0 or x['case'].startswith('P%02d_'%rep)]
            keep=[x for x in group if len(set(x['fit']))>4]
            subset=[x for x in s if rep==0 or x['case'].startswith('P%02d_'%rep)]
            assert len(subset)==33
            null.append((rep,len(group),sum(x['errors']=='0' for x in group),len(keep),sum(x['errors']=='0' for x in keep),max(int(x['longest']) for x in subset),sum(int(x['passed']) for x in group)))
    table('totals.tsv','mode queries directed_starts start_pass6 exact one_error above4 full_tail passed most_checks',out)
    table('control.tsv','rep candidates exact above4 exact_above4 most_checks passed',null)
def transfer():
    qs=templates();data=read('ZL')
    locs=['f84r.15','f75v.47','f108r.48','f108v.52','f78v.23','f77r.14']
    src=library()
    def bookname(k):return k.partition('@')[0]
    table_rows=[];details=[];lookup=[];probes=[]
    raw=[]
    for r in load('main26_audit'):
        if len(set(r['fit']))<=4:continue
        ls,n=qs[r['case']]
        k=r['book'];m=26
        a,b,d=int(r['a']),int(r['b']),int(r['dir'])
        add=shifts(ls,r['rule'],a,b)
        key={};bad=[];forecast=[]
        for i,(w,c,fx) in enumerate(zip(itertools.chain(*ls),r['fit']+r['tail'],add)):
            if not w:continue
            val=(ord(c)-97-fx)%m
            if i>=n and w not in key:continue
            seen=w in key
            want=AZ[(key.setdefault(w,val)+fx)%m]
            if i<n and want!=c:bad.append(w)
            if seen:
                details.append((k,'fit' if i<n else 'tail',i+1,w,fx%m,want,c,int(want==c)))
            if i>=n:forecast.append(int(want==c))
        assert len(bad)==1 and sum(forecast)==int(r['correct']) and len(forecast)==int(r['predetermined'])
        for w,v in key.items():lookup.append([k,w,AZ[v],int(w in bad)])
        probe=[k,r['case'],r['rule'],a,b,len(key),n-len(key),bad[0],r['first_bad'],r['available'],len(forecast),sum(forecast)]
        probes.append(probe)
        corpus='#'.join(v[::d] for name,v in src.items() if bookname(name)==bookname(k))
        arr=np.frombuffer(corpus.encode(),dtype='u1').astype(np.int16)-97
        sep=np.cumsum(np.r_[0,arr<0])
        for loc in locs:
            ws=data[loc][1];length=len(ws)
            tag=shifts([ws],r['rule'],a,b)
            for relax in [False,True]:
                roots={w:v for w,v in key.items() if not (relax and w in bad)}
                mask=sep[length:]==sep[:-length]
                end=len(mask)
                for j,h,*_ in edges([ws],length):
                    mask&=(arr[h:h+end]-arr[j:j+end]-tag[h]+tag[j])%m==0
                ix=np.flatnonzero(mask)
                fixed=[(j,(roots[w]+tag[j])%m) for j,w in enumerate(ws) if w in roots]
                offset=np.zeros(len(ix),dtype=np.int16)
                if fixed:
                    off,x=fixed[0];offset=(arr[ix+off]-x)%m
                valid=np.ones(len(ix),dtype=bool)
                for j,c in fixed:valid&=(arr[ix+j]-c)%m==offset
                same=valid&(offset==0)
                table_rows.append((k,loc,int(relax),len(fixed),length,int(same.sum()),int(valid.sum())))
    table('replay.tsv','book line omit_conflict known length same phase_free',table_rows)
    table('letters.tsv','book part pos word delta predicted true correct',details)
    table('keys.tsv','book word base conflict',lookup)
    table('shortlist.tsv','book case rule a b free choices disputed first_error available predicted correct',probes)
    assert len(probes)==4
    h=src['heb.1SA']
    with ZipFile(A/'plain62/source/hebwlc_vpl.zip') as archive:
        raw=archive.read('hebwlc_vpl.txt').decode().splitlines()
    pos=0;record=[]
    for line in raw:
        book,v,t=line.split(' ',2)
        if book!='1SA':continue
        ss=''.join(c for c in unicodedata.normalize('NFD',t) if not unicodedata.combining(c))
        s=''.join(t for t in re.findall('[א-ת]+',ss.translate(str.maketrans('ךםןףץ','כמנפצ'))) if t not in ('פ','ס'))
        assert h[pos:pos+len(s)]==s.translate(str.maketrans(HEB,AZ[:22]))
        if pos<44174 and pos+len(s)>44084:record.append([v,pos,len(s)])
        pos+=len(s)
    assert pos==len(h)
    table('hebrew.tsv','verse offset0 length',record)
def display_audit():
    rows=[]
    for stem,m in [('main22',22),('main23',23),('main26',26),('alt',26),('pages',26)]:
        for x in load(stem+'_audit'):
            if len(set(x['fit']))<=4 and x['errors']=='1':continue
            alphabet=HEB if m==22 or x['book'].startswith('heb.') else LAT if m==23 else AZ
            t=x['fit'].translate(str.maketrans(AZ[:len(alphabet)],alphabet))
            rows.append([stem,x['case'],x['book'],x['offset0'],x['dir'],x['rule'],x['a'],x['b'],x['errors'],x['predetermined'],x['correct'],t])
    table('examples.tsv','search case source pos0 direction rule a b errors known matched source_letters',rows)
if __name__=='__main__':scores();transfer();display_audit()
