from pathlib import Path
import json,struct,hashlib,sys
D=Path(__file__).resolve().parent
for name,item in json.loads((D/'manifest.json').read_text()).items():
    dictionary=[bytes.fromhex(t) for t in json.loads((D/(name+'.json')).read_text())]
    raw=b''.join(dictionary[i] for i, in struct.iter_unpack('>H',(D/(name+'.bin')).read_bytes()))
    if hashlib.sha256(raw).hexdigest()!=item['sha256']:raise ValueError(name)
    if len(sys.argv)>1:
        target=Path(sys.argv[1]);target.mkdir(parents=True,exist_ok=True)
        with (target/(name+'.txt')).open('xb') as f:f.write(raw)
    print(name,len(raw),'OK')
