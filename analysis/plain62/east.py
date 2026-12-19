from anagram import *
import run,anyword,extend,paths,string
def cleaned():
    return {k:[w for w in block if w not in ('פ','ס')] for k,block in hebrew().items()}
def encoded():
    books=cleaned()
    abc=sorted(set(''.join(itertools.chain(*books.values()))))
    assert len(abc)==22
    return {k:''.join(w).translate(str.maketrans(''.join(abc),string.ascii_lowercase[:22])) for k,w in books.items()}
def inward(lines):
    for typ,ls in [('eva',lines),('joined',[[compact(w) for w in l] for l in lines])]:
        for right in [0,1]:
            for first in [0,1]:
                result=''
                for row in ls:
                    a=row[::-1] if right else row
                    result+=''.join(a[-1-j//2][-1+first] if j%2 else a[j//2][-first] for j in range(len(a)))
                yield typ+'.inward.'+str(right)+str(first)+'+',result
                yield typ+'.inward.'+str(right)+str(first)+'-',result[::-1]
def main():
    lib=encoded()
    western=sources()
    print('Hebrew',len(lib),sum(map(len,lib.values())),flush=True)
    results=[];totals=[];out=[]
    for v in ['trial','ZL','IT','shuffle']:
        q=[(b['id'],b['lines'],False) for b in json.loads((D/'trial/blind.json').read_text())] if v=='trial' else list(real('IT' if v=='IT' else 'ZL',v=='shuffle'))
        subset=[(k,l) for k,l,w in q if not w]
        hits,coverage,_,_=run.engine(western,((k,inward(l)) for k,l in subset))
        results.extend([('west',v,*row) for row in hits])
        if v=='trial':
            p=next(x for x in json.loads((D/'trial/truth.json').read_text()) if x['id']=='P01')
            assert any(r[0]=='P01' and r[2]==0 and r[3]==p['source'] and r[4]==p['start'] and r[5]==p['length'] for r in hits)
        totals.append(('west',v,'inward',sum(s for _,_,s in coverage),len(hits)))
        print(totals[-1],flush=True)
        if v=='trial':continue
        hits,coverage,_,_=run.engine(lib,((k,itertools.chain(paths.paths(l,w),() if w else inward(l))) for k,l,w in q))
        results.extend([('hebrew',v,*row) for row in hits])
        totals.append(('hebrew',v,'paths+inward',sum(s for _,_,s in coverage),len(hits)))
        print(totals[-1],flush=True)
        seq=anyword.allrows(subset)+[(p,k+sign,l[::d]) for p,r in subset for k,l in extend.additional(r) if len(l)>=59 for sign,d in [('+',1),('-',-1)]]
        hits=anyword.solve(seq,lib)
        out.extend([(v,*h) for h in hits])
        totals.append(('hebrew',v,'any+extra',sum(sum(w[i:i+59].count(anyword.UNSEEN)<=5 for i in range(len(w)-58)) for _,_,w in seq),len(hits)))
        print(totals[-1],flush=True)
    write('east.tsv',totals,'family version rules windows hits')
    write('east_paths.tsv',results,'family version sample rule at source start length predicted')
    write('east_any.tsv',out,'version page order pos source start alphabet after_hits after_n')
if __name__=='__main__':main()
