from nulls import *
from functools import lru_cache

def holds(rows):
    by=defaultdict(list)
    for k,w in rows.items():
        for x,m in Counter(w).items():by[x].append((k,m))
    @lru_cache(None)
    def pick(q):
        used=set(fol(k)for k in q);avail=set(sum((rows[n]for n in q),[]))
        count=defaultdict(int);dist=defaultdict(int)
        for t in avail:
            for k,m in by[t]:count[k]+=m;dist[k]+=1
        ranked=sorted(count,key=lambda k:(-count[k],-dist[k],len(rows[k]),k))
        out=[]
        for k in ranked:
            if fol(k)in used:continue
            used.add(fol(k));out.append(k)
            if len(out)==3:break
        return out
    return pick

class Corpus:
    def __init__(self,unit,cat):
        self.unit=unit;self.cat=cat;self.fn=T/f'{unit}.{cat}.bin'
        self.s=np.fromfile(self.fn,dtype='i4')
        self.starts,self.ids=pickle.loads((T/f'{unit}.{cat}.idx').read_bytes())
        self.ix=[p for p,k in self.starts]
    def where(self,p,n):
        j=bisect_right(self.ix,p)-1
        off,source=self.starts[j]
        context=(' ' if self.unit=='word' else '').join(self.ids[t]for t in self.s[p:p+n])
        return (source,p-off+1,context)
    def mapping(self,rows,q,starts,d):
        k={}
        for name,p in zip(q,starts):
            seq=rows[name];vals=self.s[p:p+len(seq)].tolist()
            assert 0 not in vals and len(vals)==len(seq)
            for x,y in zip(seq,vals[::d]):assert k.setdefault(x,y)==y
        return k
    def check(self,rows,q,starts,d,mapping,h):
        w=rows[h][::d]
        args=[len(w)]+sum(([p,len(rows[n])]for n,p in zip(q,starts)),[])
        args.extend(mapping.get(x,-w.index(x)-1)for x in w)
        return ' '.join(map(str,args))
    def batch(self,payload):
        if not payload:return []
        out=subprocess.check_output(['./check',str(self.fn)],input='\n'.join(payload)+'\n',text=True)
        res=[tuple(map(int,l.split()))for l in out.splitlines()]
        assert len(res)==len(payload)
        return res

def summarize():
    null=[];base=[];rowsout=[]
    for v in versions:
        rows,tri,lt=pickle.loads((T/f'{v}.pkl').read_bytes())
        for unit,queries,limit in zip(('letter','word'),(lt,tri),threshold):
            counts=Counter();nh=Counter();nc=Counter();mx=Counter()
            for cat in cats:
                for d in [1,-1]:
                    for perm in [0,N]:
                        qs=[q for q in queries if not perm or constraints(rows,q)>=limit]
                        data=(T/f'{v}.{unit}.{cat}.{d}.{perm}').read_text()
                        for line in data.splitlines():
                            r,i,a,b,l,m,n,p,h=map(int,line.split(maxsplit=9)[:9])
                            q=qs[i];c=constraints(rows,q)
                            if perm:
                                if h:
                                    mx[r]=max(mx[r],c);nh[r]+=h;nc[r]+=1
                                continue
                            counts['tuples']+=h;counts['hits']+=bool(h)
                            counts['max']=max(counts['max'],c if h else 0)
                            if h:
                                rowsout.append((v,unit,cat,d,c,*q,q[a],q[b],l,m,n,p,h))
            base.append((v,unit,len(rows),len(queries),counts['hits'],counts['tuples'],counts['max']))
            assert mx[0]==counts['max'] or counts['max']<limit
            for r in range(N+1):null.append((v,unit,limit,r,mx[r],nc[r],nh[r]))
    tsv('joint.tsv','version unit collection direction constraints locus1 locus2 locus3 joined_first joined_second n_first n_second n_third n_pairs n_triples',rowsout)
    tsv('counts.tsv','version unit rows triangles matches tuples max_constraints',base)
    tsv('null.tsv','version unit threshold permutation max_ge_threshold matches_ge_threshold tuples_ge_threshold',null)
    for unit in ('word','letter'):
        found={r for v,u,limit,r,m,c,h in null if u==unit and m>=limit}
        print('null any across versions',unit,len(found),'of',N+1)

