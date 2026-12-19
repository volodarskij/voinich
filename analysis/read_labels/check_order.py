"""Exploratory controls after inspecting the pre-specified comparisons."""
import json
from itertools import product
from math import comb
from common import np, group, read, write, HERE, sheet
from order import training, index, suitable, record, win, score, summary

def second_tables(book):
    # The second score is blind to cross-word combinations.
    result={}
    for q in sorted({r.q for r in book}):
        outer=np.full((2,2,26),0.5)
        ins=np.full((26,26),.5)
        for r in book:
            if r.kind!='P0' or r.lang not in ('A','B') or r.q==q:continue
            for w in r.words:
                for a,b in zip(w,w[1:]):ins[index(a),index(b)]+=1
            if len(r.words)>=2:
                for side,w in enumerate((r.words[0],r.words[-1])):
                    if w:
                        outer[side,0,index(w[0])]+=1
                        outer[side,1,index(w[-1])]+=1
        result[q]=(np.log2(outer[0]/outer[1]),np.log2(ins*ins.sum()/(ins.sum(0)[None,:]*ins.sum(1)[:,None])))
    return result

def status(row,other):
    if not other or row.kind!=other.kind or not all(other.words):return 'unresolved'
    if ''.join(row.words)!=''.join(other.words):return 'letters'
    if row.cuts==other.cuts and row.words==other.words:return 'same'
    if len(other.words)==1:return 'joined'
    return 'spaces'

def extra(book,maps):
    table=second_tables(book)
    report=[]; per=[]
    for ed,other in [('ZL','IT'),('IT','ZL')]:
        opp={r.name:r for r in read(other)}
        groups=group(suitable(read(ed)).values(),lambda r:status(r,opp.get(r.name)))
        strict=groups['same']
        tests=[('all',sum(groups.values(),[])),*sorted(groups.items()),
          ('strict_two',[r for r in strict if len(r.words)==2]),
          ('strict_min2',[r for r in strict if min(map(len,r.words))>=2]),
          ('strict_equal',[r for r in strict if len(set(map(len,r.words)))==1 and min(map(len,r.words))>=2]),
          ('strict_unique',list({tuple(r.words):r for r in strict}.values())),
          ('strict_noLz',[r for r in strict if r.kind!='Lz'])]
        tests.extend(('omit_'+k,[r for r in strict if sheet(r.name)!=k]) for k in sorted({sheet(r.name) for r in strict}))
        for label,subset in tests:
            if len(subset)==0: continue
            orders=[]; shape=[]; internal=[]; weights=[]
            for r in subset:
                rec=record(r.name,r.q,r.kind,r.words,maps)
                weights.append(rec[4]-rec[5])
                orders.append(rec)
                outside,inside=table[r.q]
                def bias(w):
                    return outside[0,index(w[0])]+outside[1,index(w[-1])]
                shape.append(win(bias(r.words[0])-bias(r.words[-1])))
                internal.append(win(score(r.words,inside)-score(r.words[::-1],inside)))
                if label=='all':
                    alt=opp.get(r.name)
                    per.append([ed,r.name,r.kind,status(r,alt),r.raw,alt.raw if alt else '',rec[6],shape[-1],internal[-1]])
            one=summary(label,orders)
            nq=summary(label,[(n,s[0],*z) for n,s,*z in orders])[7]
            m=one[3]+one[4]
            p=sum(comb(m,k) for k in range(one[3],m+1))/2**m
            report.append([ed,*one,nq,p,np.mean(shape),np.mean(internal),sum(weights)])
    write('sensitivity.tsv','edition sample n sheets right wrong tie accuracy p_sheet longer_first p_quire p_individual margins inside total_gain',report)
    write('divisions.tsv','edition id kind agreement text other right margins inside',per)

def compare(book,maps):
    artificial=json.loads((HERE.parent/'reverse/free/book.json').read_text())
    lines=[(r.q,r.name,r.words,r.cuts) for r in book if r.kind=='P0' and r.lang in ('A','B')]
    realt=[r for r in lines if r[0]=='T']
    fake=[('T',p+'.'+str(i+1),w,['.']*(len(w)-1)) for p,v in artificial.items() for i,w in enumerate(v)]
    tests=[];traces=[]
    for tag,source in [('MS408',lines),('MS408_T',realt),('synthetic',fake),('synthetic_B',[r for r in fake if r[1][0]=='b'])]:
        for d in [1,2,3]:
            for equal in [0,1]:
                scores=[]
                for q,n,ws,cuts in source:
                    for j in range(1,len(ws)-1-d):
                        a,b=ws[j],ws[j+d]
                        if a==b or not all(ws[j:j+d+1]) or any(t!='.' for t in cuts[j:j+d]):continue
                        if equal and len(a)!=len(b): continue
                        delta=score([a,b],maps[q])-score([b,a],maps[q])
                        scores.append(win(delta))
                        if d==1 and tag in ('MS408_T','synthetic') and not equal:
                            traces.append([tag,n,j+1,a,b,delta,win(delta)])
                tests.append([tag,d,equal,len(scores),scores.count(1),scores.count(0),scores.count(.5),np.mean(scores)])
    write('controls.tsv','source distance equal_length n right wrong tie accuracy',tests)
    write('examples.tsv','source id leftpos first second advantage right',traces)

def main():
    book=read('ZL')
    maps=training(book)[0]
    extra(book,maps)
    compare(book,maps)

if __name__=='__main__':main()
