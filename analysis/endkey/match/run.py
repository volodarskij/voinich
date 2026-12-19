"""Rebuild the library locally and check that hidden cells do not affect fits."""
import os,subprocess,tempfile
from contextlib import redirect_stdout
from pathlib import Path
from prepare import B, prepare, save, open_data
from evaluate import evaluate
from crosstext import cross

def run(folder):
    prepare(folder)
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra','-fopenmp',B/'solve.cpp','-o',folder/'solve'],check=True)
    env={**os.environ,'OMP_NUM_THREADS':os.environ.get('OMP_NUM_THREADS','3')}
    def solve(src,dst):
        with (folder/dst).open('w') as f:
            subprocess.run([folder/'solve',folder/'library',folder/src],env=env,stdout=f,check=True)
    solve('controls','fits1')
    solve('tests','fits2')
    matrix=open_data()[2]['open56']
    with (folder/'leak').open('w') as f:
        for i in range(19):
            v=matrix.copy()
            if i<14:v[i,:]=100000
            else:v[:,i-14]=100000
            save(f,'mask'+str(i),v)
    solve('leak','audit')
    original=(folder/'fits2').read_text().splitlines()[:19]
    altered=(folder/'audit').read_text().splitlines()
    for i in range(19):
        assert original[i].split()[1:]==altered[19*i+i].split()[1:]
    print('All 19 masks passed the overwrite test.')
    evaluate(folder)
    with (B/"other.txt").open("w") as out,redirect_stdout(out):cross(folder)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as name:run(Path(name))
