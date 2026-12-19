"""Held-out losses and descriptive examples from a single prespecified fit."""
from hmm import *
from collections import defaultdict

def exact_test(values):
    sims = np.zeros(1)
    for x in values:
        sims = np.r_[sims+x,sims-x]
    return np.mean(np.abs(sims)>=abs(sum(values))-1.e-8)

def probable_path(m,w,g):
    v = m.begin[g]*m.letter[:,INDEX[w[0]]]
    track = []
    for c in w[1:]:
        score = v[:,None]*m.exit[g,:,:-1]
        track.append(score.argmax(0))
        v = score.max(0)*m.letter[:,INDEX[c]]
    v *= m.exit[g,:,-1]
    states = [int(np.argmax(v))]
    for row in track[::-1]:
        states.append(int(row[states[-1]]))
    return '-'.join(map(str,states[::-1])),v.max()/m.probability(w)[g]

def per_edition(ed,losses,summary,detail,perlang):
    ps = pages(ed)
    quire = defaultdict(list)
    bylang = defaultdict(list)
    for f,group in enumerate(FOLDS):
        model = load(file(ed,f))
        control = load(WEIGHTS/f'{ed}_{f}_visible.npz')
        assert np.array_equal(model.mix,control.mix)
        test = [p for p in ps if p['q'] in group]
        memo = {}
        for q,g,p,w in words(test):
            if w not in memo:
                memo[w] = model.probability(w),control.probability(w)
            prob,vis = memo[w]
            weights = np.eye(2)[LANG.index(g)] if g in LANG else model.mix
            value = -np.log2([weights@prob,weights@vis,model.mix@prob])
            assert np.isfinite(value).all()
            quire[q].append(value)
            bylang[g].append(value)
            detail.append(dict(ed=ed,fold=group,q=q,page=p,lang=g,word=w,bits=round(value[0],8),
                               visible_bits=round(value[1],8),no_lang_bits=round(value[2],8)))
    totals = []
    for q in sorted(quire):
        bits = np.array(quire[q]).sum(0)
        totals.append(bits)
        losses.append(dict(ed=ed,model='latent',q=q,n=len(quire[q]),bits=round(bits[0],8),
                           visible_bits=round(bits[1],8),no_lang_bits=round(bits[2],8)))
    totals = np.array(totals)
    n = sum(map(len,quire.values()))
    for i,method in enumerate(['latent','visible','no_lang']):
        v = totals[:,i]-totals[:,0]
        record = dict(ed=ed,method=method,n=n,bits_per_word=round(totals[:,i].sum()/n,8),
                      gain_of_latent=round(v.sum()/n,8),latent_wins=int((v>0).sum()),
                      quires=len(quire),p=round(exact_test(v),8) if i else '')
        summary.append(record)
        print(record)
    for g,values in bylang.items():
        avg = np.mean(values,axis=0)
        perlang.append(dict(ed=ed,lang=g,n=len(values),latent=avg[0],visible=avg[1],no_lang=avg[2]))

def examples():
    # Exploratory interpretation after seeing the ZL model held out on T.
    model = load(file('ZL',0))
    assert FOLDS[0]=='T'
    states = []
    for i in range(K):
        def top(row,names):
            return ', '.join(f'{names[j]}={row[j]:.5f}' for j in np.argsort(-row)[:4])
        states.append(dict(state=i,letters=top(model.letter[i],ABC),start_A=model.begin[0,i],
                           start_B=model.begin[1,i],transition_A=top(model.exit[0,i],list(range(K))+['END']),
                           transition_B=top(model.exit[1,i],list(range(K))+['END']),
                           end_A=model.exit[0,i,-1],end_B=model.exit[1,i,-1]))
    write(HERE/'states.tsv',states)
    held = [p for p in pages('ZL') if p['q']=='T']
    assert all(p['lang']=='B' for p in held)
    real = Counter(w for q,g,p,w in words(held))
    mock = Counter()
    for seed in range(6):
        b = read_book('ZL','latent',seed)
        mock.update(w for p in held for row in b[p['id']] for w in row if w)
    n = sum(real.values())
    assert sum(mock.values())==6*n
    selected = ['qokedy','qokeedy','chedy','shedy','cthy','ckhy','dy','dn','daiin','daiiy','aiin','aiiy','y','ykal']
    selected += [w for w,_ in real.most_common(30)]
    selected += [w for w,_ in mock.most_common(30)]
    rows = []
    for w in dict.fromkeys(selected):
        path,share = probable_path(model,w,1)
        p = model.probability(w)[1]
        rows.append(dict(word=w,real=real[w],expected=n*p,mean_generated=mock[w]/6,
                         bits=-np.log2(p),path=path,posterior_of_path=share))
    write(HERE/'examples.tsv',rows)

if __name__=='__main__':
    losses,summary,detail,perlang = [],[],[],[]
    for ed in ('ZL','IT'):per_edition(ed,losses,summary,detail,perlang)
    for name,rows in [('loss',losses),('summary',summary),('language',perlang),('word_loss',detail)]:
        write(HERE/(name+'.tsv'),rows)
    examples()
