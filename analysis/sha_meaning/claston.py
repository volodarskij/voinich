"""Concordance for selected windows in Glen Claston's original alphabet.
The row and group offsets are manual, since order and punctuation differ.
The assertions guard against silent realignment of the underlying snapshots.
"""
from pathlib import Path
from hashlib import sha256
import re
from loci import BASE,raw,corpus,table
SOURCE=BASE.parent.parent/'data/voyn_101.txt'
# ZL line, first group, count, GC title, first period-delimited field, value
ITEMS="""f84r.15 3 5 84r.3 3 5c89.4ohc79.4ohC79.4oh,c79.1c79
f84r.22 5 5 84r.10 5 5c89.4ohc79.4ohcc89.4ohcc89.1c79
f84r.22 4 4 84r.10 4 oe.5c89.4ohc79.4ohcc89
f75v.47 5 4 75v.21 5 oe.2c89.4ohc89.4ohC89
f84r.18 2 4 84r.6 2 oe.3c89.4ohc79.5c89.ohc79
f77r.14 4 5 77r.6 4 4okC89.4oham.5c89.4ohcc89.4okc79
f77r.27 2 5 77r.19 2 4ohan.oham.2c89.4ohcc89.4okc89
f83r.6 4 5 83r.6 4 oe1c89.4oham.1c89.4ohC89.e1c89
f107v.35 6 5 107v.35 6 2c89.4oham.1c89.4ohC79.eoe
f79v.8 3 4 79v.8 3 ohc89.kc79oe.2cc7(.4ohC9
f81r.12 1 5 81r.12 1 9,1c89.kc89.oe.2cc89.4ohC9
f84r.31 8 4 84r.19 9 oehc79.4ohc79.4oh9.1c79
f84r.36 8 4 84r.24 8 9hay.ohc89.4oh9.1c89
f23v.6 3 3 23v.6 3 2h29.ohoe.8am
f23v.7 4 3 23v.7 4 2oe.4ohoe.8am
f108v.13 2 3 108v.13 2 1coe.4ohC(.4ohC7,(
f108v.13 7 3 108v.13 7 1H9.ohC9.4ohcc89
f84r.4 1 1 84r.labels_top_1 4 ohc69
f84r.8 1 1 84r.labels_top_1 9 okc89
f84r.25 10 2 84r.13 10 ohc89.okc89
f75v.54 1 1 75v.pond_text_3 1 okc89
f75v.55 1 1 75v.pond_text_4 1 okC9
f75v.56 1 1 75v.pond_text_5 1 4okc89
f75v.13 8 3 75v.7 9 kc79.okc79.kc79
f77r.3 1 1 77r.labels_top 3 okc89
f77r.5 1 1 77r.labels_top 5 okoe
f77r.15 2 3 77r.7 2 2c79.4okoe.5c89
f77r.42 1 3 77r.34 1 4ohcc89.4okc79.4ohC89
f82v.2 1 1 82v.labels_top 2 okc89
f82v.11 9 3 82v.7 9 yoe.4okc89.yoe
f75v.47 5 7 75v.21 5 oe.2c89.4ohc89.4ohC89.4okay.oe%c89.oe89
f78v.2 1 2 78v.2 1 oe5c89.4ohc8(
f81v.18 5 3 81v.18 5 oe.2c89.4ohc79
f75r.33 2 6 75r.33 2 e,2c89.4oe.1c8(.4ohan
f81v.17 4 3 81v.17 4 2c89.4oe,1c89.4ohan
f75v.7 9 2 75v.4 9 okc89.4okc89
f75r.38 1 5 75r.38 1 4ohcc79.4ohC79.4ohc89.4ohc89.4ohcc79
f79v.19 5 3 79v.19 6 4ohc89.4ohc89.4ohc89
f108v.40 3 3 108v.40 3 4ohcc79.4ohC89.4ohC89
f99r.18 8 1 99r.4 8 ohcoe9
f99r.25 1 1 99r.labels_middle_1 6 ohcoe9
f99r.18 5 1 99r.4 5 1o89
f99r.23 1 1 99r.labels_middle_1 4 1oh9
f89r2.5 1 1 89r2.labels_top 5 oj1cos
f89r2.22 5 1 89r2.8 5 oj1coy
f99v.31 1 1 99v.labels_middle_2 7 8oe7ap
f99v.34 11 1 99v.11 11 8oe7ap
f72r1.8 1 1 72r1.2nd_ring 10 okayae89
f72r2.7 1 1 72r2.2nd_ring 3 okay,ae89
f72r1.16 1 2 72r1.4th_ring 4 ohC9.ay9
f72r2.12 1 2 72r2.2nd_ring 8 ohC9.ay9
f72r2.8 1 1 72r2.2nd_ring 4 ohaeay
f72r2.9 1 1 72r2.2nd_ring 5 ohae
f72r2.10 1 1 72r2.2nd_ring 6 ohae9
f72r2.11 1 1 72r2.2nd_ring 7 ohae"""


def concordance():
    entries={}
    for n,line in enumerate(SOURCE.read_bytes().decode('latin1').split('\n'),1):
        m=re.match('^<([^>]+)>(.*)',line.rstrip('\r'))
        if not m:continue
        entries[m[1]]=(n,m[2].rstrip('=-').split('.'))
    out=[]
    for row in ITEMS.splitlines():
        a,i,w,b,j,value=row.split()
        i=int(i);w=int(w);j=int(j);count=value.count('.')+1
        n,ls=entries[b]
        assert '.'.join(ls[j-1:j-1+count])==value,(row,ls)
        z=corpus('ZL')[a][1][i-1:i-1+w]
        assert len(z)==w and all(z)
        z=' '.join(z)
        out.append([a,i,w,z,b,j,count,value,n,sha256(z.encode('ascii')).hexdigest(),
                    sha256(value.encode('latin1')).hexdigest()])
    return out


if __name__=='__main__':
    out=concordance()
    table('gc_readings.tsv','ZL_locus ZL_start ZL_n ZL GC_locus GC_start GC_n GC source_line ZL_sha256 GC_sha256',out)
    print(len(out),'checked windows, original SHA-256',sha256(SOURCE.read_bytes()).hexdigest())
