"""Independent check of two positions per inscription and post-inspection rerun."""
from read_ovals import *
def run():
    place={(r['kind'],r['number']):r for r in get('places')}
    correction=[];controls=[];disputes=[];paircheck=[];examine=[]
    tables=get('oval_index')
    before={r['number']:r for r in get('oval_results')}
    old={r['number']:r for r in get('oval_gap')}
    x=np.array([list(map(float,r.values())) for r in get('repeat_network')])
    sim=np.array([list(map(float,r.values())) for r in get('repeat_simple')])
    scores=np.column_stack([x.mean(axis=1),sim,x]).reshape((2,150,81,8))
    def what(v):return 'a' if v>0 else 'o'
    for k,series in enumerate(('fixed','centre')):
        found=[]
        multi=defaultdict(list)
        for i,r in enumerate(tables):
            key=r['number'];s=place[series,key];vals=scores[k,i]
            m=np.median(vals,axis=0);n=(vals>0).sum(axis=0)
            cnn,linear,near,*byseed=map(what,m)
            stable=int(len(set([cnn,linear,near]+byseed))==1 and max(n[0],81-n[0])>=73)
            prev=before[key]
            if series=='fixed' and i!=49:
                assert prev['n_a']==str(n[0]) and prev['seeds']==''.join(byseed),(i,n[0],byseed,prev)
                assert [prev['linear'],prev['near']]==[linear,near]
            found.append({**r,'cnn':cnn,'linear':linear,'near':near,'stable':stable})
            correction.append([series,key,r['locus'],r['group'],r['EVA'],r['offset'],r['ZL'],r['IT'],r['sample'],
                               *[s[z] for z in ('file','x','y','size','theta')],cnn,linear,near,stable,n[0],m[0],''.join(byseed),*n])
            if r['count']=='2':multi[r['locus'],r['group']].append((int(r['at']),key))
            if r['sample'] in ('dispute','multiple'):
                disputes.append([series,key,r['locus'],r['EVA'],r['ZL'],r['IT'],cnn,n[0],''.join(byseed),linear,near,cnn if stable else '?'])
        for (addr,j),pairs in multi.items():
            (a,u),(b,v)=sorted(pairs)
            def gap(d1,d2):
                return np.hypot(float(d1['x'])-float(d2['x']),float(d1['y'])-float(d2['y']))
            oldgap=gap(old[u],old[v]);newgap=gap(place[series,u],place[series,v])
            assert newgap>float(place[series,u]['size'])
            paircheck.append([series,addr,j,u,v,oldgap,newgap])
        for group in ('all','stable','pic203','rest','after_e','first','t','k','p','other','disputed_pages'):
            criteria={'all':lambda r:True,'stable':lambda r:r['stable'],'pic203':lambda r:r['file']=='203','rest':lambda r:r['file']!='203','after_e':lambda r:r['previous']=='e','first':lambda r:r['previous']=='-',
                      't':lambda r:r['previous']=='t','k':lambda r:r['previous']=='k','p':lambda r:r['previous']=='p','other':lambda r:r['previous'] not in 'etkp-',
                      'disputed_pages':lambda r:r['file'] in {v['file'] for v in found if v['sample']=='dispute'}}
            for method in ('cnn','linear','near'):
                controls.append([series,group,method,*report([r for r in found if r['sample']=='agree' and criteria[group](r)],method)])
    tbl('repeat_ovals','series number locus group EVA offset ZL IT sample file x y size theta cnn linear near stable n_a median seeds ensemble lin nbr s1 s2 s3 s4 s5',correction)
    tbl('repeat_check','series control method total a a_hit o o_hit balanced',controls)
    tbl('repeat_disputes','series number locus EVA ZL IT cnn n_a seeds linear near consistent',disputes)
    tbl('repeat_pairs','series locus group left right gap_before gap_after',paircheck)
    for r in controls:
        if r[1]=='all' or (r[2]=='cnn' and r[1] in ('after_e','pic203','stable')):print(*r)
    for r in disputes:
        if r[-1]!='?' or r[1]=='122':print(*r)
if __name__=='__main__':run()
