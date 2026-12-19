"""Maximal exact inter-line matches with and without agreed space boundaries."""
from collections import Counter,defaultdict
from itertools import combinations
from dataclasses import dataclass
from bisect import bisect_right,bisect_left
from hashlib import sha256
import csv,re,random
from loci import BASE,MODES,table,paragraphs
from shape import sections
RULES=('raw','e','q')
LIMIT=12
with (BASE/'page_meta.tsv').open(encoding='UTF-8') as fp:
    META={r['page']:r for r in csv.DictReader(fp,delimiter='\t')}


def normalize(s,rule):
    if rule=='e':return re.sub('e+','e',s)
    if rule=='q':return s.replace('qo','o')
    assert rule=='raw'
    return s


@dataclass
class Piece:
    pg:str
    name:str
    offset:int
    words:tuple
    marks:tuple
    rule:str

    def __post_init__(self):
        raw=''.join(self.words)
        self.s=normalize(raw,self.rule)
        tags=[j for j,c in enumerate(raw) if not (
            (self.rule=='e' and j>0 and c==raw[j-1]=='e') or
            (self.rule=='q' and raw[j:j+2]=='qo'))]
        assert ''.join(raw[j] for j in tags)==self.s
        self.indices=tags
        self.cuts=[0]
        for w in self.words:self.cuts.append(self.cuts[-1]+len(w))
        self.spaces=[bisect_left(tags,x) for x in self.cuts]
        assert len(self.spaces)==len(self.marks)

    def desc(self,i,n):
        j=i+n
        # The endpoints in the source are the first/last retained EVA character.
        first=self.indices[i];last=self.indices[j-1]
        a=bisect_right(self.cuts,first)-1
        b=bisect_right(self.cuts,last)-1
        key=f'{self.name}.w{self.offset+a}+{1+first-self.cuts[a]}'
        end=f'w{self.offset+b}+{1+last-self.cuts[b]}'
        cuts=tuple((u-i,m) for u,m in zip(self.spaces,self.marks) if i<u<j)
        complete=max(0,bisect_right(self.cuts,last+1)-bisect_left(self.cuts,first)-1)
        return key,end,complete,cuts,self.render(i,n),int(first in self.cuts and last+1 in self.cuts)

    def render(self,i,n):
        points={x-i:m for x,m in zip(self.spaces,self.marks) if i<x<i+n}
        return ''.join(points.get(j,'')+c for j,c in enumerate(self.s[i:i+n]))

    def where(self,s):
        j=self.s.find(s)
        while j!=-1:
            yield self,j
            j=self.s.find(s,j+1)


def pieces(mode,rule):
    for pg,k,t,ws,gap in paragraphs(mode):
        i=0
        while i<len(ws):
            if not ws[i]:
                i+=1
                continue
            j=i+1
            while j<len(ws) and ws[j] and gap[j] in ('.',','):j+=1
            yield Piece(pg,k,i+1,tuple(ws[i:j]),('',*gap[i+1:j],''),rule)
            i=j


def hits(pieces,limit):
    # A 12-character fingerprint only retrieves candidates. Compare real strings.
    index=defaultdict(list)
    for k,obj in enumerate(pieces):
        s=obj.s
        for j in range(len(s)-limit+1):
            t=s[j:j+limit]
            index[sha256(t.encode()).digest()].append((k,j))
    for group in index.values():
        for (x,i),(y,j) in combinations(group,2):
            a=pieces[x];b=pieces[y]
            if a.name==b.name:continue
            if (i and j and a.s[i-1]==b.s[j-1]) or a.s[i:i+limit]!=b.s[j:j+limit]:continue
            n=limit
            while i+n<len(a.s) and j+n<len(b.s) and a.s[i+n]==b.s[j+n]:n+=1
            yield x,i,y,j,n


def brute(pieces,limit):
    for x,y in combinations(range(len(pieces)),2):
        a,b=pieces[x],pieces[y]
        if a.name==b.name:continue
        for i in range(len(a.s)):
            for j in range(len(b.s)):
                for n in range(limit,min(len(a.s)-i,len(b.s)-j)+1):
                    if a.s[i:i+n]!=b.s[j:j+n]:continue
                    if min(i,j) and a.s[i-1:i+n]==b.s[j-1:j+n]:continue
                    if a.s[i:i+n+1]==b.s[j:j+n+1] and i+n<len(a.s) and j+n<len(b.s):continue
                    yield x,i,y,j,n


