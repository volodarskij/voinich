"""Line puzzle with typographical substitution, with and without x-coordinates."""
from optical import *
import sys
sys.path.insert(0,str(B.parent/'stage35'))
import iv

def inventory():
    marks=defaultdict(list);seps=[[],[]]
    for d in pages():
        Q=d['quire']; L=d['lines']; W=d['words'];G=d['glyphs']
        for k,g in enumerate(G):
            wi,name,box,tier=g[:4]; j=W[wi][1]
            if L[j][1]!='P' or tier!='T1' or not box or not good(name):continue
            u,t,v,b=box; line=L[j]
            y=baseln(line,(u+v)/2)
            if y is None or not line[4][4]:continue
            h=line[4][4]
            marks[name].append((Q,(v-u)/h,np.clip((b-y)/h,0,2.5),np.clip((y-t)/h,0,4.5)))
            if k+1==len(G):continue
            ww,_,box2,tier2=G[k+1][:4]
            if tier2=='T1' and box2 and W[ww][1]==j and ww in (wi,wi+1):
                delta=(box2[0]-v)/h
                if -1<=delta<=3:seps[int(ww!=wi)].append((Q,delta))
    return marks,seps

def train():
    marks,seps=inventory()
    pool=[v for group in marks.values() for v in group]
    tables={}; rows=[]
    def pack(group):
        return np.array([v[0] for v in group]),np.array([v[1:] for v in group])
    blocks={k:pack(v) for k,v in marks.items()}
    blocks['*']=pack(pool)
    S=[pack(v) for v in seps]
    for q in sorted(set(d['quire'] for d in pages())):
        stats={}
        for g,(tags,vals) in blocks.items():
            idx=tags!=q
            if idx.sum()>=30:stats[g]=np.median(vals[idx],axis=0)
        gaps=[np.median(vals[tags!=q]) for tags,vals in S]
        tables[q]=stats,gaps
        for g,(w,d,a) in stats.items():
            rows.append(dict(excluded=q,glyph=g,w=w,down=d,up=a,inner=gaps[0],outer=gaps[1]))
    save(B/'medians.tsv',rows)
    return tables

def typeprofiles(d,P,stats):
    x=np.arange(0,d['width'],5);new={}
    lines,gs=index(d)
    for i,inds in lines.items():
        if i not in P:continue
        h=P[i][5]
        lo=np.zeros(len(x));hi=lo.copy();L=lo.copy();H=lo.copy()
        for u in inds:
            for g in gs[u]:
                if g[3]!='T1' or not g[2]:continue
                l,_,r,_=g[2]; mid=(l+r)/2
                w,y,Y=stats.get(g[1],stats['*']); half=w*h/2
                sl=slice(max(0,ceil((mid-half)/5)),ceil((mid+half)/5))
                lo[sl]=np.maximum(lo[sl],y)
                hi[sl]=np.maximum(hi[sl],Y)
                s=slice(ceil(l/5),ceil(r/5))
                L[s]=np.maximum(L[s],y);H[s]=np.maximum(H[s],Y)
        new[i]=P[i][0],lo,hi,L,H
    return new

