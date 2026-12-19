from lex import *
for f in sorted(D.glob('*_pairs.tsv')):
    rows=load(f)
    print(f.name)
    for k in ('q','p','long'):
        z=defaultdict(list)
        for r in rows:z[r[k]].append(np.log2(float(r['near'])/float(r['pos'])))
        print(k,len(z),round(np.mean([np.mean(a) for a in z.values()]),5),[(u,len(a),round(np.mean(a),4)) for u,a in sorted(z.items(),key=lambda x:-len(x[1]))[:4]])
