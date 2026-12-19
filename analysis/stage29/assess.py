from new_order import D
import hashlib,csv
from collections import Counter
def table(name):
    return list(csv.DictReader((D/name).open(),delimiter='\t'))
def main():
    assert hashlib.sha256((D/'blind/answer.tsv').read_bytes()).hexdigest()=='e267cfd9b9bc498447c19ec0f2ad71ffbfc43d8cb4f66e2ee6b39f2f12c1837e'
    a={v['id']:int(v['vote']) for v in table('blind/answer.tsv')}
    records=table('key.tsv')
    assert len(a)==len(records)
    with (D/'test.tsv').open('w') as file:
        t=csv.DictWriter(file,fieldnames=list(records[0])+['vote','score'],delimiter='\t',lineterminator='\n')
        t.writeheader()
        for v in records:
            pred=a[v['id']]
            v.update(vote=pred,score=(1+pred*int(v['order']))/2)
            t.writerow(v)
    for tag in ('kind','Q'):
        for f in sorted({r[tag] for r in records}|{'all'}):
            z=[v['score'] for v in records if v[tag]==f or f=='all']
            print(f,len(z),sum(z),round(sum(z)/len(z),4),[z.count(k) for k in (1,.5,0)])
if __name__=='__main__':main()
