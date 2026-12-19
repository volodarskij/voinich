import numpy as np
def automorphisms():
    # Extend images of 1,2,4,8,16 one independent column at a time.
    inside=np.isin(np.arange(32),np.arange(2,21))
    def walk(m):
        if len(m)==32:
            yield m
            return
        for x in range(1,32):
            if x not in m:
                a=m+[x^i for i in m]
                if all(inside[i]==inside[j] for i,j in enumerate(a[len(m):],len(m))):
                    yield from walk(a)
    return np.array(list(walk([0])))
if __name__=='__main__':print(automorphisms().shape)
