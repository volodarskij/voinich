"""Test the selective recurrence against a serial scan. Replay nested calibration checkpoints."""
import numpy as np
from residual import Correct,SEEDS,load,tensors,D,groups,batches,torch,Selective

@torch.inference_mode()
def verify():
    torch.manual_seed(4902)
    a=-torch.rand((6,172,12,4),dtype=torch.float64)*1.25
    b=torch.randn_like(a)
    out=Selective.scan(a,b)
    state=torch.zeros_like(b[:,0])
    for j in range(a.shape[1]):
        state=a[:,j].exp()*state+b[:,j]
        torch.testing.assert_close(state,out[:,j],rtol=1.e-11,atol=1.e-11)
    print('Selective recurrence OK')
    for ed in ['ZL','IT']:
        x=load(ed)
        d=tensors(x)
        p=torch.from_numpy(np.load(D/ed/'nested.npz')['p'])
        for mode in ['rnn','lstm','mamba']:
            saved=np.load(D/ed/f'residual_{mode}.npz')['p']
            calc=np.full_like(saved,np.nan)
            for fold in range(4):
                parts=groups(x,x['fold']==fold,'page')
                logp=p[fold].clamp_min(1.e-9).log().masked_fill(~d['valid'],-1.e4)
                for k,seed in enumerate(SEEDS):
                    for case in range(2):
                        v=torch.cat([d['events'],p[fold]*case],1)
                        net=Correct(mode)
                        net.load_state_dict(torch.load(D/ed/'weights'/f'adapt_{mode}_{case}_{seed}_{fold}.pt',
                                                     weights_only=True,map_location='cpu'))
                        net.eval()
                        for idx,good in batches(parts):
                            calc[case,k,idx[good].numpy()]=net(v,logp,idx,good).softmax(-1).numpy()
                        idx=torch.from_numpy(max(parts,key=len)[None,:])
                        good=torch.ones_like(idx,dtype=torch.bool)
                        i=idx.shape[1]//2
                        original=net(v,logp,idx,good)
                        v[idx[:,i:]]=0.
                        modified=net(v,logp,idx,good)
                        assert torch.equal(original[:i+1],modified[:i+1])
                        assert not torch.equal(original[i+1:],modified[i+1:])
            assert np.max(abs(saved-calc))<2.e-6
            print(ed,mode,'16 checkpoints and interventions OK')
if __name__=='__main__':verify()
