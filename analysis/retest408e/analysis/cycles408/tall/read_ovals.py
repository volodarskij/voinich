"""Score all images, preserving both readings at weak or uncalibrated sites."""
from sample import *
import numpy as np
def scores():
    network=get('oval_network');simple=get('oval_simple');frames=get('oval_frames')
    assert len(network)==len(simple)==len(frames)==12300
    by=defaultdict(list)
    for i,(r,a,b) in enumerate(zip(frames,network,simple)):
        p=list(map(float,a.values()))
        by[int(r['n'])].append([sum(p)/len(p),float(b['linear']),float(b['near']),*p])
    vals=['cnn','linear','near','one','two','three','four','five']
    return by,vals
def report(rows,m):
    cp=[r for r in rows if r['ZL']=='a'];cn=[r for r in rows if r['ZL']=='o']
    ap=sum(r[m]=='a' for r in cp);an=sum(r[m]=='o' for r in cn)
    return [len(rows),len(cp),ap,len(cn),an,.5*(ap/len(cp)+an/len(cn)) if cp and cn else '']
def run():
    by,methods=scores();out=[];dictionary=[];stats=[];sketch=[]
    guess=lambda x:'a' if x>0 else 'o'
    for r in get('oval_index'):
        z=int(r['number']);p=np.array(by[z])
        assert p.shape==(82,8)
        m=np.median(p[:81],axis=0);n=(p[:81]>0).sum(axis=0)
        answers=list(map(guess,m))
        agree=len(set(answers))==1 and max(n[0],81-n[0])>=73
        other=dict(cnn=answers[0],centre=guess(p[0,0]),first=guess(p[-1,0]),linear=answers[1],near=answers[2],stable=int(agree))
        dictionary.append({**r,**other})
        out.append([r['number'],r['locus'],r['group'],r['offset'],r['EVA'],r['previous'],r['file'],r['sample'],r['ZL'],r['IT'],*other.values(),n[0],m[0],''.join(answers[3:]),*n[3:],n[1],n[2]])
        for i,k in enumerate(methods):sketch.append([z,k,m[i],n[i],81-n[i],p[0,i],p[81,i],min(p[:81,i]),max(p[:81,i])])
    control=[r for r in dictionary if r['sample']=='agree']
    for group in ('all','stable','pic203','rest','after_e','first','t','k','p','other','disputed_pages'):
        criteria={'all':lambda r:True,'stable':lambda r:r['stable'],'pic203':lambda r:r['file']=='203','rest':lambda r:r['file']!='203','after_e':lambda r:r['previous']=='e','first':lambda r:r['previous']=='-',
                  't':lambda r:r['previous']=='t','k':lambda r:r['previous']=='k','p':lambda r:r['previous']=='p','other':lambda r:r['previous'] not in 'etkp-',
                  'disputed_pages':lambda r:r['file'] in {v['file'] for v in dictionary if v['sample']=='dispute'}}
        for method in ('cnn','centre','first','linear','near'):
            stats.append([group,method,*report([r for r in control if criteria[group](r)],method)])
    _,_,size,sa,ka,so,ko,ba=stats[0]
    ok=(ba>=.85 and ka>=.75*sa and ko>=.75*so)
    for r in out:r.append(r[10] if ok and r[15] else '?')
    tbl('oval_trials','number method median n_a n_o score first lower upper',sketch)
    tbl('oval_results','number locus group offset EVA previous file sample ZL IT cnn centre first linear near stable n_a median seeds s1 s2 s3 s4 s5 linear_a near_a preference',out)
    tbl('oval_check','control method total a a_hit o o_hit balanced',stats)
    for r in stats:
        if r[0]=='all' or (r[1]=='cnn' and r[0] in ('after_e','pic203','stable')):print(*r)
    for r in out:
        if r[7]=='dispute':print(*r[:17],r[18],r[-1])
if __name__=='__main__':run()
