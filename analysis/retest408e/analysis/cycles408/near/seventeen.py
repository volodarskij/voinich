"""Literal grid transfer with no hand-picked mapping of characters."""
from link import *
from collections import defaultdict
def values():
    a=read('anchors/symbols.tsv')
    guides=[]
    for col in range(1,18):
        tokens=[r['symbol'] for r in a if r['source']=='ZL' and int(r['column'])==col]
        q=Counter(x for x in tokens if x.islower() and len(x)==1)
        guides.append(q.most_common(1)[0][0] if q else '?')
    assert ''.join(guides)=='oldrvxkmf?t r??yc?'.replace(' ','')
    return [''.join(guides),''.join(guides).replace('f','p')]
def chunks(ed,mode):
    txt=data(ed);out=[]
    for i in range(17):
        z=txt[f'f67v1.{i+13}'][2].replace(',','')
        s=flat(z)
        out.append(dict(first=s[0],last=s[-1],left=''.join(v[0] for v in z.split('.')),
                        right=''.join(v[-1] for v in z.split('.')),all=s)[mode])
    return out
def permutations17():
    out=[];counts=[];synthetic=[];check=[];equal=[]
    guide=values()
    R=np.random.default_rng(576717)
    I=np.arange(17)
    paths=np.array([(k+d*I)%len(I) for k,d in itertools.product(I,(1,-1))])
    perm=np.argsort(R.random((4999,len(I))),1)
    for ed in ('ZL','IT'):
        for mode in ('first','last','left','right','all'):
            vals=chunks(ed,mode)
            for letter in guide:
                present=np.array([[int(v!='?' and v in s) for s in vals] for v in letter])
                raw=present[I,paths];scores=raw.sum(1)
                high=scores.max()
                for j,q in enumerate(raw):
                    loci=paths[j]+13
                    out.append([ed,mode,letter,j//2+13,(-1)**j,*[' '.join(str(i+1) for i in I[q>0])],scores[j],
                                '/'.join(vals[a] for a in paths[j])])
                # Keep the strongest rotation in each order, not one fixed orientation.
                sim=np.zeros(len(perm),int)
                for p in paths:
                    z=present[I,perm[:,p]].sum(1)
                    sim=np.maximum(sim,z)
                n=sum(c!='?' for c in letter)
                counts.append([ed,mode,letter,n,int(present.any(1).sum()),high,(sim>=high).sum()+1,len(sim)+1,
                               sum(scores==high),scores[12],scores[2],''.join(c for c,v in zip(letter,present) if c!='?' and not v.any())])
                if letter==guide[0] and ed=='ZL':
                    print(mode,n,present.any(1).sum(),high,'P',counts[-1][6]/counts[-1][7],'r19 r14',scores[12],scores[2])
            for i,z in enumerate(vals):
                check.append([ed,mode,i+13,z])
            for k,permute in enumerate(paths):
                a=vals[permute[3]];b=vals[permute[11]]
                common=''.join(sorted((set(a)&set(b))-{'?'}))
                equal.append([ed,mode,k//2+13,(-1)**k,permute[3]+13,permute[11]+13,a,b,common,int(bool(common))])
            if mode not in ('first','last'):continue
            for i,letter in enumerate(guide):
                # Insert into all permitted positions. Retain the unmodified
                # characters in the unknown columns, using the .19 onset.
                sim=vals.copy()
                for c,k in zip(letter,paths[12]):
                    if c!='?':sim[k]=c
                present=np.array([[int(v!='?' and v in s) for s in sim] for v in letter])
                sc=present[I,paths].sum(1)
                assert sc[12]==n
                synthetic.append([ed,i,mode,max(sc),sum(sc==n),len(sc)])
    h='edition mode guide'
    tbl('seventeen',h+' start direction hits count values',out)
    tbl('transfer17',h+' n possible best ge total tied double same_angle absent',counts)
    tbl('rays17','edition mode line text',check)
    tbl('same17','edition mode start direction first second left right common overlap',equal)
    tbl('plant17','edition basis mode correct tied n',synthetic)
def address():
    result=[];both=[];ext=[];individual=[]
    for ed in ['ZL','IT']:
        captions,fields=labels(ed);z=data(ed)
        red=[z['f67r2.'+str(i)][2] for i in range(1,13)]
        base=trial(captions,fields['behind'])
        other=trial(red,fields['edge'])
        target=trial(captions,fields['edge'])
        grid=np.arange(12)
        orders=np.array([(k+d*(grid-2))%12 for k,d in itertools.product(grid,(1,-1))])
        for length in (4,3):
            direct=(base[:,:,2]>=length).astype(int)+(other[:,:,2]>=length).astype(int)
            against=(target[:,:,2]>=length).astype(int)
            for region,idx in [('all',grid),('no3',grid[grid!=2]),('no3_6',grid[(grid!=2)&(grid!=5)])]:
                for tag,mat in [('one',direct>0),('two',direct>1),('incl',direct+against>0),('sum',direct+against)]:
                    a=mat[idx,orders[:,idx]].sum(1)
                    result.append([ed,length,region,tag,int(a[4]),int(sum(a>=a[4])),len(a),int(max(a)),int(sum(a==max(a)))])
                    for j,v in enumerate(a):
                        both.append([ed,length,region,tag,j//2+1,(-1)**j,int(v)])
            for i in grid:
                for j in grid:
                    if direct[i,j] or against[i,j]:
                        shared=lambda a,b:' '.join(compare(a,b)[1]) if a else ''
                        individual.append([ed,length,i+1,j+1,int(direct[i,j]),against[i,j],shared(red[i],fields['edge'][j]),
                                           shared(captions[i],fields['behind'][j]),shared(captions[i],fields['edge'][j])])
    prefix='edition min_length panel test'
    tbl('joined',prefix+' observed ge n best tied',result)
    tbl('joint',prefix+' at3 direction count',both)
    tbl('coincidence','edition min_length i j double edge r_edge c_ray c_edge',individual)
    print([a for a in result if a[1]==4 and a[3] in ('one','two')])
if __name__=='__main__':permutations17();address()

