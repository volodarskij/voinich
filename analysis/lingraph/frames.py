"""Find complete, directly attested substitution frames. The alignment is exact."""
from graph import *
import re
def leaf(key):return re.match(r'^f\d+',key).group()
def frames(ed):
    f=defaultdict(list)
    for r in read(EX/f'data/{ed}_test_gold.tsv'):
        ws=r['words'].split()
        for i,(l,x,h) in enumerate(zip(ws,ws[1:],ws[2:])):
            f[x,l,h].append((r['id'],i+2,r['cuts'][i:i+2]))
    found={}
    for e in read(OUT/'similar.tsv'):
        x,y=e['source'],e['target']
        for k,l,h in f:
            if k!=x or (y,l,h) not in f:continue
            for key,idx,c in f[x,l,h]:
                for key2,idx2,c2 in f[y,l,h]:
                    if leaf(key)==leaf(key2):continue
                    ident=(x,y,l,h,key,idx,key2,idx2)
                    found[ident]=(c,c2,e['mean'])
    return found
def main():
    a,b=map(frames,EDS)
    out=[]
    for key in sorted(a.keys()|b.keys()):
        x,y,l,h,k1,i1,k2,i2=key
        out.append(dict(readings='both' if key in a and key in b else ('ZL' if key in a else 'IT'),
                 left=l,word1=x,word2=y,right=h,locus1=k1,pos1=i1,locus2=k2,pos2=i2,
                 zl=' '.join(a[key][:2]) if key in a else '',it=' '.join(b[key][:2]) if key in b else '',
                 r=(a.get(key) or b[key])[2]))
    write(OUT/'frames.tsv',out)
if __name__=='__main__':main()
