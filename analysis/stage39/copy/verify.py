"""Cross-check selected simulations by reading the regenerated words literally."""
import sys
sys.dont_write_bytecode=True
from model import *

def scan(rows,a):
    ix=0
    S=[];B=defaultdict(set);segments={}
    for r in rows:
        ws=[]
        for w in r.words:
            m=re.fullmatch(r'(.*?)(i+)n',w)
            if m:
                w=m[1]+'i'*int(a[ix])+'n'
                ix+=1
            ws.append(w)
        if r.name in ['f76r.42','f81v.4','f84v.11']:
            segments[r.name]=' '.join(w or '?' for w in ws)
        for t,x in enumerate(ws):
            m=re.fullmatch(r'(.*?)(i+)n',x)
            if not m:continue
            def edited(y):
                return y!=x and re.fullmatch(m[1]+'i+n',y)
            if t+2<len(ws) and ws[t+1] and edited(ws[t+2]):
                B[x,ws[t+1],ws[t+2]].add(r.p)
            if t+5<len(ws) and all(ws[t:t+6]):
                _,b,c,y,v,w=ws[t:t+6]
                if edited(y) and b==v and c!=w and c[0]==w[0]:S.append((x,b,c[0],y))
    assert ix==len(a)
    specified=('dain','chey','l','daiin') in S and len(B['dain','dy','daiin'])>=2
    repeated={(x,y) for (x,u,y),ps in B.items() if len(ps)>=2}
    searched=any((x,y) in repeated for x,b,initial,y in S)
    return dict(specified=specified,searched=searched),segments

def main():
    report={}
    stats=json.load(open(HERE/'result.json'))
    for j,book in enumerate(['ZL','IT']):
        rows=iv.read(book)
        toks,pairs=prep(rows)
        probs,pars=background(toks,max(t[0] for t in toks))
        for i,m in enumerate(['C1','C0']):
            A=draw(toks,probs,pars,m,BASE+2*j+i)
            assert figures(pairs,A)==stats[book][m]['joint']
            if m=='C0':
                groups=defaultdict(list)
                for k,t in enumerate(toks):groups[t[1:3]].append(k)
                for indices in groups.values():
                    x=np.sort(A[indices],axis=0)
                    assert np.all(x==x[:,0:1])
            target=[h for h in pairs if h['kind']=='S' or
                    (h['kind']=='B' and h['name'] in ['f81v.4','f84v.11'] and h['ws'][1]=='dy')]
            assert len(target)==3
            def match(x,y):
                return np.logical_and.reduce([(A[h['a']]==x)&(A[h['z']]==y) for h in target])
            same,reverse=match(1,2),match(2,1)
            assert same[0] and not reverse[0]
            key=book+'_'+m
            entry=report[key]=dict(same=int(same[1:].sum()), reverse=int(reverse.sum()))
            first=np.flatnonzero(same)[1];rev=np.flatnonzero(reverse)[0]
            for col in [0,1,2,3,4,5,6,7,first,rev]:
                literal,lines=scan(rows,A[:,col])
                vector=figures(pairs,A[:,[col,1]])
                assert all(expected==vector[k]['obs'] for k,expected in literal.items())
                if col in [first,rev]:entry['copy_'+str(col)]=lines
            del A
    (HERE/'examples.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')

if __name__=='__main__':main()
