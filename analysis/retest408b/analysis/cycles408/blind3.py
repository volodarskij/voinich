"""Fresh hidden tests with blank negatives, no encoded names present in the generator."""
from blind_make import emit,targets,PAGES,SIG,data,sequences,random,json,hashlib,secrets
from core import B,write,read,Path,defaultdict,Counter,re
import sys
D=B/'challenge3'
def lock(f,items):
    (D/f).write_text(''.join(hashlib.sha256((D/t).read_bytes()).hexdigest()+'  '+t+'\n' for t in items))
def check(f):
    for line in (D/f).read_text().splitlines():
        h,q=line.split();assert hashlib.sha256((D/q).read_bytes()).hexdigest()==h
def get(name):return [json.loads(s) for s in (D/name).read_text().splitlines()]
def series(seed,n=24):
    inputs=emit(seed,n)
    rng=random.Random(seed^6593418)
    base=sequences(data('IT'),True,False)
    signals={p:'?'.join(s for a,j,s in base[SIG[p]] if a.split('.')[0]==p) for p in SIG}
    tables=defaultdict(list)
    for s in signals.values():
        for segment in s.split('?'):
            v='^^'+segment
            for j in range(2,len(v)):
                for l in [0,1,2]:tables[v[j-l:j]].append(v[j])
    def synth(n):
        word='^^'
        for i in range(n):
            suffix=word[-2:]
            while suffix not in tables:suffix=suffix[1:]
            word+=rng.choice(tables[suffix])
        return word[2:]
    def background(src):return '?'.join(synth(len(u)) for u in src.split('?'))
    def implant(raw,c):
        opts=[j for j in range(len(raw)-len(c)+1) if '?' not in raw[j:j+len(c)]]
        j=rng.choice(opts)
        return raw[:j]+c+raw[j+len(c):]
    cases=[]
    for p,g in zip(*(s.splitlines() for f,s in inputs),strict=True):
        u,t=json.loads(p),json.loads(g)
        if t['kind']=='alternate':continue
        pos=t['kind'] in ('direct','variable')
        if not pos:
            t=dict(kind='original' if t['kind']=='local' else 'markov',ordered=t['ordered'],plain=None)
            u['mystery']=' '.join(synth(len(w)) for w in u['mystery'].split())
        rows=[]
        for i,parts in enumerate(t['ordered']):
            row=[]
            for p in parts:
                s=signals[p];v=background(s) if t['kind']!='original' else s
                if pos:v=implant(v,t['inserted'][i])
                assert len(v)==len(s) and [j for j,x in enumerate(v) if x=='?']==[j for j,x in enumerate(s) if x=='?']
                row.append(v)
            rows.append(row)
        u['train']=[r[0] for r in rows];u['test']=[r[1] for r in rows if len(r)>1]
        cases.append((u,t))
    rng.shuffle(cases)
    for i,(u,t) in enumerate(cases):u['id']=t['id']='N%03d'%(i+1)
    return cases
def prepare():
    D.mkdir(exist_ok=True)
    seed=D/'seed.txt'
    if not seed.exists():seed.write_text(str(secrets.randbits(96))+'\n')
    cases=series(int(seed.read_text()))
    for i,f in enumerate(['puzzles.jsonl','truth.jsonl']):
        (D/f).write_text(''.join(json.dumps(z[i],sort_keys=True)+'\n' for z in cases))
    lock('inputs.sha256',['puzzles.jsonl','truth.jsonl','seed.txt'])
def solve():
    import blind_run,blind2
    path=D/'puzzles.jsonl'
    a=blind_run.solve(path,D/'initial.jsonl')
    b=blind2.solve2(get('puzzles.jsonl'))
    (D/'predictions.jsonl').write_text(''.join(json.dumps(z,sort_keys=True)+'\n' for z in a+b))
    lock('commit.sha256',['puzzles.jsonl','initial.jsonl','predictions.jsonl'])
def evaluate():
    check('commit.sha256');check('inputs.sha256')
    t={i['id']:i for i in get('truth.jsonl')};p={u['id']:u for u in get('puzzles.jsonl')}
    a=get('predictions.jsonl');assert len(t)==len(p)==96
    assert len(set((row['id'],row['step']) for row in a))==len(a)==576
    table=[];summary=defaultdict(Counter)
    for row in a:
        i=row['id'];truth=t[i];kind=truth['kind'];src=p[i]['mystery'];expected=truth['plain'];ans=row['answer']
        assert len(src.split())==len(ans.split())==5
        assert ' '.join(''.join(row['fixed'].get(ch,'?') for ch in w) for w in src.split())==ans
        if expected:assert ' '.join(''.join(truth['mapping'][c] for c in w) for w in src.split())==expected
        full='?' not in ans
        obs=Counter(trials=1,accepted=int(row['count']>0),unique=int(row['count']==1),
            complete=int(full),read=int(expected==ans),written=sum(c!='?' and c!=' ' for c in ans),tables=int(row['count']))
        summary[kind,row['step']].update(obs)
        table.append((i,kind,row['step'],*obs.values(),src,expected or '',ans))
    write('blind3_answers.tsv','id family step '+' '.join(obs)+' coded truth answer',table)
    write('blind3_summary.tsv','family step '+' '.join(obs),[(*k,*v.values()) for k,v in sorted(summary.items())])
if __name__=='__main__':
    {'prepare':prepare,'solve':solve,'grade':evaluate}[sys.argv[1]]()
