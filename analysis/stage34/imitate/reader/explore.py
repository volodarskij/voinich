from collections import Counter, defaultdict
from pathlib import Path
from random import Random
here = Path(__file__).resolve().parent
def read(name):
    return [s.split('\t') for s in (here.parent/'packet'/name).read_text().splitlines()[1:]]
pages = {i:s.split() for i,s in read('pages.tsv')}
notes = read('notes.tsv')
lookup = defaultdict(list)
for i,words in pages.items():
    for k,w in enumerate(words):
        lookup[w].append((i,k))
endings = {'r','l','n','in','iin','ir'}
def scans(x,y):
    base = y[:-1]
    for i,k in lookup[x]:
        words = pages[i]
        for j,w in enumerate(words):
            if j != k and w.startswith(base) and len(w)>len(base):
                yield (i,w[len(base):],j-k,k,j,k-len(words),j-len(words))
if __name__ == '__main__':
    random = Random(421)
    ys = [y for _,_,x,y in notes]
    for rep in range(2):
        N = 1 if rep==0 else 20
        count=defaultdict(Counter)
        for t in range(N):
            if rep:random.shuffle(ys)
            for (b,n,x,_),y in zip(notes,ys):
                matches = list(scans(x,y))
                count['x'][min(10,len(lookup[x]))]+=1
                for lbl,key in zip(('e','gap','x0','y0','x1','y1'),range(1,7)):
                    count[lbl].update(set(m[key] for m in matches if m[1] in endings or key==1))
                for name,cond in [('near',lambda m:m[2]==1),('inv',lambda m:m[2]==-1),('any',lambda m:True),('end',lambda m:m[-1]==-1),('first',lambda m:m[3]==0),('both',lambda m:m[3]==0 and m[-1]==-1)]:
                    a=[m for m in matches if m[1] in endings and cond(m)]
                    count[name][min(len(a),4)]+=1
                    count[name+' suffix'].update(set(m[1] for m in a))
        for key,c in count.items():print(key, {k:round(v/N,2) for k,v in c.most_common(23)})
