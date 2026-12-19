"""Generate causal observations from the two IVTFF editions and the Explorer boxes."""
from pathlib import Path
import json, re, sys, zipfile, csv
from collections import defaultdict, Counter
import numpy as np
HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0,str(BASE/'stage30'))
from iv import read
FOLDS = ('T','MA','GFDON','CEBHSQIJ')
CHOICES = (('k','t'), ('','o','y','qo'))
ABC = '_oeaydiklrtnqshcpfmg'
K = len(ABC)
NBACK = 20
COLS = ['id','q','page','task','word','mask','label','i','start','gap','hand','lang','ill','left','above','ordinal','shift','source']
def hide(w, task):
    if task==0:
        if w.count('k')+w.count('t')!=1 or re.search(r'[pf]|c[kt]h',w):return
        m=re.search('[kt]',w)
        return w[:m.start()]+'*'+w[m.end():], int(m.group()=='t')
    m=re.match('(qo|o|y)?[kt]',w)
    if m:return '*'+w[m.end()-1:], CHOICES[1].index(m[1] or '')

def near(a,b):
    if len(a)==len(b):return sum(u!=v for u,v in zip(a,b))==1
    if len(a)>len(b): a,b=b,a
    return len(b)==len(a)+1 and any(a==b[:i]+b[i+1:] for i in range(len(b)))

def frame_code(s):
    left,right=s.split('*')
    return [ABC.index(c) for c in (left[::-1][:4].ljust(4,'_')+right[:5].ljust(5,'_'))]

def one(c,domain):
    return [int(c==v) for v in domain]
def category(w,t):
    v=hide(w,t)
    return 0 if not v else v[1]+1+2*t
def lctx(words,i,t):
    a=words[max(0,i-3):i]
    b=['']*(3-len(a))+a
    vec=[]
    for w in b:
        vec+=one(category(w,t),range(7))
    for w in b[1:]:
        vec+=one((w or '_')[-1],ABC)+one((w or '_')[0],ABC)
    return vec

def styles(r,i,t,gap):
    return [t,int(i==0),int(r.start),int(i==0 and r.start),gap,
            min(i,10)/10,int(i==1),int(i==2)]+one(r.hand,'12345-')+one(r.lang,'AB-')+one(r.ill,'HTBCPAZS')
def previous(r, i, t, prev, boxes):
    # No target extent or letter shape. Only the x coordinate of its left end.
    nil=([0]*3, '')
    if not prev or prev.p!=r.p or prev.line!=r.line-1:
        return [nil,nil,nil]
    def group(j):
        if j<0 or j>=len(prev.words):return nil
        def get(j):return category(prev.words[j],t) if 0<=j<len(prev.words) else 0
        return ([get(j-1),get(j),get(j+1)],prev.words[j])
    now=boxes.get(r.name+'.w'+str(i+1))
    candidates=[]
    if now:
        for j in range(len(prev.words)):
            b=boxes.get(prev.name+'.w'+str(j+1))
            if b and b[0]<=now[0]<b[2]: candidates.append(j)
    j=candidates[0] if len(candidates)==1 else -1
    return [group(j),group(i),group(j+1 if j>=0 else -1)]

def build(edition):
    values=defaultdict(list)
    table=[]
    reader=zipfile.ZipFile(BASE/'stage30/refs/explorer.zip')
    size={r.name:len(r.words) for r in read('ZL') if r.kind=='P0'}
    prev=None
    for r in read(edition):
        if r.kind!='P0':continue
        if prev is None or prev.p!=r.p:
            history=[]
            try:d=json.loads(reader.read('data/v1/folio/'+r.p+'.json'))
            except KeyError:d={'words':[]}
            boxes={v[0]:v[2] for v in d['words'] if v[2]}
        if size.get(r.name)!=len(r.words):
            for i in range(len(r.words)):boxes.pop(f'{r.name}.w{i+1}',None)
        for i,w in enumerate(r.words):
            for t in (0,1):
                obs=hide(w,t)
                if obs is None:continue
                s,y=obs
                gap=int(i>0 and r.cuts[i-1]=='<->')
                streams=previous(r,i,t,prev,boxes)
                ptr=[[0,0]]*NBACK
                for a,(old,oldline) in enumerate(history[-NBACK:][::-1]):
                    oldobs=hide(old,t)
                    if oldobs:
                        u,v=oldobs
                        match=1 if u==s else 2 if near(s,u) else 0
                        if match:
                            ptr[a]=[v+1+2*t,match+2*(r.line!=oldline)]
                values['mem'].append(ptr)
                values['sp'].append([v[0] for v in streams])
                values['x'].append(frame_code(s))
                values['c'].append(lctx(r.words,i,t))
                values['z'].append(styles(r,i,t,gap))
                values['y'].append(y+2*t)
                values['f'].append(next(n for n,qs in enumerate(FOLDS) if r.q in qs))
                values['valid'].append([t==0]*2+[t==1]*4)
                src=sum(1 for v,m in ptr if m in (1,3))
                table.append([f'{r.name}.w{i+1}',r.q,r.p,t,w,s,y,i,int(r.start),gap,
                              r.hand,r.lang,r.ill,r.words[i-1] if i>0 else '',
                              *[u[1] for u in streams],src])
            history.append((w,r.line))
        prev=r
    folder=HERE/edition
    folder.mkdir(exist_ok=True)
    np.savez_compressed(folder/'input.npz', **{k:np.asarray(v,dtype='float32' if k in ('c','z') else 'int16') for k,v in values.items()})
    with open(folder/'positions.tsv','w') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(COLS)
        out.writerows(table)
    print(edition,len(table),Counter(values['f']))
if __name__=='__main__':
    for e in ('ZL','IT'):build(e)
