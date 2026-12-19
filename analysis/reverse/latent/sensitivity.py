"""Exploratory analysis of one failure. Never used to generate a book."""
from evaluate import probable_path
from hmm import *
def main():
    ps = pages('ZL')
    train = [p for p in ps if p['q']!='T']
    test = Counter(w for q,g,p,w in words(ps) if q=='T')
    rows = []
    n = sum(test.values())
    for seed in range(74672,74678):
        if seed==74672:
            model = load(file('ZL',0))
        else:
            model,_,_ = fit(train,seed)
            model.store(WEIGHTS/f'extra_ZL_T_{seed}.npz')
        v = -sum(f*np.log2(model.probability(w)[1]) for w,f in test.items())/n
        record = dict(seed=seed,n=n,bits_per_word=v)
        for w in ['daiin','daiiy','aiin','aiiy','chedy','chedn']:
            record[w] = model.probability(w)[1]*n
            record['end_'+w] = probable_path(model,w,1)[0].split('-')[-1]
        rows.append(record)
    write(HERE/'sensitivity.tsv',rows)
if __name__=='__main__':main()