def template_tests(tables):
    rows=[]
    for d in pages():
        q=d['quire'];stats,_=tables[q]
        P=lineprofiles(d); T=typeprofiles(d,P,stats)
        for t in chunks(d):
            if not all(j in P for j in t) or not pairs(P,t,0):continue
            r=dict(p=d['folio'],q=q,sheet=d['bifolio'],start=d['lines'][t[0]][0],i=t[0])
            r['R4']=pairs(T,t,0)[0]
            for j in [-20,-10,-6,-4,-2,-1,1,2,4,6,10,20]:
                item=pairs(T,t,j)
                r[str(5*j)]=item[0] if item else None
            mask=np.logical_and.reduce([P[j][0] for j in t]);a,b,c,e=t
            z=lambda v:v[mask]-v[mask].mean()
            down=z(P[a][1]-P[c][1]); up=z(P[e][2]-P[b][2])
            d0=z(T[a][3]-T[c][3]); u0=z(T[e][4]-T[b][4])
            r['canonical_height']=np.mean(d0*u0)
            r['residual_below']=np.mean(d0*(up-u0))
            r['residual_above']=np.mean((down-d0)*u0)
            r['residual_both']=np.mean((down-d0)*(up-u0))
            r['sum']=np.mean(down*up)
            r['upper_pred']=np.mean(d0*up)
            r['lower_pred']=np.mean(down*u0)
            r['upper_canon']=np.mean(z(T[a][1]-T[c][1])*up)
            r['lower_canon']=np.mean(down*z(T[e][2]-T[b][2]))
            assert abs(sum(r[x]for x in ['canonical_height','residual_above','residual_below','residual_both'])-r['sum'])<1e-10
            rows.append(r)
    save(B/'type_rows.tsv',rows)
    cols=['R4','canonical_height','upper_pred','lower_pred','residual_below','residual_above','residual_both','upper_canon','lower_canon','sum']
    results=[]
    for w in ['all','other','M','T']:
        for c in cols:
            r=assess_sign(rows,c,w)
            a=assess(rows,c,w)
            results.append(dict(**r,rawmean=a['observed'],p_mean=a['p']))
    save(B/'type.tsv',results)
    save(B/'type_shift.tsv',[assess_sign(rows,col) for col in list(rows[0])[6:18]])
    print('R4',results[0])

def breakwords(w):
    return re.findall('ckh|cth|cph|cfh|ch|sh|.',w)

def simulate(words,table):
    stats,gaps=table
    x=0.;marks=[]
    for w in words:
        for i,k in enumerate(breakwords(w)):
            if marks:x+=gaps[int(i==0)]
            width,down,up=stats.get(k,stats['*'])
            marks.append((max(0,ceil(x*4)),ceil((x+width)*4),down,up))
            x+=width
    lo=np.zeros(ceil(x*4));hi=lo.copy()
    for a,b,y,Y in marks:
        lo[a:b]=np.maximum(lo[a:b],y);hi[a:b]=np.maximum(hi[a:b],Y)
    return lo,hi

def compare_four(samples):
    a,b,c,d=samples
    n=min(len(y[0]) for y in samples)
    dd=a[0][:n]-c[0][:n]; uu=d[1][:n]-b[1][:n]
    return np.mean((dd-dd.mean())*(uu-uu.mean()))

def transcript(tables,metadata,version):
    cache={};rows=[];block=[];last=None
    for v in iv.read(version):
        if last is None or v.start or v.line!=last.line+1 or v.p!=last.p or last.end:block=[]
        last=v
        if (v.kind not in ('P0','P1') or v.p not in metadata or len(v.words)<4 or not all(v.words) or
            not all(t in ('.',',') for t in v.cuts)):
            block=[];continue
        q,sheet=metadata[v.p]
        block.append(v)
        if len(block)<4:continue
        seq=[simulate(z.words,tables[q]) for z in block]
        rows.append(dict(p=v.p,q=q,sheet=sheet,start=block[0].name,version=version,R5=compare_four(seq),
                         after_first=compare_four([simulate(z.words[1:],tables[q])for z in block])))
        block=[]
    return rows

if __name__=='__main__':
    tables=train()
    meta={d['folio']:(d['quire'],d['bifolio']) for d in pages() if d['bifolio']}
    template_tests(tables)
    rows=[];results=[]
    for book in ['ZL','IT']:
        seq=transcript(tables,meta,book)
        result=[dict(**assess_sign(seq,c,w),version=book) for w in ['all','other','M','T'] for c in ['R5','after_first']]
        print(book,result[0])
        rows.extend(seq);results.extend(result)
    save(B/'text_rows.tsv',rows);save(B/'text.tsv',results)