def boxes(pack,rule):
    # For five complete tokens at both sites, there is no 12-character threshold.
    index=defaultdict(list)
    for j,obj in enumerate(pack):
        ws=[normalize(w,rule) for w in obj.words]
        for i in range(len(ws)-4):
            for e in range(i+5,len(ws)+1):
                key=''.join(ws[i:e])
                index[sha256(key.encode()).digest()].append((j,i,e,key))
    for g in index.values():
        for (x,i,u,a),(y,j,v,b) in combinations(g,2):
            if a!=b:continue
            m=pack[x];n=pack[y]
            if m.name==n.name:continue
            yield (len(a),a,m.name,m.offset+i,u-i,' '.join(m.words[i:u]),n.name,n.offset+j,v-j,
                   ' '.join(n.words[j:v]),m.pg,n.pg,sha256(a.encode()).hexdigest())


def unbalanced(pack,rule):
    # Also test one side with only 1..4 groups, keeping BOTH endpoints.
    # Index the long side alone so that short high-frequency tokens cannot
    # contribute large numbers of irrelevant identical pairs.
    index=defaultdict(list)
    for obj in pack:
        ws=[normalize(w,rule) for w in obj.words]
        for i in range(len(ws)):
            for j in range(i+5,len(ws)+1):
                index[''.join(ws[i:j])].append((obj,i,j))
    for obj in pack:
        ws=[normalize(w,rule) for w in obj.words]
        for i in range(len(ws)):
            for j in range(i+1,min(i+4,len(ws))+1):
                a=''.join(ws[i:j])
                for other,u,v in index.get(a,()):
                    if obj.name!=other.name:
                        yield (len(a),a,obj.name,obj.offset+i,j-i,' '.join(obj.words[i:j]),
                               other.name,other.offset+u,v-u,' '.join(other.words[u:v]),obj.pg,other.pg,sha256(a.encode()).hexdigest())


