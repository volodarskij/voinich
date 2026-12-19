"""Find concealed passages by exact parameterized matching and independently forecast."""
from bank import *
from paths import paths,real
import bisect,subprocess,tempfile,os,random,collections
EXE=os.environ.get('MATCH_EXE',str(D/'matcher'))
def engine(bank,probes):
    data='#'.join(bank.values())
    offsets=[]; names=list(bank)
    pos=0
    for t in bank.values():offsets.append(pos);pos+=len(t)+1
    ids=[];counts=[]; families=collections.defaultdict(lambda:[0,0]);nameset=set()
    with tempfile.TemporaryFile() as output:
        p=subprocess.Popen([EXE],stdin=subprocess.PIPE,stdout=output,bufsize=1<<20)
        p.stdin.write(data.encode()+b'\n')
        for label,seqs in probes:
            count=size=0
            for key,seq in seqs:
                assert seq.isascii() and '\n' not in seq and '#' not in seq
                n=sum(max(0,len(s)-34) for s in seq.split('|'))
                if n==0:continue
                ids.append((label,key))
                nameset.add(key)
                p.stdin.write(seq.encode()+b'\n')
                count+=1;size+=n
                family='.'.join(key.rstrip('+-').split('.')[:2])
                families[family][0]+=1;families[family][1]+=n
            counts.append((label,count,size))
        p.stdin.close()
        if p.wait():raise RuntimeError('matcher error')
        output.seek(0)
        hits=[]
        for l in output:
            i,j,k,length,predict=map(int,l.split())
            label,rule=ids[i];h=bisect.bisect_right(offsets,k)-1
            hits.append((label,rule,j,names[h],k-offsets[h],length,predict))
    return hits,counts,sorted(nameset),[(k,*v) for k,v in sorted(families.items())]
def verify():
    rng=random.Random(741)
    bank={str(i):''.join(rng.choices('abcdefghi',k=n)) for i,n in enumerate([20,34,35,77,91])}
    seqs={}
    for i in range(50):
        original=rng.choice([bank['3'],bank['4']])
        fresh=str.maketrans('abcdefghi','qwertyuio')
        seq=original.translate(fresh)
        seq='v'*rng.randrange(12)+seq
        j=rng.randrange(len(seq))
        seqs[str(i)]=seq[:j]+rng.choice(['|','x','r'])+seq[j+1:]
    bank['5']='a'*65
    seqs['51']='c'*66
    fast=engine(bank,[('self',seqs.items())])[0];brute=[]
    for rule,s in seqs.items():
        for j in range(len(s)-34):
            for source,t in bank.items():
                for k in range(len(t)-34):
                    a={};b={};l=known=0
                    for x,y in zip(s[j:],t[k:]):
                        if x=='|' or a.setdefault(x,y)!=y or b.setdefault(y,x)!=x:break
                        if 35<=l<59 and x in s[j:j+35]:known+=1
                        l+=1
                    if l>=35:brute.append(('self',rule,j,source,k,l,known))
    assert sorted(fast)==sorted(brute)
    print('All checks passed:',len(brute))
def batch(name,probes):
    hits,stats,rules,byfamily=engine(sources(),probes)
    write(name+'_hits.tsv',hits,'sample rule at source start length predicted')
    write(name+'_coverage.tsv',stats,'sample paths windows35')
    write(name+'_families.tsv',byfamily,'family paths windows35')
    write(name+'_rules.tsv',[(x,) for x in rules],'rule')
    print(name,len(rules),sum(n for l,n,w in stats),sum(w for l,n,w in stats),len(hits),max((r[5] for r in hits),default=0),flush=True)
    return hits
def blind():
    books=json.loads((D/'trial/blind.json').read_text())
    hits=batch('blind',((b['id'],paths(b['lines'])) for b in books))
    preds=[]
    for b in books:
        label=b['id']
        options=[r for r in hits if r[0]==label and r[2]==0 and r[5]>=59 and r[6]>=16]
        if options:
            best=min(options,key=lambda r:(-r[5],-r[6],r))
            preds.append(best)
        else:preds.append((label,'-',0,'-',-1,0,0))
    write('predictions.tsv',preds,'sample rule at source start length predicted')
if __name__=='__main__':
    action=sys.argv[1]
    if action=='verify':verify()
    elif action=='blind':blind()
    else:
        assert action in ['ZL','IT','shuffle']
        batch(action,((k,paths(rows,wide)) for k,rows,wide in real('IT' if action=='IT' else 'ZL',action=='shuffle')))
