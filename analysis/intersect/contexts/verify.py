"""Recompute totals, replace hidden slots and bound heterogeneity across quires."""
from run import records, fold, credit, write, B
from six import score, check
from dataclasses import replace
from collections import defaultdict
import csv
import numpy as np

def load(fn):
    with (B/fn).open(encoding='utf8') as f:
        yield from csv.DictReader(f,delimiter='\t')

def leakage():
    rec=list(records('ZL'))
    train=[r for r in rec if r.q!='M']
    page=[r for r in rec if r.page=='f84r']
    def modified(start,n):
        def new(r):
            if r.line!='f84r.22':return r
            inside=lambda j: start<=j<start+n
            return replace(r,word='ooooooo' if inside(r.number) else r.word,
                           left='ooooooo' if inside(r.number-1) else r.left,
                           right='ooooooo' if inside(r.number+1) else r.right)
        return list(map(new,page))
    def one(rows):
        out=[]
        for r,v in fold(train,rows,out):
            if r.line=='f84r.22' and r.number==6:
                ex=out[-1]
                return ex[7:15]+ex[-2:]
    def block(rows):
        for ex in score(train,rows):
            if ex[2]=='f84r.22' and ex[3]==4:
                return ex[7]
    assert one(page) and one(page)==one(modified(6,1))
    assert block(page) and block(page)==block(modified(4,6))

def main():
    check()
    leakage()
    report=[['mode','set','comparison','quires','positive','tied','negative','mean_pp','micro_pp','q025_pp','q975_pp']]
    for mode in ('ZL','IT','ZL+'):
        groups=defaultdict(list)
        for r in load('cases_'+mode+'.tsv'):
            if r['scope']!='interior': continue
            hard,base,shuf=[float(r[k]) for k in ('ALL_hit','ALL_ref','ALL_null')]
            def top(m):return credit((int(r[m+'_low']),int(r[m+'_high'])),20)
            f,s,p=map(top,('freq','soft','pc'))
            assert int(r['ALL_n'])<=int(r['LRP_n'])<=int(r['LR_n'])<=int(r['L_n'])
            groups[r['quire']].append([hard-base,hard-shuf,s-f,s-p])
        for tag in ('all','outside_MT'):
            q=[k for k in sorted(groups) if tag=='all' or k not in ('M','T')]
            sz=np.array([len(groups[k]) for k in q])
            mat=np.array([np.sum(groups[k],axis=0) for k in q])
            rng=np.random.default_rng(692301)
            draws=rng.integers(len(q),size=(9999,len(q)))
            boot=mat[draws].sum(1)/sz[draws].sum(1)[:,None]
            micro=mat.sum(0)/sz.sum()
            macro=(mat/sz[:,None]).mean(0)
            for i,label in enumerate(['hard-freq','hard-shuffle','top20-freq','top20-PC']):
                g=mat[:,i]
                stats=[macro[i],micro[i],*np.quantile(boot[:,i],[.025,.975])]
                report.append([mode,tag,label,len(q),int((g>0).sum()),int((g==0).sum()),int((g<0).sum()),
                               *np.round(np.array(stats)*100,4)])
            top20=next(r for r in load('top.tsv') if r['mode']==mode and r['subset']==tag and r['scope']=='interior' and r['K']=='20')
            assert abs(float(top20['soft_minus_freq_pp'])-100*micro[2])<1e-5
            m=next(r for r in load('summary.tsv') if r['mode']==mode and r['subset']==tag and r['scope']=='interior' and r['method']=='ALL')
            assert abs(float(m['gain_pp'])-100*micro[0])<1e-4
        windows=list(load('windows_'+mode+'.tsv'))
        assert not any(w['answer']==w['viterbi'] for w in windows)
        print(mode,len(windows),'checked')
    write('checks.tsv',report)
if __name__=='__main__':main()
