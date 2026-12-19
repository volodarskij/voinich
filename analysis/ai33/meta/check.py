"""Metamorphic tests on pilot keys, before blind inference."""
from features import stats
from make import AZ,TRAIN,CLASSES,book
import numpy as np
import random

for j,c in enumerate(CLASSES):
    words,_,_=book(TRAIN[0],0,c,1100+j*30)
    a,d,_=stats(words)
    rng=random.Random(44)
    key=str.maketrans(AZ,''.join(rng.sample(AZ,26)))
    b,_,_=stats([w.translate(key) for w in words])
    np.testing.assert_allclose(a,b,atol=1e-6)
    rng.shuffle(words)
    e,_,_=stats(words)
    n=sum(d[:2])
    np.testing.assert_allclose(a[:n],e[:n],atol=1e-6)
    assert np.abs(a[n:]-e[n:]).max()>.001
print('OK. Letter relabeling and word-order ablation, all five families.')