def report():
    summarize()
    leads=[];keys=[];tests=[];totals=[];contexts=[]
    i=0
    for v in versions:
        rows,tri,lt=pickle.loads((T/f'{v}.pkl').read_bytes())
        pick=holds(rows)
        for unit,queries,limit in zip(('letter','word'),(lt,tri),(14 if v=='ZL+' else 16,10)):
            stat=Counter()
            for cat in cats:
                cor=Corpus(unit,cat)
                group=[];payload=[]
                for d in [1,-1]:
                    data=(T/f'{v}.{unit}.{cat}.{d}.0').read_text()
                    for line in data.splitlines():
                        fields=line.split(maxsplit=9)
                        r,j,a,b,l,m,n,p,h=map(int,fields[:9])
                        if not h:continue
                        q=queries[j];c=constraints(rows,q)
                        if c<limit:continue
                        if h>5000:
                            only=engine(unit,cat,d,query(rows,[q]),cap=h)
                            fields=only.split(maxsplit=9)
                        nums=list(map(int,fields[9].split()));assert len(nums)==3*h
                        holds3=pick(q)
                        for x in range(0,len(nums),3):
                            starts=nums[x:x+3]
                            k=cor.mapping(rows,q,starts,d)
                            payload.append(cor.check(rows,q,starts,d,k,holds3[0]))
                            group.append((q,c,d,starts,holds3))
                checks=cor.batch(payload)
                more=[];which=[]
                for j,((q,c,d,starts,ho),(cnt,pos)) in enumerate(zip(group,checks)):
                    if cnt:
                        k=cor.mapping(rows,q,starts,d)
                        which.append(j)
                        for name in ho[1:]:more.append(cor.check(rows,q,starts,d,k,name))
                extra=cor.batch(more)
                other={j:extra[2*r:2*r+2]for r,j in enumerate(which)}
                for j,((q,c,d,starts,ho),(cnt,pos)) in enumerate(zip(group,checks)):
                    i+=1;code='K%06d'%i
                    stat['all']+=1
                    if cnt:stat['survived']+=1
                    if cnt and all(n for n,p in other[j]):stat['all3']+=1
                    k=cor.mapping(rows,q,starts,d)
                    shared={x for x in k if sum(x in rows[n]for n in q)>=2}
                    if len(set(k[x]for x in shared))==len(shared):stat['shared_injective']+=1
                    strong=(c>=(12 if unit=='word' else 18))
                    add=strong or cnt or (v=='IT' and unit=='letter' and c>=17)
                    nknown=sum(x in k for x in rows[ho[0]])
                    status='pass_3' if cnt and all(n for n,p in other[j]) else 'pass_1' if cnt else 'failed'
                    tests.append((code,v,unit,cat,d,c,*q,*starts,ho[0],nknown,cnt,*[z[0]for z in other.get(j,[('',''),('','')])],status))
                    if not add:continue
                    predictions=[]
                    for h,(num,at) in zip(ho,[(cnt,pos)]+other.get(j,[])):
                        mask=' '.join(cor.ids[k[x]]if x in k else '_' for x in rows[h])
                        src=cor.where(at,len(rows[h])) if num else ('','','')
                        if num:
                            full=cor.mapping(rows,q+(h,),starts+[at],d)
                            assert all(full[x]==k[x]for x in k)
                        predictions.append((h,mask,num,*src))
                    leads.append((code,v,unit,cat,d,c,len(k),len(set(k.values())),len(shared),len({k[x]for x in shared}),*q,*predictions[0],status))
                    for row in predictions:contexts.append((code,*row))
                    for x,y in k.items():
                        names=[n for n in q if x in rows[n]]
                        chosen=names[0];start=starts[q.index(chosen)]
                        src,base,context=cor.where(start,len(rows[chosen]))
                        ix=rows[chosen][::d].index(x)
                        keys.append((x,cor.ids[y],unit,cat,src,base,context,chosen,code,v,d,c,cnt,status,len(names),base+ix,','.join(names)))
            totals.append((v,unit,limit,stat['all'],stat['shared_injective'],stat['survived'],stat['all3']))
            print('transfer',totals[-1],flush=True)
    tsv('transfer.tsv','version unit min_constraints triples shared_injective pass_1 pass_3',totals)
    tsv('tested.tsv','key_id version unit collection direction constraints locus1 locus2 locus3 offset1 offset2 offset3 test_locus known_positions transfer transfer2 transfer3 status',tests)
    tsv('leaders.tsv','key_id version unit collection direction constraints n_types n_values n_shared n_shared_values locus1 locus2 locus3 test_locus predictions transfer test_source test_start test_context status',leads)
    tsv('predictions.tsv','key_id locus predictions transfer source start context',contexts)
    tsv('candidates.tsv','eva reading unit collection source start context locus key_id version direction constraints transfer status n_loci source_position loci',keys)
if __name__=='__main__':report()
