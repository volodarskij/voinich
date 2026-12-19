"""Sensitivity of the independent-ending test to additional local Latin."""
import sys
from source import *
sys.path.insert(0,str(B.parent/'constraints'))
from test_rows import compute
def main():
    seen=latin(extra=True)
    words=set(seen)
    print(len(words),sum(seen.values()),flush=True)
    counts,summary,predictions,_=compute(words)
    print(counts,flush=True)
    print('hit counts',Counter((row[8],row[11],row[12]) for row in predictions))
    write('transfer.tsv','Q O K T L CH SH ends missing OLCH OTCH OLCH_hits OTCH_hits collision',predictions)
    print('end sets that support all 10 starts',Counter(r[7] for r in predictions if r[8]==0).most_common(10))
    print('end sets, up to 1 miss',len(set(r[7] for r in predictions)))
if __name__=='__main__':main()
