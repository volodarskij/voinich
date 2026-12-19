import sys
sys.path.insert(0,'..')
from source import *
records=load('measurements.tsv')
ids=['f104r.6.w6','f104r.9.w5','f104r.14.w1','f104r.22.w12','f104r.41.w10',"f104v.1.w12","f104v.1.w11","f104v.42.w8","f104v.11.w9","f84v.10.w7","f104r.13.w9","f108r.12.w7","f108r.27.w9","f108r.50.w10","f104v.1.w7","f104v.1.w10","f104r.13.w2","f104r.13.w3","f104r.13.w6"]
fetch([('trace/examples/'+r['id'],r['URL']) for r in records if r['id'] in ids],'trace/examples.tsv')
