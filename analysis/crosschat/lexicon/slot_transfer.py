from repeat import *
for ed in ('ZL','IT'):
    lines=read(ed)
    out=[]
    for r in lines:
        if r.lang not in 'AB' or not (r.kind=='P0' or r.kind.startswith('L')):continue
        for i,u in enumerate(r.words):
            a=re.fullmatch('(.*)([kd])(aiin|ain|ar|al)',u)
            if not a:continue
            x,m,y=a.groups()
            if not x and i and r.words[i-1]=='ol' and r.cuts[i-1] in ('.',','):x='ol '
            out.append(dict(line=r.name,p=r.p,q=r.q,ill=r.ill,hand=r.hand,kind='P' if r.kind=='P0' else 'L',lang=r.lang,x=x,m=m,y=y))
    write(D/(ed+'_transfer.tsv'),out)
    print(ed)
    for subset in ('P','H','L'):
        T=[r for r in out if r['kind']==subset or subset=='H' and r['ill']=='H' and r['kind']=='P']
        for x in ('ol','ol ','','o','qo','ch','sh','*'):
            sel=[r for r in T if (x==r['x'] if x!='*' else r['x'] not in ['ol','ol '])]
            if not sel:continue
            print(subset,repr(x),[sum(r['lang']==l and r['m']==m for r in sel) for l in 'AB' for m in 'dk'])
    print('labels',[(r['line'],r['lang'],r['x']+r['m']+r['y']) for r in out if r['x'].strip()=='ol' and r['kind']=='L'])
