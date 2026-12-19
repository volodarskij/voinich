"""Controls for the selected f82v.5, before/after opening, cross-validated by bifolio."""
from classify import *
from dark import permtest,weights
def prepare():
    main=read(OUT/'glyphs.tsv')
    sel=[i for i,r in enumerate(main) if r['g'] in ('k','t','n') and (r['eligible']=='1' or r['p']=='f115r')]
    data=[main[i] for i in sel]+read(OUT/'extra.tsv')
    z=np.vstack([np.load(IN/'measures.npz')['f'][sel,0,:],np.load(IN/'extra.npz')['f']])
    return data,z
def ranks(data,Z):
    result=[];test=[]
    position={r['line']:r for r in read(OUT/'locations.tsv')}
    for g in ('k','t','n','o','a','d','y','ch'):
        idx=np.array([i for i,r in enumerate(data) if r['g']==g])
        r=[data[i]for i in idx];z=Z[idx].astype(float)
        arr=lambda k:np.array([a[k] for a in r])
        h=arr('hand');sheet=arr('sheet');page=arr('p');valid=arr('eligible')=='1'
        def record(i,F,H,v1,v2):
            s=r[i];b=position[s['line']];x,y,X,Y=ibox(s['box'])
            result.append(dict(p=s['p'],h=s['hand'],sheet=s['sheet'],word=s['word'],g=g,j=s['j'],line=s['line'],position=b['position'],tier=s['tier'],
              box=s['box'],rel_h=round((Y-y)/float(b['xh']),5) if b['xh'] else '',F=round(float(F),7),H=round(float(H),7),rawF=round(float(v1),6),rawH=round(float(v2),6)))
        for hand in '1234':
            for dst in np.unique(sheet[valid&(h==hand)]):
                if dst in ('F1','H1'):continue
                ctrl=valid&(h==hand)&(sheet==dst)
                select=ctrl|((page=='f82v')&(sheet==dst)&(h==hand))
                if ctrl.sum()<4:continue
                pair=[]
                for origin,reverse in [('F1','H1'),('H1','F1')]:
                    scores=scoreset(z,idx,h,sheet,valid,hand,origin,dst)
                    if scores is None:continue
                    hold=valid&(h=='5')&(sheet==reverse)
                    v=scores[ctrl]
                    stats=dict(g=g,h=hand,dst=dst,origin=origin,test=reverse,N=len(v),n5=int(sum(hold)),auc=round(auc(scores[hold],v),6))
                    test.append(stats)
                    rank=topq(scores[select],v)
                    ids=np.flatnonzero(select)
                    rank[ctrl[ids]]=(len(v)-np.searchsorted(np.sort(v),scores[ids[ctrl[ids]]],side='left'))/len(v)
                    pair.append((rank,scores[ids]))
                if len(pair)==2:
                    for m,ix in enumerate(ids):record(ix,pair[0][0][m],pair[1][0][m],pair[0][1][m],pair[1][1][m])
    write(OUT/'opening_glyphs.tsv',result)
    write(OUT/'opening_auc.tsv',test)
    return result
def aggregate(result):
    by=defaultdict(list)
    for r in result:
        if r['tier']!='T1' or r['position']=='label':continue
        family='kt' if r['g'] in ('k','t') else 'short' if r['g']!='n' else 'n'
        by[r['line'],family].append(r)
    rec=[]
    for (line,family),q in by.items():
        vals=np.asarray([[a['F'],a['H']]for a in q],float)
        low=np.max(vals,axis=1)
        high=np.array([float(a['rel_h']) for a in q if a['rel_h']])
        q0=q[0]
        record=dict(p=q0['p'],hand=q0['h'],sheet=q0['sheet'],line=line,position=q0['position'],group=family,n=len(q),
            med_h=round(float(np.median(high)),4) if len(high) else '',F=round(float(vals[:,0].mean()),6),H=round(float(vals[:,1].mean()),6),
            worst=round(float(low.max()),6),sum10=int(sum(low<=.1)),avg=round(float(vals.mean()),6),geometric=round(float(np.exp(np.log(low).mean())),6))
        rec.append(record)
    rec=sorted(rec,key=lambda x:(x['group'],x['avg']))
    write(OUT/'opening_lines.tsv',rec)
    summaries=[]
    for group in ('kt','short','n'):
        for h in ('ALL','1','2','3','4'):
            for pos in ('all','first','start','other'):
                pool=[v for v in rec if v['group']==group and v['n']>=(4 if group=='kt' else 6 if group=='short' else 1) and (pos=='all' or v['position']==pos) and (h=='ALL' or v['hand']==h)]
                if not pool:continue
                t=next(r for r in rec if r['line']=='f82v.5' and r['group']==group) if group!='n' else None
                summaries.append(dict(group=group,h=h,pos=pos,N=len(pool),mid=round(float(np.median([r['avg']for r in pool])),5),
                    n_all10=sum(v['sum10']==v['n'] for v in pool),n_four10=sum(v['sum10']>=4 for v in pool),
                    better_avg=sum(v['avg']<=t['avg'] for v in pool) if t else '',better_max=sum(v['worst']<=t['worst']for v in pool)if t else ''))
    write(OUT/'opening_compare.tsv',summaries)
    return rec
