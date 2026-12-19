"""Score the sealed answers. Does not fit a table or select a threshold."""
from core import *
import hashlib,json
def verified(folder='challenge',prefix='blind',n=120,methods=2,part=''):
    d=B/folder
    for f in ('inputs.sha256',part+'commit.sha256'):
        for line in (d/f).read_text().splitlines():
            sha,name=line.split()
            assert hashlib.sha256((d/name).read_bytes()).hexdigest()==sha
    def load(f):
        return [json.loads(row) for row in (d/(f+'.jsonl')).read_text().splitlines()]
    T={r['id']:r for r in load('truth')}
    P={r['id']:r for r in load('puzzles')}
    scores=[];total=defaultdict(Counter)
    predictions=load(part+'predictions')
    assert len(T)==len(P)==n and len(predictions)==n*methods
    assert len(set((a['id'],a['step']) for a in predictions))==n*methods
    for a in predictions:
        i=a['id'];g=T[i];case=P[i]
        codes=case['mystery'].split();plain=g['plain'].split()
        answer=a['answer'].split();mapping=a['fixed']
        assert len(codes)==len(answer)==len(plain)==5
        row=Counter()
        row['trials']=1
        row['accepted']=int(a['count']>0)
        row['unique']=int(a['count']==1)
        row['maps']=a['count']
        row['lines_read']=int(answer==plain)
        row['words']=len(answer)
        row['words_read']=sum(u==v for u,v in zip(answer,plain))
        for seq,text,output in zip(codes,plain,answer):
            assert ''.join(mapping.get(c,'?') for c in seq)==output
            assert len(text)==len(seq)
            for pos,(c,v) in enumerate(zip(seq,text)):
                master=g['switch'] if g['kind']=='alternate' and pos%2 else g['mapping']
                assert v==master[c]
                row['letters']+=1
                row['right']+=int(mapping.get(c)==v)
                row['wrong']+=int(c in mapping and mapping[c]!=v)
                row['unknown']+=int(c not in mapping)
        assert row['letters']==row['right']+row['wrong']+row['unknown']
        key=(g['kind'],a['step'])
        total[key].update(row);scores.append((i,*key,*row.values(),case['mystery'],g['plain'],a['answer']))
    head=' '.join(row)
    write((prefix+'_answers.tsv'),'id family step '+head+' coded truth answer',scores)
    write((prefix+'_summary.tsv'),'family step '+head+' accuracy',((*k,*(r[col] for col in row),r['right']/r['letters']) for k,r in sorted(total.items())))
    print((B/(prefix+'_summary.tsv')).read_text())
if __name__=='__main__':verified()
