"""Check that every genuine token contributes exactly len(word)+1 observations."""
from model import *
for docs in split():
    lengths=torch.tensor([len(w)+1 for row in words(docs) for w in row])
    for kind in MODELS:
        mat,lens=encode(docs,kind)
        ctr=torch.bincount(mat[:,:,6].reshape(-1))[1:]
        assert torch.equal(ctr,lengths)
        assert torch.equal(mat[:,:,6].ne(0).sum(1),lens)
        assert torch.all(mat[:,0,0]==0)
        print(kind,len(docs),int(ctr.sum()))
    # Scoring a page by itself should return the same answer as a batched call.
    for kind in ['word','line','block']:
        subset=docs[:2]
        bundled=score(subset,kind)
        individual=np.vstack([score([doc],kind) for doc in subset])
        err=np.max(np.abs(bundled-individual))
        print('single_vs_batched',kind,len(docs),float(err))
        assert err<.001
