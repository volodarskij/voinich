"""Recount predictions and verify that held-out targets cannot alter four-way guesses."""
from switches import *
for mode in ('ZL','IT','ZL+'):
    rows=load(B/('calls_'+mode+'.tsv'))
    n=len(rows)
    totals=[r for r in load(B/'models.tsv') if r['task']=='four' and r['subset']=='all' and r['mode']==mode]
    for row in rows:
        prob=[float(row[k]) for k in titles]
        assert abs(sum(prob)-1)<3e-6
        tail=V[row['target']][0]
        assert max(prob)==float(row[row['full'][:-len(tail)]])
    for field,t in zip(['freq','background','left_only','edges','full'],totals):
        assert abs(sum(r['target']==r[field] for r in rows)/n-float(t['accuracy']))<1e-6
    pairs=[r for r in load(B/'pair_cases.tsv') if r['mode']==mode]
    known=[r for r in rows if r['right'] in V and V[r['right']][0]!=V[r['target']][0]]
    assert len(pairs)==len(known)
    for p,r in zip(pairs,known):
        assert (p['line'],p['i'],p['first'],p['second'])==(r['line'],r['slot'],r['target'],r['right'])
    print(mode,n,len(pairs))
rng=np.random.default_rng(42)
g=np.arange(360)%3
z={k:rng.integers(2,size=len(g)) for k in 'QKT'}
def blind():
    q,_=cv(z,'T',z['Q'],g)
    _,k=cv(z,'TQ',z['K'],g)
    return np.vstack([q,k])[:,g==1]
before=blind()
for key in 'QK':z[key][g==1]=1-z[key][g==1]
np.testing.assert_allclose(before,blind(),atol=1e-12)
print('OK')
bench=[['mode','n','most_frequent_prefix','tail_majority','Q_iff_y','K_iff_q']]
collide=[['mode','line','slot','left','target','right','line_2','slot_2','left_2','target_2','right_2']]
for mode in ('ZL','IT','ZL+'):
    rows=[r for r in records(mode) if r.valid and r.word in V and r.left and r.right]
    freq=Counter(r.word for r in rows)
    per=Counter((r.q,r.word) for r in rows)
    naive=matches=0
    cells=defaultdict(list)
    for r in rows:
        t,q,k=V[r.word]
        c=np.array([freq[h+t]-per[r.q,h+t] for h in titles])
        all_c=np.array([sum(freq[w]-per[r.q,w] for w in V if w==h+V[w][0]) for h in titles])
        naive+=int(c.argmax()==q*2+k)
        matches+=int(all_c.argmax()==q*2+k)
        cells[t,r.pos,language[r.page],r.left[-1],r.right[0],r.left[0],r.right[-1]].append(r)
    bench.append([mode,len(rows),matches,naive,sum((r.left[-1]=='y')==V[r.word][1] for r in rows),
                  sum(V[r.word][1]==V[r.word][2] for r in rows)])
    for group in cells.values():
        for j,r in enumerate(group):
            for s in group[:j]:
                if r.word!=s.word:
                    collide.append([mode,r.line,r.number,r.left,r.word,r.right,s.line,s.number,s.left,s.word,s.right])
save('majority.tsv',bench)
save('contradictions.tsv',collide)
