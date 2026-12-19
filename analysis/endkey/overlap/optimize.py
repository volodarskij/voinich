"""End-to-end certificate for the minimum under distinct nonempty word readings."""
from allbest import *
from bound import solve,compile_solver,tempfile

def printable(s):return s or '∅'

def assignment(a,v,ans):
    # A single arbitrary orientation among symmetric assignments.
    y,d,b,f,g=v
    te=dict(zip(ALT,(y,*sorted(set(a)-{y}))))
    te.update(dict(zip(('edy','eedy','ey','eey'),(d,b,f,g))))
    cells=list(csv.DictReader((B/'cells.tsv').open(),delimiter='\t'))
    E={r['E_start'] for r in cells if r['E_start']}
    Aset={r['A_start'] for r in cells if r['A_start']}
    named={'B':['qok','ok'],'F':['sh'],'D':['ch','ot'],'J':['k','lk','qot'],'E':sorted(E-Aset)}
    pat=patterns(a,v)
    starts={}
    groups=defaultdict(list)
    for name,val,t in ans:groups[name].append(t)
    for group in NEED:
        if group=='A':named[group]=sorted(Aset-starts.keys())
        role=named[group]
        shifts={'B':['','ed','eed'],'F':['','ed','e'],'D':['','ed']}.get(group,[''])
        assert len(role)==len(groups[group])
        for p,t in zip(role,groups[group]):
            for x,u in zip(shifts,pat[group][0]):starts[p+x]=t+u
    assert len(set(starts.values()))==len(starts)==42
    words={}
    for r in cells:
        options={starts[r[j+'_start']]+te[r[j+'_end']] for j in ('E','A') if r[j+'_start']}
        assert len(options)==1
        words[r['word']]=options.pop()
    assert len(set(words.values()))==len(words)==234
    return starts,te,words

def main():
    c=next(c for name,c in bank() if name=='LatinAll')
    rev=index(c,True,5)[1]
    with tempfile.TemporaryDirectory() as name:
        stats,rows=solve(compile_solver(Path(name)),c,7,rev)
    assert len(rows)==stats['possible']
    print('Candidates through seven (including empty)',stats)
    write('bounds.tsv','floor a1 a2 a3 a4 a5 Y D B F G',rows)
    lib=Library(c)
    results=[];readings=[];out=[]
    for empty,k in [(True,6),(False,7)]:
        n,row,ans=scan(lib,rows,k-1,True,empty)
        assert not ans
        sols=paths(lib,rows,k,True,empty)
        ok=[]
        for a,v,ans in sols:
            starts,ends,words=assignment(a,v,ans)
            if '' in words.values():
                print('discarding erased word',next(w for w,x in words.items() if not x))
                continue
            assert sum(w not in c for w in words.values())==k
            assert empty or '' not in set(starts.values())|set(ends.values())
            ok.append((a,v,ans))
            code=str(k)+'-'+str(len(ok))
            results.append([code,*[printable(ends[s]) for s in ALT+SUF[:-1]],*[printable(starts[p]) for p in ('qok','ok','sh','ch','ot')],k])
            for w,x in words.items():
                readings.append([code,w,x,c[x]])
            out.append({'id':code,'a':a,'v':v,'groups':ans,'starts':starts,'ends':ends})
            print('best',code,v,[(s,starts[s]) for s in ('qok','ok','sh','ch','ot')],'absent',[(w,x) for w,x in words.items() if not c[x]])
        assert ok
    write('best.tsv','id '+' '.join(ALT+SUF[:-1])+' qok ok sh ch ot missing',results)
    write('certificate.tsv','id word example_reading dictionary_count',readings)
    (B/'keys.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
