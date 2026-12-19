"""Sensitivity of the 1–2 letter model to abbreviations and the circular seam."""
from names import *
import subprocess,tempfile,os,sys,functools,io
def lists():
    yield 'signs',targets('signs')
    yield 'months',targets('months')
    for mask in product([0,1],repeat=4):
        t=targets('notes')
        m,r,o,n=mask
        t[6]='septe'+m*'m'+'b'+r*'r'
        t[7]='octe'+o*'m'+'bre'
        t[8]='noue'+n*'m'+'bre'
        yield 'm'+''.join(map(str,mask)),t
def grouped(d,g,b,circular,whole):
    # The longest target has 11 characters, the longest fit is no longer.
    out={}
    for block in zodiac(d):
        for a,s in block.items():
            pg=a.split('.')[0]
            vals=out.setdefault(pg,[])
            u=units(s,g)
            plus=circular and d[a][0]=='Cc'
            if whole:
                words=u.replace(',','').split('.')
                if b:words=[w[::-1] for w in words[::-1]]
                L=len(words)
                if plus:words+=words
                for j in range(L):
                    q=''
                    for word in words[j:j+L]:
                        q+=word
                        if '?' in q or len(q)>11:break
                        if q:vals.append(q)
            else:
                q=flat(u)
                if b:q=q[::-1]
                if plus:
                    assert len(q)>=11
                    q+=q[:10]
                vals.extend(re.findall('[A-Za-z]+',q))
    return {p:sorted(set(ss)) for p,ss in out.items()}
def jobs(size=10,whole=False,subset=None):
    rows=['1',''.join(chr(48+i) for i in range(size))]
    saved={}
    for ed in ['IT','ZL']:
        d=data(ed)
        for g,b,circ in product([True,False],[False,True],[False,True]):
            sets=grouped(d,g,b,circ,whole)
            pg=PAGES if size==10 else list(SIG)
            txt=['?'.join(s for p in pages.split() for s in sets[p]) for pages in pg]
            for label,names in lists():
                task=(ed,'joined' if g else 'simple','back' if b else 'forward',label+('_circle' if circ else '_line'))
                if subset is not None and task not in subset:continue
                answer=names if size==10 else [names[k] for k in SIG.values()]
                rows+=[' '.join(task),' '.join(answer)]+txt
                saved[task]=(txt,answer)
    return '\n'.join(rows)+'\n',saved
def launch(size,whole,subset):
    src,ctx=jobs(size,whole,subset)
    with tempfile.TemporaryDirectory() as t:
        exe=t+'/fit'
        subprocess.run(['g++','-O3','-std=c++17','-march=native','-fopenmp','-DIDENTITY_ONLY','-DNINPUT='+str(size)]+(['-DWHOLE'] if whole else [])+[str(B/'fit.cpp'),'-o',exe],check=True)
        res=subprocess.run([exe],input=src,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={**os.environ,'OMP_NUM_THREADS':'1'})
        if res.returncode:
            print(res.stderr[-1000:]);res.check_returncode()
        assert len(res.stdout.splitlines())==len(ctx)+1
        table={}
        for r in csv.DictReader(io.StringIO(res.stdout),delimiter='\t'):
            key=tuple(r[k] for k in ('ed','units','direction','list'))
            txt,answer=ctx[key]
            if int(r['tuples']):
                words,rules=r['witness'].split('|')
                cipher=words.split()
                z=dict(p.split('=') for p in rules.split())
                assert len(cipher)==len(answer)
                for s,t,w in zip(txt,answer,cipher):
                    assert (w in s.split('?') if whole else w in s) and ''.join(z[x] for x in w)==t
            table[key]=(int(r['tuples']),r['witness'])
        print(size,whole,len(table),sum(n>0 for n,w in table.values()),flush=True)
        return table
def main():
    write('spellings_lists.tsv','name '+' '.join(SIGNS),((k,*t) for k,t in lists()))
    a=launch(10,False,None)
    good={k for k,(n,w) in a.items() if n}
    b=launch(12,False,good)
    c=launch(10,True,good)
    r=[]
    for k,(n,w) in a.items():
        variant,mode=k[-1].split('_')
        r.append((*k[:-1],variant,mode,n,b.get(k,(0,''))[0],c.get(k,(0,''))[0],w,b.get(k,(0,''))[1],c.get(k,(0,''))[1]))
    write('spellings.tsv','ed units direction list seam ten twelve whole witness example12 example_whole',r)
    assert a['IT','joined','forward','m0100_line'][0]==28
    for row in r:
        if row[5]:print(row[:8])
if __name__=='__main__':main()
