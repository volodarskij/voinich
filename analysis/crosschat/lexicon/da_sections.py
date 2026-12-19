from da_balance import *
for ed in ('ZL','IT'):
    v=load(D/(ed+'_da_balance.tsv'))
    print(ed)
    groups=defaultdict(list)
    for t in v:
        a=int(t['M'])-int(t['m0'])/int(t['controls'])
        b=int(t['I'])-int(t['i0'])/int(t['controls'])
        groups[t['ill'],t['lang']].append((a,b))
    for k,z in sorted(groups.items()):print(k,len(z),np.round(np.sum(z,axis=0),2),round(np.sum(z),2))
    for n in (1,2,4,8):
        g=defaultdict(list)
        for t in dataset(ed):
            if t['root']=='da' and t['left']:g[t['hand'],t['lang'],t['ill'],t['left']].append(t)
        words=['daiin','dain','dar','dal','dair']
        diff=np.zeros(6);count=0
        for key,z in g.items():
            f=[r for r in z if r['end']];b=[r for r in z if not r['end']]
            if len(b)<n or not f:continue
            def values(rows):return np.array([sum(r['M']for r in rows)]+[sum(r['w']==w for r in rows)for w in words])
            diff+=values(f)-values(b)*len(f)/len(b);count+=len(f)
        print(n,count,np.round(diff,2))
