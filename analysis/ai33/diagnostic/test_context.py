"""Exploratory stage 28 inference only. Run with the project root as argument.
~/.cache/voinich-torch/bin/python -B test_context.py /home/codex/projects/voinich
"""
from pathlib import Path
import sys, random, json, hashlib
from collections import Counter
import torch

sys.dont_write_bytecode = True
stage = Path(sys.argv[1]).resolve() / 'analysis' / 'stage28'
sys.path.insert(0, str(stage))
from experiment import Restore, FOLDS, TEST_SEED, BATCH, cases, pack
from corpora import load

def reverse_far(row):
    q, page, code, (line, i, b, j) = row
    assert not b
    keep = lambda k: min(abs(i-k),abs(j-k)) <= 1 or not line[k]
    it = iter([w for k,w in enumerate(line) if not keep(k)][::-1])
    v = tuple(w if keep(k) else next(it) for k,w in enumerate(line))
    assert Counter(v) == Counter(line) and v[i-1:i+2] == line[i-1:i+2] and v[j-1:j+2] == line[j-1:j+2]
    return q, page, code, (v, i, b, j)

def diagonal(module,args,kwargs):
    # Each query can only attend to itself. For padded tokens the output is discarded.
    n=args[0].size(1)
    kwargs['src_mask']=~torch.eye(n,dtype=torch.bool)
    kwargs['src_key_padding_mask']=None
    return args,kwargs

def infer(net, rows):
    return torch.cat([net(*pack(rows[k:k+BATCH],'cpu')) for k in range(0,len(rows),BATCH)])

@torch.inference_mode()
def run():
    torch.set_num_threads(2)
    root = stage/'colab'
    expected = {r['corpus']:r for r in json.loads((root/'summary.json').read_text()) if r['task']=='main'}
    checksums = {name:h for h,name in (r.split() for r in (root/'weights'/'SHA256SUMS').read_text().splitlines())}
    net = Restore().eval()
    for corpus in ('zl','it','latin','shuffle'):
        test = list(cases(load(corpus),random.Random(TEST_SEED)))
        rows = []
        for held in FOLDS:
            group = [r for r in test if r[0] in held]
            swap = list(map(reverse_far,group))
            margins=[]
            for seed in [28,73]:
                file = root/'weights'/f'{corpus}-{held}-{seed}-10.pt'
                assert hashlib.sha256(file.read_bytes()).hexdigest()==checksums[file.name]
                net.load_state_dict(torch.load(file, map_location='cpu',weights_only=True))
                normal=infer(net,group)
                rev=infer(net,swap)
                hooks=[layer.register_forward_pre_hook(diagonal,with_kwargs=True) for layer in net.blocks]
                local=infer(net,group)
                assert torch.equal(infer(net,swap),local)
                for h in hooks: h.remove()
                margins.append(torch.stack([normal,rev,local],dim=1))
            mean=torch.stack(margins).mean(0)
            assert torch.isfinite(mean).all()
            score=(mean>0).float()+.5*(mean==0)
            for a,b,vals in zip(group,swap,score.tolist()):
                rows.append((a[0],a!=b,*vals))
        assert len(rows)==expected[corpus]['n']
        assert sum(r[2] for r in rows)==expected[corpus]['correct']
        for sub in [rows, [r for r in rows if r[1]]]:
            print(corpus, 'all' if sub is rows else 'changed', len(sub), 'full, reversed, diagonal')
            print([round(sum(r[i] for r in sub)*100/len(sub),3) for i in [2,3,4]])
            for i in [3,4]:
                wins=Counter((r[2]-r[i]) for r in sub)
                delta=Counter()
                for r in sub: delta[r[0]]+=r[2]-r[i]
                print('full minus',('reverse' if i==3 else 'diagonal'),dict(wins),'by quire',dict(delta),flush=True)

if __name__ == '__main__': run()
