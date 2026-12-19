"""Reinspect frames; no local image files are produced except browser QA."""
from display import *
def inspect(t):
    a=[]
    for r in read('rim/frames.tsv'):
        z=min((170-10)/float(r['width']),(110-20)/float(r['height']))
        a.append([r['locus'].split('.')[1]+'.'+r['group']+' '+r['normalized'],194,r['x'],r['y'],r['angle'],round(z,4)])
    for j in (0,70,140):view(t,a[j:j+70],170,110,10,'qa'+str(j))
if __name__=='__main__':run(inspect)