def check():
    rng=random.Random(920223)
    for _ in range(90):
        rule=rng.choice(RULES)
        z=[]
        for i in range(5):
            w=tuple(''.join(rng.choices('eqo',k=rng.randint(1,3))) for j in range(rng.randint(4,6)))
            z.append(Piece('toy',str(i//2),1,w,tuple(['.']*(len(w)+1)),rule))
        n=rng.randrange(1,5)
        pairs=list(hits(z,n))
        assert sorted(pairs)==sorted(brute(z,n))
        observed=Counter((k[2],k[3],k[4],k[6],k[7],k[8]) for k in boxes(z,rule))
        exact=Counter()
        for a,b in combinations(z,2):
            if a.name==b.name:continue
            for i in range(len(a.words)):
                for j in range(len(b.words)):
                    for u in range(i+5,len(a.words)+1):
                        for v in range(j+5,len(b.words)+1):
                            if (
                               ''.join(normalize(w,rule) for w in a.words[i:u])==''.join(normalize(w,rule) for w in b.words[j:v])):
                                exact[a.name,1+i,u-i,b.name,1+j,v-j]+=1
        assert exact==observed
    z=[Piece('toy',str(i),1,tuple(w.split()),('',*(['.']*(len(w.split())-1)),''),'raw')
       for i,w in enumerate(['q o e d y','q o e d y','qo ed y'])]
    assert len(list(boxes(z,'raw')))==1
    assert len(list(unbalanced(z,'raw')))==2


def compare(o,i,p,j,n):
    x,e,a,c,u,both1=o.desc(i,n)
    y,f,b,d,v,both2=p.desc(j,n)
    delta=sorted(set(z for z,_ in c)^set(z for z,_ in d))
    known=all(k=='.' for z,k in c+d)
    assert o.s[i:i+n]==p.s[j:j+n]
    t=o.s[i:i+n]
    left=META[o.pg]['bifolio'];right=META[p.pg]['bifolio']
    return (n,t,x,e,u,a,y,f,v,b,len(delta),','.join(map(str,delta)),int(known),
            int(both1 and both2),left,right,int(left!=right),int('M1' not in (left,right)),
            sha256(t.encode()).hexdigest())


def cuts(o,i,n):
    return tuple(x-i for x in o.spaces if i<x<i+n)


def agreed(z,i,y,j,n,lookup):
    # Maximal common sub-intervals on which BOTH reading and boundary placement
    # of each occurrence are the same in ZL and IT. Ends need not be boundaries.
    selected=[]
    for length in range(n,LIMIT-1,-1):
        for start in range(n-length+1):
            if any(a<=start and b>=start+length for a,b in selected):continue
            t=z.s[i+start:i+start+length]
            check=[]
            for l,obj,k in [(m,u,r) for m in lookup for u,r in [(z,i),(y,j)]]:
                found=[pair for seg in l[obj.name] for pair in seg.where(t)]
                if len(found)!=1:break
                other,r=found[0]
                if cuts(obj,k+start,length)!=cuts(other,r,length):break
                check.append(other.desc(r,length)[0])
            else:
                selected.append((start,start+length))
                yield compare(z,i+start,y,j+start,length)+tuple(check[2:])


FIELDS='n normalized start1 end1 marked1 whole1 start2 end2 marked2 whole2 changed offsets clear bounded bifolio1 bifolio2 different outside_M1 sha256'


def summary(rows,rule,mode):
    for name,pred in [
        ('all',lambda r:True),('changed',lambda r:r[10]),('clear_changed',lambda r:r[10] and r[12]),
        ('both_words',lambda r:r[13]),('changed_words',lambda r:r[13] and r[10]),
        ('other_bifolios',lambda r:r[16]),('changed_other',lambda r:r[16] and r[10]),
        ('outside_M1',lambda r:r[17])]:
        good=[r for r in rows if pred(r)]
        top=sorted(good,key=lambda r:(-r[0],r[2],r[6]))
        if top:
            a=top[0]
            yield (rule,mode,name,len(top),sum(t[0]>=16 for t in top),sum(t[0]>=20 for t in top),
                  sum(t[0]>=24 for t in top),a[0],sum(t[0]==a[0] for t in top),a[2],a[4],a[6],a[8])
        else:yield (rule,mode,name,0,0,0,0,0,0,'','','','')


def main():
    check()
    summary_rows=[];words=[];catalog=[];ag=[];unequal=[]
    for rule in RULES:
        saved={};idx={};cmb=[]
        for mode in MODES:
            pack=list(pieces(mode,rule))
            if rule=='raw':
                assert [(x.pg,x.name,x.offset,x.words) for x in pack]==list(sections(mode))
            saved[mode]=pack
            idx[mode]=defaultdict(list)
            for x in pack:idx[mode][x.name].append(x)
            pairs=list(hits(pack,LIMIT))
            rows=[compare(pack[x],i,pack[y],j,n) for x,i,y,j,n in pairs]
            if mode=='ZL':cmb=pairs
            catalog.extend((rule,mode,*r) for r in rows if r[0]>=16)
            long_words=list(boxes(pack,rule))
            unequal.extend((rule,mode,*r) for r in unbalanced(pack,rule))
            words.extend((rule,mode,*r) for r in long_words)
            summary_rows.extend(summary(rows,rule,mode))
            print(rule,mode,len(rows),max(r[0] for r in rows),len(long_words),'long word matches',flush=True)
        res=[]
        for x,i,y,j,n in cmb:
            res.extend(agreed(saved['ZL'][x],i,saved['ZL'][y],j,n,[idx['ZL'],idx['IT']]))
        assert len(set(res))==len(res)
        summary_rows.extend(summary(res,rule,'both'))
        ag.extend((rule,*r) for r in res)
    table('joined_chars.tsv','rule mode sample ge12 ge16 ge20 ge24 maximum n_max start1 text1 start2 text2',summary_rows)
    table('joined_long.tsv','rule mode '+FIELDS,sorted(catalog,key=lambda r:(r[0],r[1],-r[2],r[4],r[8])))
    table('joined_both.tsv','rule '+FIELDS+' IT1 IT2',sorted(ag,key=lambda r:(r[0],-r[1],r[3],r[7])))
    table('joined_five.tsv','rule mode n normalized line1 pos1 count1 text1 line2 pos2 count2 text2 page1 page2 sha256',words)
    table('joined_unequal.tsv','rule mode n normalized line1 pos1 count1 text1 line2 pos2 count2 text2 page1 page2 sha256',unequal)


if __name__=='__main__':main()
