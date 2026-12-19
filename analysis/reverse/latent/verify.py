"""Reproduce the draws, check normalization, EM and optional refit against held-out mutations."""
import csv,copy
from hmm import *

def same(a,b):
    for k in vars(a):
        np.testing.assert_allclose(getattr(a,k),getattr(b,k),atol=1.e-12,rtol=1.e-10)

def all_paths(m,g,w):
    for path in itertools.product(range(len(m.letter)),repeat=len(w)):
        p = m.begin[g,path[0]]*m.exit[g,path[-1],-1]
        for j,s in enumerate(path):
            p *= m.letter[s,INDEX[w[j]]]
            if j:
                p *= m.exit[g,path[j-1],s]
        yield path,p

def check_em():
    cs = [Counter({'y':3,'ai':2,'cho':1}),Counter({'ee':5,'a':2,'ai':4})]
    m = initialize(cs)
    expected_start = np.zeros_like(m.begin)
    expected_letter = np.zeros_like(m.letter)
    expected_edges = np.zeros_like(m.exit)
    for g,c in enumerate(cs):
        for w,freq in c.items():
            terms = list(all_paths(m,g,w))
            partition = sum(p for _,p in terms)
            assert np.isclose(partition,m.probability(w)[g],rtol=1.e-11,atol=0.)
            for path,p in terms:
                weight = freq*p/partition
                expected_start[g,path[0]]+=weight
                for j,s in enumerate(path):
                    expected_letter[s,INDEX[w[j]]]+=weight
                    if j:
                        expected_edges[g,path[j-1],s]+=weight
                expected_edges[g,path[-1],-1]+=weight
    exact = Model(m.mix,shrink(expected_start,.1),norm(expected_letter+.02),shrink(expected_edges,.02))
    same(exact,em(m,list(map(batch,cs)))[0])

def main(refit):
    check_em()
    print('Explicit paths and one EM step agree')
    with (HERE/'loss.tsv').open() as f:
        scores = {(r['ed'],r['q']):(int(r['n']),float(r['bits'])) for r in csv.DictReader(f,delimiter='\t')}
    for ed in ('ZL','IT'):
        ps = pages(ed)
        all_books = [read_book(ed,'latent',i) for i in range(6)]
        for book in all_books:validate(ps,book)
        for f,group in enumerate(FOLDS):
            changed = copy.deepcopy(ps)
            for p in changed:
                if p['q'] in group:
                    for line in p['lines']:
                        line['words'] = [('zzzz' if w else '') for w in line['words']]
            masked = layout([p for p in changed if p['q'] in group])
            real = [p for p in ps if p['q'] in group]
            assert masked==layout(real)
            model = load(file(ed,f))
            control = load(WEIGHTS/f'{ed}_{f}_visible.npz')
            if refit:
                train = [p for p in changed if p['q'] not in group]
                fitted,control_fit,_ = fit(train)
                same(model,fitted)
                same(control,control_fit)
            for g in range(2):
                for w in ('a','ch','aii'):
                    val = sum(p for path,p in all_paths(model,g,w))
                    assert np.isclose(val,model.probability(w)[g],rtol=1.e-11,atol=0.)
                for m in (model,control):
                    A = m.exit[g,:,:-1]
                    b = m.exit[g,:,-1]
                    total = np.linalg.solve(np.eye(len(A))-A,b)
                    assert np.allclose(total,1.)
            # Scalar backward recursion, independent of the forward scorer.
            for q in group:
                c = Counter((g,w) for qi,g,p,w in words(real) if qi==q)
                score = 0.
                for (g,w),n in c.items():
                    val = model.exit[:,:,-1].copy()
                    for i in range(len(w)-1,-1,-1):
                        val *= model.letter[:,INDEX[w[i]]]
                        if i:
                            val = np.einsum('gij,gj->gi',model.exit[:,:,:-1],val)
                    probs = (val*model.begin).sum(1)
                    score -= n*np.log2(probs[LANG.index(g)] if g in LANG else model.mix@probs)
                count,expected = scores[ed,q]
                assert count==sum(c.values()) and abs(score-expected)<1.e-6
            for seed,book in enumerate(all_books):
                regen = sample(model,masked,ed,f,seed)
                assert all(book[p]==rows for p,rows in regen.items())
            print(ed,group,'probabilities, loss, grid and six seeded samples agree',
                  '(refit after target mutation)' if refit else '(saved weights)',flush=True)
if __name__=='__main__':main('--refit' in sys.argv)
