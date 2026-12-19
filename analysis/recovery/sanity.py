"""Check masking, context reset arithmetic, and causality of both new architectures."""
from contexts import partitions
from predict import *

@torch.inference_mode()
def main():
    a=encode(read(ROOT/'public/train.jsonl')[0])
    x=a[:,:-1].clone()
    c=x[:,0].numpy()
    y=a[:,-1].numpy()
    for family in ['conv','lstm']:
        net=clone(family,57)
        q=net(x[:,None])[0].softmax(-1)[:,0]
        assert q[c==END,END].eq(0).all()
        changed=x.clone()
        changed[110:,0]=0
        changed[110:,1:]=1-changed[110:,1:]
        pred=net(changed[:,None])[0].softmax(-1)[:,0]
        assert torch.equal(pred[:110],q[:110])
        assert not torch.equal(pred[110:],q[110:])
        parts=np.repeat(np.arange(len(y)//100+1),100)[:len(y)]
        fast=partitions(c,y,q.numpy(),parts)
        for group in np.unique(parts):
            sel=parts==group
            slow=history(c[sel],y[sel],q.numpy()[sel])
            for i in [0,1]:
                np.testing.assert_allclose(slow[i],fast[i][sel],atol=1e-10)
    r=history(c,y,q.numpy())
    for i in range(1,len(c),37):
        earlier=np.flatnonzero(c[:i]==c[i])
        np.testing.assert_allclose(r[0][i],np.bincount(y[earlier],minlength=END+1))
        np.testing.assert_allclose(r[1][i],q[earlier].numpy().sum(0))
    print('Context tests passed')
if __name__=='__main__':main()
