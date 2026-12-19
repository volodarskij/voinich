"""Check the Colab export, load the 32 state dictionaries on CPU and verify a sample."""
import csv
from pathlib import Path
import tempfile
from zipfile import ZipFile
import hashlib
import random

import torch

from experiment import Restore, TEST_SEED, cases, pack
from corpora import load
from report import summarize
import json

root = Path(__file__).parent / 'colab'
weights = root/'weights'


def main():
    torch.set_num_threads(2)
    summary = json.loads((root/'summary.json').read_text())
    rows = list(csv.DictReader((root/'runs.csv').open()))
    files = [f"{r['source']}-{r['held']}-{r['seed']}-10" for r in rows]
    checksums = {name: h for h,name in (r.split() for r in (weights/'SHA256SUMS').read_text().splitlines())}
    assert len(set(files))==len(checksums)==32
    with ZipFile(root/'voynich28_8e60a56fc5_full_cuda.zip') as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == {'summary.json','predictions.csv'}|{name+'.json' for name in files}
        assert summary==json.loads(archive.read('summary.json'))
        results=[json.loads(archive.read(key+'.json')) for key in files]
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'predictions.csv'
            assert summarize(results,output)==summary
            assert output.read_bytes()==archive.read('predictions.csv')
            print('Predictions verified:',len(output.read_text().splitlines())-1)
    model=Restore().eval()
    examples = {s:list(cases(load(s),random.Random(TEST_SEED))) for s in ('zl','it','latin','shuffle')}
    ok=0
    with torch.inference_mode():
        for key,r in zip(files,results):
            assert f"{r['source']}-{r['held']}-{r['seed']}-{r['epochs']}" == key
            path=weights/(key+'.pt')
            assert hashlib.sha256(path.read_bytes()).hexdigest()==checksums[path.name]
            model.load_state_dict(torch.load(path,weights_only=True,map_location='cpu'),strict=True)
            assert all(torch.isfinite(v).all() for v in model.parameters())
            sample=[ex for ex in examples[r['source']] if ex[0] in r['held']][:8]
            assert [tuple(x[:3]) for x in r['main'][:8]]==[x[:3] for x in sample]
            val=model(*pack(sample,'cpu'))
            assert torch.isfinite(val).all()
            ok+=sum((a>0)==(b[3]>0) for a,b in zip(val.tolist(),r['main'][:8]))
    print('Valid model files',len(files),'CPU / GPU prediction matches',ok,'of',8*len(files))
    assert ok>=250

if __name__=='__main__':
    main()
