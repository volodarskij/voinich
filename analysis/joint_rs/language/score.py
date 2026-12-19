from run import *
from string import ascii_lowercase
hebrew='אבגדהוזחטיכלמנסעפצקרשת'
def show(name,s):
    return s.translate(str.maketrans(ascii_lowercase[:22],hebrew)) if name=='heb' else s
def rows(samples,models):
    cases={}
    for tag,sample in samples.items():
        for rule,fn in rules.items():
            names,blocks=represent(sample,fn)
            for sign in [1,-1]:
                cases[len(cases)]=(tag,rule,sign,names,blocks)
    for line in open('fit.out'):
        idx,m,fit,*arr=line.split()
        tag,rule,sign,names,blocks=cases[int(idx)]
        modelname=list(models)[int(m)]
        abc,p=models[modelname]
        tbl=np.array(list(map(int,arr)))
        assert sorted(set(tbl))==list(range(len(abc)))
        tr=rawcounts(blocks[0])
        fit0=stats(tbl,p,tr,sequence(blocks[0],sign))
        assert abs(fit0[4]-float(fit))<1e-9
        select=stats(tbl,p,tr,sequence(blocks[1],sign))
        key=show(modelname,''.join(abc[x] for x in tbl))
        yield (tag,modelname,rule,sign,fit0[4],*select,key),tbl,names,blocks,tr
metrics='n train_iid empirical_iid model_loss gain_train gain_empirical'
def freeze(samples,models):
    data=defaultdict(list)
    for row,tbl,names,blocks,tr in rows(samples,models):
        data[row[0]].append(row)
    order=[]
    for tag,arr in data.items():
        assert len(arr)==90
        arr.sort(key=lambda row:-row[9])
        print(tag,'\n',*arr[:3],sep='\n')
        order.extend(arr)
    header='sample source feature direction fit_gain '+metrics+' key'
    tsv('selection',header,order)
    tsv('frozen',header,[arr[0] for arr in data.values()])
    Path('frozen.sha256').write_text(hashlib.sha256(Path('frozen.tsv').read_bytes()).hexdigest()+'  frozen.tsv\n')
if __name__=='__main__':
    samples,models,truth=load()
    freeze(samples,models)
