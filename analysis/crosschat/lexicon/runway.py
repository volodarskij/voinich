from lex import *
for ed,ix in [('ZL',3),('IT',4)]:
    windows=defaultdict(list)
    for t in load(D/(ed+'_amwidth.tsv')):
        if t['last']=='1':windows[t['p']].append(t)
    rows=[]
    for p,v in windows.items():
        f=fol(p);lines=defaultdict(list)
        for w in f['words']:lines[w[0].split('.w')[0]].append(w)
        for t in v:
            ws=lines[t['line']]
            if len(ws)<2 or not ws[-2][2] or not ws[-1][2] or ws[-1][ix]!=t['word']:continue
            t['pre_x']=ws[-2][2][2]/f['width']
            t['right']=ws[-1][2][2]/f['width']
            rows.append(t)
    write(D/(ed+'_runway.tsv'),rows)
    g=defaultdict(list)
    for t in rows:g[t['p'],t['stem'],t['suffix']].append(t)
    for z in ('r','l','in','iin'):
        d=[]
        for (p,s,a),v in g.items():
            b=g.get((p,s,z))
            if a!='m' or not b:continue
            d.append([np.mean([float(t[k])for t in v])-np.mean([float(t[k])for t in b])for k in ('pre_x','x','right')])
        print(ed,z,len(d),np.round(np.median(d,axis=0),4),np.sum(np.array(d)>0,axis=0))
