from pathlib import Path
from collections import defaultdict,Counter
import numpy as np,csv,json
D=Path(__file__).resolve().parent
def save(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(cols.split());out.writerows(rows)

def code(w):
    if w=='?':return -1
    a=0 if w.startswith(('o','a')) else 1 if w.startswith(('qo','da')) else 2 if w.startswith(('ch','sh')) else 3
    b=0 if w[-1]=='y' else 1 if w[-1]=='n' else 2 if w[-1] in 'lr' else 3
    return 4*a+b

pages=defaultdict(list);stats=[];freq=[];tests=[]
for book in ('ZL','IT'):
    rng=np.random.default_rng(61)
    allcodes=[];exact=[];vocab={};rows=[];segments=[];blocks=[];previous=None;locations=[]
    with (D.parent/'linecode'/(book+'.tsv')).open() as f:
        for r in csv.DictReader(f,delimiter='\t'):
            words=r['original'].split();vals=list(map(code,words))
            pos=np.arange(len(vals))+len(allcodes)
            allcodes.extend(vals)
            exact.extend(vocab.setdefault(w,len(vocab)) for w in words)
            groups=defaultdict(list)
            for i,v in enumerate(vals):
                if v>=0 and 0<i<len(vals)-1:groups[3*(i-1)//(len(vals)-2)].append(pos[i])
            blocks.extend(g for g in groups.values() if len(g)>1)
            linked=int(r['linked'])
            if linked:segments.append((previous,pos))
            previous=pos
            hx=''.join(format(v,'X') if v>=0 else '?' for v in vals)
            mask=''.join(str(int(v>=0)) for v in vals)
            bits=''.join(format(max(0,v),'04b') for v in vals)
            assert all((int(bits[4*i:4*i+4],2) if mask[i]=='1' else -1)==v for i,v in enumerate(vals))
            rows.append([r['page'],r['line'],linked,len(vals),hx,mask,bits,int(bits,2),r['original']])
            pages[book+' '+r['page']].append([int(r['line']),linked,words,hx])
    save(book,'page line linked length hex valid bits integer words',rows)
    arr=np.array(allcodes,dtype='i1')
    freq.extend((book,format(v,'X'),int(sum(arr==v))) for v in range(-1,16))
    # Compare left and right aligned offsets and cyclic rotations of equal rows.
    pairs=[]
    for align in ['left','right','equal']:
        for offset in range(-3,4):
            aa=[];bb=[]
            for a,b in segments:
                if align=='equal' and (len(a)!=len(b) or len(a)<7):continue
                for i,u in enumerate(a):
                    j=i+offset+(len(b)-len(a) if align=='right' else 0)
                    if align=='equal':j%=len(a)
                    if 0<=j<len(b) and arr[u]>=0 and arr[b[j]]>=0:
                        aa.append(u);bb.append(b[j])
            pairs.append((align,offset,np.array(aa),np.array(bb)))
    pop=np.array([i.bit_count() for i in range(16)],dtype='i1')
    res=np.empty((500,len(pairs),3))
    sim=np.tile(np.arange(len(arr),dtype='i4'),(500,1))
    bysize=defaultdict(list)
    for g in blocks:bysize[len(g)].append(g)
    for n,g in bysize.items():
        idx=np.array(g)
        sim[1:,idx]=rng.permuted(sim[1:,idx],axis=2)
    exact=np.array(exact,dtype='i2')
    for j,(align,offset,a,b) in enumerate(pairs):
        for start in range(0,len(sim),50):
            s=sim[start:start+50];u=s[:,a];v=s[:,b];xor=arr[u]^arr[v]
            res[start:start+50,j,2]=(exact[u]==exact[v]).mean(1)
            res[start:start+50,j,0]=(xor==0).mean(1)
            res[start:start+50,j,1]=pop[xor].mean(1)
    z=(res-res.mean(0))/np.maximum(res.std(0),1e-10)
    peak=np.max(abs(z),axis=(1,2))
    exact=np.array(exact,dtype='i2')
    for j,(align,offset,a,b) in enumerate(pairs):
        for h,key in enumerate(('match','hamming','word')):
            v=res[:,j,h]
            tests.append([book,align,offset,key,len(a),round(v[0],6),round(v[1:].mean(),6),round(z[0,j,h],3),np.mean(peak>=abs(z[0,j,h]))])
save('tests','book align offset metric n observed expected z pMax',tests)
save('freq','book code n',[(b,'?' if c=='-1' else c,n) for b,c,n in freq])
(D/'grid.json').write_text(json.dumps(pages))
