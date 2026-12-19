"""Measure four short dark-ink profiles in the original Yale IIIF response f67r2s.
The profile paths were chosen by eye. This is a measurement check, not a significance test.
No edited images are written.
"""
from pathlib import Path
import numpy as np
from PIL import Image
from obtain import regions
from source import url,write,get
D=Path(__file__).resolve().parent
profiles={
    'left_outer': (340,495,325,256), 'left_inner': (353,505,382,313),
    'right_outer':(953,1187,123,74), 'right_inner':(960,1192,174,136)
}
def measure():
    name='f67r2s'
    u=url(*regions[name])
    file=D/'view'/f'{name}.jpg'
    if not file.exists(): get(('witness/view/'+name,u))
    im=np.asarray(Image.open(file))[:,:,1].astype(float)
    assert im.shape[1]==1500
    rows=[]
    for label,(x1,x2,y1,y2) in profiles.items():
        X=np.arange(x1,x2)
        Y=np.round(y1+(y2-y1)*(X-x1)/(x2-x1)).astype(int)
        signal=im[Y[:,None]+np.arange(-6,7),X[:,None]].mean(axis=1)
        signal=np.convolve(signal,np.ones(5)/5,'same')
        for threshold in [140,145,150,155,160,165]:
            mask=signal<threshold
            mask[:4]=mask[-4:]=False
            changes=np.where(np.diff(mask.astype(int)))[0]+1+x1
            runs=[(int(a),int(b)) for a,b in changes.reshape(-1,2) if b-a>4]
            rows.append(dict(profile=label,x1=x1,y1=y1,x2=x2,y2=y2,threshold=threshold,runs=len(runs),x_spans=' '.join(f'{a}-{b-1}' for a,b in runs),url=u))
    write(D/'profiles.tsv',rows)
if __name__=='__main__':measure()