def shifts(result):
    # Compare each opening type with other lines on the same page. Then give each sheet one vote.
    sets=defaultdict(list)
    for r in result:
        if r['tier']!='T1' or r['position']=='label':continue
        k='kt' if r['g'] in ('k','t') else 'short' if r['g']!='n' else 'n'
        for family in ({r['g'],k} if k=='kt' else {k}):sets[r['p'],family].append(r)
    summary=defaultdict(lambda:defaultdict(list))
    for (p,g),v in sets.items():
        h=v[0]['h'];dst=v[0]['sheet']
        for pos in ['first','start']:
            a=[s for s in v if s['position']==pos];b=[s for s in v if s['position']=='other']
            if min(len(a),len(b))<1:continue
            for key in ('F','H','rel_h'):
                if any(not z[key] for z in a+b):continue
                diff=float(np.mean([float(r[key]) for r in b])-np.mean([float(r[key]) for r in a]))
                if key=='rel_h':diff=-diff
                for u in ['ALL',h]:summary[g,u,pos,key][dst].append(diff)
    result=[]
    for (g,h,pos,key),d in sorted(summary.items()):
        arr=[np.mean(l) for l in d.values()]
        if len(arr)<3:continue
        if h=='ALL' and g in ('kt','short'):est,l,u,p=permtest(arr)
        else:est,l,u,p=round(float(np.mean(arr)),6),'','',''
        result.append(dict(group=g,hand=h,position=pos,metric=key,n=len(arr),pages=sum(len(l)for l in d.values()),shift=est,lo=l,hi=u,p=p))
    write(OUT/'opening_shift.tsv',result)
def mixed(data,Z):
    # Is the pipeline sensitive to the 2/3 switch elsewhere? Independent validation aid.
    rows=[]
    for g in ('k','t','n','o','a','d','y','ch'):
        idx=np.array([i for i,r in enumerate(data) if r['g']==g])
        d=[data[i]for i in idx];z=Z[idx].astype(float)
        arr=lambda k:np.array([r[k]for r in d])
        h=arr('hand');sheet=arr('sheet');page=arr('p');valid=arr('eligible')=='1'
        ok=valid&(sheet!='T2')
        a=np.flatnonzero(ok&(h=='2'));b=np.flatnonzero(ok&(h=='3'))
        val=train(z,a,b,sheet)
        for i in np.flatnonzero((page=='f115r')&(arr('tier')=='T1')):
            q=int(d[i]['line'].split('.')[1])
            rows.append(dict(line=q,g=g,idx=d[i]['j'],score2=round(float(val[i]),6),phase=2 if q<=12 else 3))
    write(OUT/'mixed.tsv',rows)
    summary=[]
    for group,chars in [('tall',['k','t']),('n',['n']),('short',['o','a','d','y','ch']),('all',['n','k','t','o','a','d','y','ch'])]:
        lines=defaultdict(list)
        for r in rows:
            if r['g'] in chars:lines[int(r['line'])].append(r['score2'])
        nums=sorted(lines)
        v=np.asarray([np.mean(lines[k]) for k in nums])
        sw=np.searchsorted(nums,13)
        stats=[(int(nums[j]),float(v[:j].mean()-v[j:].mean())) for j in range(5,len(v)-4)]
        best=max(stats,key=lambda k:k[1])
        actual=float(v[:sw].mean()-v[sw:].mean())
        summary.append(dict(group=group,lines=len(v),glyphs=sum(len(z)for z in lines.values()),auc=round(auc(v[:sw],v[sw:]),5),real=round(actual,6),peak=best[0],max_shift=round(best[1],6),rank=sum(vv>=actual-1e-8 for _,vv in stats),places=len(stats)))
    write(OUT/'mixed_result.tsv',summary)
def run():
    data,Z=prepare()
    mixed(data,Z)
    result=ranks(data,Z)
    aggregate(result);shifts(result)
if __name__=='__main__':run()
