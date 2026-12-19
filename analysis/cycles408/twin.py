"""Replay the pair apium/opium and its continuations."""
from wheel_examples import *
subs={'margin':'o','apium':'x','opium':'l','open':'?'}
def modified(s,row):
    return cut(s,'an').replace('o',row) # only f has row o
def run():
    b=Bank();w,nums,_=dataset('ZL','an')
    lex=defaultdict(set)
    for book in load().values():
        for word in book:lex[len(word)].add(word)
    out=[];summs=[];longer=[]
    for ed in FILES:
        w,nums,_=dataset(ed,'an')
        for title,row in subs.items():
            selected=matches(b,[modified(x,row) for x in w])[:,0,0]
            cnt=nums[:,1];hit=((selected>>10)&1)
            fc=np.array([int('o' in cut(x,'an')) for x in w])
            summs.append([ed,title,row,cnt.sum(),cnt@hit,cnt@fc,cnt@(fc*hit)])
            raw=data(ed); t=raw['f1r.1'][2]
            assert t.split('.')[0]=='fachys'
            for variant in (['cth','oto'] if ed=='ZL' else ['cth']):
                v=t.replace('?',variant) if ed=='ZL' else t
                for mode in ('word','line'):
                    k=3
                    for j,u in enumerate(re.split('[.,]',v),1):
                        z=modified(u,row)
                        p=decode(z,0,k,10)
                        possible=sorted(l for l in lex[len(z)] if re.fullmatch(p.replace('?','.'),l))
                        out.append([ed,title,variant,mode,j,k,u,z,p,len(possible),' '.join(possible[:9])])
                        if mode=='line':k=(k+10*len(z))%P
            for mode in ('word','line','page'):
                k=3;gap=False
                for a,(kind,orig,s) in raw.items():
                    if not a.startswith('f1r.') or not kind.startswith('P'):continue
                    if mode=='line':k=3;gap=False
                    for j,u in enumerate(re.split('[.,]',s.strip('.,')),1):
                        if mode=='word':k=3;gap=False
                        if '?' in u:gap=True
                        if gap or not u:continue
                        z=modified(u,row)
                        p=decode(z,0,k,10)
                        longer.append([ed,title,mode,a,j,k,u,z,p])
                        k=(k+10*len(z))%P
    write('twin_first.tsv','ed read variant reset pos start token rows result n examples',out)
    write('twin_more.tsv','ed read reset addr pos start token rows result',longer)
    write('twin_summary.tsv','ed read row n possible with_f with_f_possible',summs)
if __name__=='__main__':run()
