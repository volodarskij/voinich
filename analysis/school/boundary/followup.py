"""Exploratory checks specified after the primary analysis. See FOLLOWUP.md."""
from boundary import read, write, GLYPHS, TARGET, measurements, segment, compare, np

def raw_axis(data,meta,refs,groups,excluded):
    out = {}
    for g in GLYPHS:
        points = []
        for group in groups:
            samples = [data[p,g][1].mean(0) for p in refs
                       if meta[p][0] in group and meta[p][1] not in excluded]
            points.append(np.r_[np.mean(samples,axis=0), np.zeros(9)])
        out[g] = (*points,np.zeros((9,78)))
    return out

def window(by_type,lo,hi):
    nums = set(np.concatenate([v[0] for v in by_type.values()]))
    if set(range(lo,hi+1)).issubset(nums):
        return segment(by_type,lo,hi)

def main():
    data,meta = read()
    pages = sorted({p for p,g in data})
    refs = [p for p in pages if meta[p][0] in ('T','M') and p != TARGET]
    external = [p for p in pages if meta[p][0] in ('D','E','F','G','Q')]
    axis = raw_axis(data,meta,external,['DEFG','Q'],set())
    rows,lines,checks = [],[],[]
    for p in refs+[TARGET]:
        by_type = measurements(data,axis,p)
        if p != TARGET:
            score = np.mean([v[1][0] for v in segment(by_type,1,100)])
            checks.append(dict(page=p,quire=meta[p][0],score=score))
        if p==TARGET:
            for i in range(1,46):
                z = np.concatenate([s[l==i,2] for l,x,s in by_type.values()])
                lines.append(dict(line=i,n=len(z),median_green=np.median(z)))
        for k in (12,18):
            for w in (4,6,8):
                a = window(by_type,k-w+1,k)
                b = window(by_type,k+1,k+w)
                if a and b:
                    rows.append(dict(page=p,quire=meta[p][0],cut=k,w=w,shift=compare(a,b)['shift']))
    write('other_pages.tsv',checks)
    write('other_axis.tsv',rows)
    write('line_density.tsv',lines)
    for t in rows:
        if t['page']==TARGET:
            same = [r for r in rows if r['quire']=='T' and r['page']!=TARGET
                    and r['cut']==t['cut'] and r['w']==t['w']]
            print(t,len(same),sum(r['shift']>=t['shift'] for r in same))
    joins = []
    for p in refs:
        if meta[p][0]!='M':
            continue
        for q in refs:
            if meta[q][0]!='T':
                continue
            axis = raw_axis(data,meta,refs,['M','T'],{meta[p][1],meta[q][1]})
            a = window(measurements(data,axis,p),7,12)
            b = window(measurements(data,axis,q),13,18)
            if a and b:
                joins.append(dict(left=p,right=q,shift=compare(a,b)['shift']))
    write('joins.tsv',joins)
    s = np.array([j['shift'] for j in joins])
    target = measurements(data,raw_axis(data,meta,refs,['M','T'],set()),TARGET)
    cut = compare(window(target,7,12),window(target,13,18))
    print(len(s),np.median(s),np.sum(s<=cut['shift']),cut['shift'],np.sum(s<0))

if __name__=='__main__':
    main()
