import repeat as R
from lex import *
for ed,join in [(None,False),('ZL',False),('ZL',True),('IT',False)]:
    W,L,S,P=R.corpus(ed,join)
    A=R.groups(W);I=np.array(S[3])
    R.N=len(set(W));R.leaf=R.groups([re.match('f[0-9]+',L[i][0])[0] for i in I])
    R.quire=R.groups([L[i][1] for i in I])
    tags={i:k for k,v in P.items() for i in v}
    print(ed,join,len(I))
    for mode in ['middle','edge']:
        m=R.groups([(L[i][0],W[i+1],tags[i+2][1][1] if mode=='edge' else 0) for i in I])
        R.test(A[I],A[I+1],A[I+2],m,mode,499)
