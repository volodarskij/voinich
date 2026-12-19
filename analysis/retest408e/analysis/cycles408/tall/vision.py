"""Train only on clear transcriptions of paragraph glyphs outside hand 4."""
from sample import *
from nnshape import torch,np,normalize,learn,seeds,time
def run():
    torch.set_num_threads(3);torch.use_deterministic_algorithms(True)
    rows=read('strokes.tsv')
    sel=np.array([r['used']=='1' and r['hand']!='4' for r in rows])
    assert len(sel)==len(np.load(B/'strokes.npz')['x'])
    y=torch.tensor([1. if r['label']=='a' else -1. for r in rows if r['used']=='1' and r['hand']!='4'])
    x=normalize(np.load(B/'strokes.npz')['x'][sel])
    check=normalize(np.load(T/'private.npz')['samples'])
    answers=[]
    for seed in seeds:
        start=time.time()
        answers.append(learn(x,y,check,seed))
        print(seed,len(x),round(time.time()-start,1),flush=True)
    tbl('oval_network',' '.join('run'+str(i) for i in range(1,6)),zip(*answers))
if __name__=='__main__':run()
