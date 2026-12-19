"""Compile a disposable executable and regenerate all output files."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

os.chdir(Path(__file__).resolve().parent)
subprocess.run(['sha256sum','-c','inputs.sha256','plan.sha256','exact_plan.sha256',
                'order_plan.sha256'],check=True)
with tempfile.TemporaryDirectory(dir='.') as tmp:
    binfile=Path(tmp)/'search'
    subprocess.run(['g++','-std=c++17','-O3','search.cpp','-o',str(binfile)],check=True)
    subprocess.run([sys.executable,'-B','run.py'],env={**os.environ,'INVERSE_EXE':str(binfile)},
                   check=True)
subprocess.run([sys.executable,'-B','exact.py'],check=True)
for script,name in [('order_check.py','order.txt'),('verify.py','checks.txt')]:
    with open(name,'w') as stream:
        subprocess.run([sys.executable,'-B',script],stdout=stream,check=True)
subprocess.run(['sha256sum','-c','results.sha256'],check=True)
