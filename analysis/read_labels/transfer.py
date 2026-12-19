"""Cross-section retrieval using parts of unspaced labels."""
from collections import Counter
import re
import random
from common import np, group, read, rows, write, HERE, META
from breaks import used, known, candidates

LINKS=rows(HERE.parent/'stage30/variant/links.tsv')

def train():
    bank=Counter();inside=Counter();words=Counter()
    for r in read('ZL'):
        if r.ill=='H' or r.q in ('O','S') or r.p in {a['picture'] for a in LINKS} or not used(r):continue
        for i,s in enumerate(r.words):
            if not known(r,i):continue
            words[s]+=1
            inside.update(a+b for a,b in zip(s,s[1:]))
            if i and known(r,i-1):bank[r.words[i-1][-1]+s[0]]+=1
    return bank,inside,words

def split(s,table):
    options={j:v[0] for j,v in candidates(s,table).items() if min(j,len(s)-j)>=2 and v[-1]>-1e9}
    if not options:return []
    return [(s[:j],s[j:],t) for j,t in options.items() if t==max(options.values())]

def pages(ed):
    book=group([r for r in read(ed) if r.kind=='P0'],lambda r:r.p)
    output={}
    for rec in LINKS:
        page=rec['picture']
        if page in output:continue
        words=set();pairs=set()
        for row in book[page]:
            w=[s if known(row,i) else '' for i,s in enumerate(row.words)]
            words.update(s for s in w if s)
            for i,a in enumerate(w):
                for j in range(i+1,min(len(w),i+4)):
                    if all(w[i:j+1]) and all(z=='.' for z in row.cuts[i:j]):
                        pairs.add((a,w[j]))
        assert words
        output[page]=words,pairs
    return output

def values(options,pics,payload):
    # Axes: signature, candidate picture, require positive odds, method
    scores=np.zeros((len(options),len(pics),2,4))
    for k,chosen in enumerate(options):
        for a,b,t in chosen:
            for j,page in enumerate(pics):
                words,pairs=payload[page]
                x,y=int(a in words),int(b in words)
                scores[k,j,:1+int(t>0),:]+=np.array([x,y,x+y,int((a,b) in pairs)])/len(chosen)
    return scores.reshape((len(pics),len(pics),8))

def null(hands,rng,n):
    ar=np.broadcast_to(np.arange(len(hands)),(n+1,len(hands))).copy()
    for ids in group(range(len(hands)),lambda i:hands[i]).values():
        ar[1:,ids]=rng.permuted(ar[1:,ids],axis=1)
    return ar

def test(scores,perm,hands):
    n=len(scores)
    # Pairwise credit against every other page slot. Coincident pages tie.
    ranked=((np.sign(scores[:,:,None,:]-scores[:,None,:,:]).sum(axis=2))/(2*(n-1)))+.5
    i=np.arange(n)
    expected=np.stack([ranked[k,np.array(hands)==h].mean(0) for k,h in enumerate(hands)]).mean(0)
    vals=ranked[i,perm].mean(1)
    exceed=vals-expected
    best=exceed.max(1)
    return ranked,vals[0],expected,(vals>=vals[0]-1e-10).mean(0),(best[:,None]>=exceed[0]-1e-10).mean(0)

def use(links,table,ed,condition,randoms,generated=False):
    pics=[r['picture'] for r in links]
    hands=[META[p]['hand'] for p in pics]
    opts=[split(r['word'],table) for r in links]
    payload=pages(ed)
    if generated:
        for pic,parts in zip(pics,opts):
            for _,b,_ in parts:payload[pic][0].add(b)
    scores=values(opts,pics,payload)
    ranked,real,expected,raw,adj=test(scores,randoms,hands)
    cases=[];summary=[]
    for j,k in enumerate(['first','last','sum','pair']*2):
        method=condition+'_'+('positive' if j>=4 else 'any')
        summary.append([ed,method,k,len(links),sum(bool(o) and (j<4 or o[0][2]>0) for o in opts),
                        sum(scores[i,i,j]>0 for i in range(len(pics))),real[j],expected[j],real[j]-expected[j],raw[j],adj[j]])
    for i,r in enumerate(links):
        pieces=' / '.join(a+' '+b for a,b,_ in opts[i])
        cases.append([ed,condition,r['label_position'],r['word'],pieces,opts[i][0][2] if opts[i] else '',
                      pics[i],hands[i],*scores[i,i,:4],*ranked[i,i,:4]])
    return summary,cases

def synthetic(table):
    book=pages('ZL')
    names=[r['picture'] for r in LINKS]
    hands=[META[p]['hand'] for p in names]
    rng=np.random.default_rng(11611);rand=random.Random(631)
    res=[]
    for i in range(100):
        targets=[rand.choice(sorted(w for w in book[p][0] if 3<=len(w)<=6 and w not in ('','?'))) for p in names]
        # Preserve the left two letters of the observed label as a simple marker.
        obs=[r['word'][:2]+w for r,w in zip(LINKS,targets)]
        parts=[split(w,table) for w in obs]
        hit=sum(any(b==w for a,b,t in opts) for w,opts in zip(targets,parts))
        mat=values(parts,names,book)
        _,real,expected,_,adj=test(mat,null(hands,rng,999),hands)
        res.append([i,hit,real[1],expected[1],adj.min(),int(adj.min()<.01)])
    return res

def main():
    table=train()
    report=[];cases=[]
    for condition,links in [('all',LINKS),('omit_known',[r for r in LINKS if r['word'] not in ('sodar','koldarod')]),
                            ('insert_last',LINKS)]:
        hands=[META[r['picture']]['hand'] for r in links]
        p=null(hands,np.random.default_rng(98779),19999)
        for ed in ['ZL','IT']:
            s,c=use(links,table,ed,condition,p,condition=='insert_last')
            report.extend(s);cases.extend(c)
    write('transfer.tsv','ed set method n cuts nonzero success expected delta p p_family',report)
    write('plants.tsv','ed set label word parts value picture hand first last sum pair rank_first rank_last rank_sum rank_pair',cases)
    write('transfer_control.tsv','test found_cut last expected p_family pass',synthetic(table))

if __name__=='__main__':main()
