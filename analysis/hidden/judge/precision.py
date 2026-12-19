from extract import *
ps=read('../public/challenge.jsonl')+read('../public/negative.jsonl')
@torch.inference_mode()
def redo(indices,batch,steps=210,seq=False,pad=0):
    out=[]
    for j in range(0,len(indices),batch):
        ids=np.array(indices[j:j+batch])
        if pad:ids=np.pad(ids,(0,batch-len(ids)),mode='wrap')
        yr=y[ids,:steps]
        cr=np.roll(yr,1,1);cr[:,0]=BOS
        t=(cr==BOS).cumsum(1)-1
        flags=grid([ps[i]['lang'] for i in ids])
        r=np.arange(len(ids))
        inp=np.concatenate([cr[:,:,None],flags[r[:,None],t]],axis=2)
        st=None
        inputs=torch.from_numpy(inp).transpose(0,1).contiguous()
        if seq:
            raw=net(inputs)[0].double().softmax(-1).numpy()
        else:
            raw=[]
            for q in inputs:
                logits,st=net(q[None],st)
                raw.append(logits[0].double().softmax(-1).numpy())
            raw=np.stack(raw)
        actual=np.zeros((len(ids),EOS+1,EOS+1));exp=np.zeros_like(actual)
        prob=np.empty((len(ids),steps,EOS+1))
        for k in range(steps):
            s=cr[:,k]
            z=raw[k]*(4+actual[r,s])/(4+exp[r,s])
            prob[:,k]=z/z.sum(1,keepdims=True)
            actual[r,s,yr[:,k]]+=1
            exp[r,s]+=raw[k]
        out.extend(prob)
    return np.array(out[:len(indices)])
def readall(prob,ids):
    return [phrase(encode(pr,y[i,:len(pr)],512)) for i,pr in zip(ids,prob)]
if __name__=='__main__':
    ids=np.flatnonzero(clear)
    words=set()
    for seq,b in [(False,64),(False,128),(False,32),(False,16),(False,8),(True,1),(False,1),(False,2),(False,4),(False,320),(False,256)]:
        prob=redo(ids,b,seq=seq,pad=1)
        res=readall(prob,ids)
        words.update(i for i in res if i)
        print(seq,b,sum(map(bool,res)),len(words),flush=True)
        np.save('pr'+str(int(seq))+'_'+str(b)+'.npy',prob)
        if len(words)==64:break
