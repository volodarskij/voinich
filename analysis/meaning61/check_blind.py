import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from blind.solver import run
import json
books=json.load(open('blind/task.json'))
out=[run(b)[0] for b in books]
assert out==json.load(open('blind/predictions.json'))
print('All 448 bits match.')
