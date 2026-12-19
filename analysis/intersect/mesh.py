"""Exact assignment of shared continuations subject to corpus and label restrictions."""
from grid import *
from itertools import product
from functools import lru_cache

def matching(sets):
    # Maximum cardinality injective assignment using alternating paths.
    match={}
    def add(i,taken):
        allowed=sets[i]
        while allowed:
            z=allowed&-allowed
            allowed-=z
            if z in taken:continue
            taken.add(z)
            if z not in match or add(match[z],taken):
                match[z]=i
                return True
        return False
    for i in sorted(sets,key=lambda i:sets[i].bit_count()):
        if sets[i]:add(i,set())
    return {i:k.bit_length()-1 for k,i in match.items()}

class Project:
    def __init__(self,voc,adj,step,vis,pairs):
        self.b=bases(voc,step)
        self.step=step
        self.rows={}
        self.ends=sorted(set.union(set(),*self.b.values()))
        ind={p:i for i,p in enumerate(self.ends)}
        self.flags={e:[(j,s) for j,p in enumerate(ROWS) for s in sorted(vis[p+e])] for e in E}
        self.loops={e:[(j,'X') for j,p in enumerate(ROWS) if (p+e,p+e) in pairs] for e in E}
        self.labels=[e for e in E if self.flags[e]]
        self.doubled=[e for e in E if self.loops[e]]
        self.z=[e for e in E if (0,'Z') in self.flags[e] and (1,'Z') in self.flags[e]]
        for x,D0 in self.b.items():
            f=dict.fromkeys('-BPZX',0)
            for e in D0:
                bit=1<<ind[e];w=(x+e)[::step]
                f['-']|=bit
                for c in voc[w]:f[c]|=bit
                if (w,w) in adj:f['X']|=bit
            self.rows[x]=f
        self.n=len(E)
    def inspect(self):
        cnt=defaultdict(Counter)
        sample=[]
        best=defaultdict(int)
        for xs,shared in joins(self.b):
            qset=set(common_add(xs)) if len(xs)==4 else set()
            for v in permutations(xs):
                labels=['q_silent'] if len(xs)==2 else ['four']+(['q_fixed'] if v in qset else [])
                bases4=v*2 if len(v)==2 else v
                a,b,c,d=rs=[self.rows[x] for x in bases4]
                both=a['-']&b['-']&c['-']&d['-']
                levels=['orders']
                def options(sub,es):
                    masks={}
                    for e in es:
                        s=both
                        for j,f in sub[e]:s&=rs[j][f]
                        masks[e]=s
                    return masks
                if c['X'].bit_count()>=sum((2,'X') in rr for rr in self.loops.values()):
                    loops=options(self.loops,self.doubled)
                    if len(matching(loops))==len(loops):levels.append('doubles')
                if (a['Z']&b['Z']&both).bit_count()>=len(self.z):
                    levels.append('both_z')
                    opts=options(self.flags,self.labels)
                    if all(opts.values()):
                        levels.append('individually')
                        if len(matching(opts))==len(opts):
                            levels.append('labels')
                            if 'doubles' in levels:
                                merged={e:opts.get(e,both)&loops.get(e,both) for e in E}
                                if len(matching(merged))==len(E):levels.append('joint')
                            for kind in labels:
                                if best[kind]>=len(shared):continue
                                best[kind]=len(shared)
                                out=matching({e:opts.get(e,both) for e in E})
                                sample.append((kind,len(shared),bases4,{e:self.ends[i] for e,i in out.items()}))
                for kind in labels:cnt[kind].update(levels)
        ans=[]
        for kind,n in cnt.items():
            ans.append(dict(order=self.step,rule=kind,**{k:n[k] for k in ['orders','both_z','individually','labels','doubles','joint']}))
        witnesses=[]
        for kind,size,xs,ss in sample:
            if size!=best[kind]:continue
            for j,p in enumerate(ROWS):
                for e in E:
                    witnesses.append(dict(order=self.step,rule=kind,common=size,row=p,tail=e,eva=p+e,start=xs[j][::self.step],
                       rest=ss[e][::self.step],word=(xs[j]+ss[e])[::self.step]))
        return ans,witnesses

if __name__=='__main__':
    vis,pa=data()
    seq=books()['Latin']
    voc,adj,counts=catalog(seq)
    ans=[];cases=[]
    for step in (1,-1):
        m=Project(voc,adj,step,vis,pa)
        a,b=m.inspect()
        print(a,flush=True)
        ans.extend(a);cases.extend(b)
    save('mesh.tsv',ans)
    if cases:
        for x in cases:
            w=x['word']
            x['needed']=''.join(sorted(vis[x['eva']]))
            x['available']=''.join(sorted(voc[w]))
            assert voc[w]>=vis[x['eva']]
            x['count']=counts[w]
            x['doubled']=int((w,w) in adj)
        save('latin_example.tsv',cases)
