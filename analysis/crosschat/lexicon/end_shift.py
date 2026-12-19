from lex import *
for ed in ['ZL','IT']:
    margin={r['line']:r for r in load(D/(ed+'_margin.tsv'))}
    suffix=['r','l','in','iin','m']
    for group in ('short','full','shortT','shortOther'):
        cells=defaultdict(list)
        for t in load(D/(ed+'_amwidth.tsv')):
            r=margin.get(t['line'])
            if not r:continue
            if group=='shortT' and not re.fullmatch('f1(0[3-9]|1[0-6])[rv]',t['p']):continue
            if group=='shortOther' and re.fullmatch('f1(0[3-9]|1[0-6])[rv]',t['p']):continue
            if t['last']=='1':
                if group.startswith('short') and not (float(r['slack'])>.1 and r['end']=='1'):continue
                if group=='full' and not (float(r['slack'])<.03 and r['end']=='0'):continue
            cells[t['p'],t['stem']].append((int(t['last']),suffix.index(t['suffix'])))
        rng=np.random.default_rng(77);obs=np.zeros(5);sim=np.zeros((9999,5));cnt=Counter()
        for (p,s),v in cells.items():
            n=sum(i for i,j in v)
            if n==0 or n==len(v):continue
            a=np.array([j for i,j in v])
            obs+=np.bincount([j for i,j in v if i],minlength=5)
            sim+=rng.multivariate_hypergeometric(np.bincount(a,minlength=5),n,size=9999)
            cnt[s]+=n
        print(ed,group,int(obs.sum()),'ar al ain aiin am',obs.astype(int),'expected',np.round(sim.mean(0),1),'lower',np.round((1+(sim<=obs).sum(0))/10000,4))
