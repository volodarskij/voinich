"""Post hoc comparison of the hybrid's 100 predictions with the original threshold."""
from common import *
from collections import Counter
def run():
    profiles={(r['source'],r['target']):r for r in read(GRAPH/'all_pairs.tsv')}
    out=[]
    for r in read(D/'recovery/pairs.tsv'):
        if float(r['hybrid_selected'])!=1:continue
        a=profiles[r['word_a'],r['word_b']]
        k=max(int(a[key]) for key in ('zl_ab','zl_ba','it_ab','it_ba'))
        assert int(k<=5)==int(r['actual'])
        out.append(dict(part=int(r['fold'])+1,rank=int(float(r['hybrid_rank'])),left=r['word_a'],right=r['word_b'],
                    linked=r['actual'],min_k=k,mean=a['mean'],ZL_a_b=a['zl_ab'],ZL_b_a=a['zl_ba'],IT_a_b=a['it_ab'],IT_b_a=a['it_ba']))
    assert len(out)==100
    write(OUT/'audit.tsv',sorted(out,key=lambda r:(r['part'],r['rank'])))
    print('Original edges, then misses by minimum k',Counter(r['min_k'] for r in out if r['linked']=='0'))
if __name__=='__main__':run()
