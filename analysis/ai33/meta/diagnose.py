"""Descriptive follow-up after the predefined rejection on manuscript samples."""
import csv,sys
import numpy as np
import torch
from make import HERE,ROOT,CLASSES
from model import distance,load
from evaluate import output
from features import stats

sys.path.insert(0,str(ROOT/'analysis/stage31'))
from iv import read

def main():
    loci=list(csv.DictReader((HERE/'loci.tsv').open(),delimiter='\t'))
    s=torch.load(HERE/'weights.pt',map_location='cpu',weights_only=True)
    records=[]
    training=load(0)[0].numpy()
    for edition in ('ZL','IT'):
        source={r.name:r for r in read(edition,join=True) if r.kind=='P0'}
        for g in '123':
            words=[w for p in loci if p['group']==g for row in p['rows'].split()
                   for w in source[row].words[:8]]
            a=stats(words)[0]
            z=(torch.tensor(a)-s['mean'])/s['sigma']
            ds=distance(s['x'],s['y'],z[None,:])[0]
            ratios=ds/s['cal']['main'].max(1).values
            records.append(dict(book=g+'_'+edition,**dict(zip(CLASSES,ratios.tolist())),
                                extreme_indices=' '.join(map(str,z.abs().topk(5).indices.tolist())),
                                character_count=a[0],h2=a[9],length=a[47],word_types=a[40],first_mi=a[66]))
    output('diagnostics.tsv',records)
    ix=[0,9,47,40,66]
    output('ranges.tsv',[dict(label=k,**dict(zip(['character_count','h2','length','word_types','first_mi'],fun(training[:,ix],axis=0))))
                         for k,fun in [('min',np.min),('median',np.median),('max',np.max)]])

if __name__=='__main__':
    main()
