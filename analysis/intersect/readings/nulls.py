from search import *
N=99
threshold=(18,12)
versions=['ZL','IT','ZL+']
cats=list(dict.fromkeys(l.split('\t')[0] for l in (D/'sources.tsv').read_text().splitlines()[1:]))
if __name__=='__main__':
    for v in versions:
        run(v,cats,N,threshold)
