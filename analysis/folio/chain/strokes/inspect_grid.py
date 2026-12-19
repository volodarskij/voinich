from PIL import Image
import numpy as np,csv,random
r=list(csv.DictReader(open('glyphs.tsv'),delimiter='\t'))
p=np.load('/tmp/stroke-patches.npy')
rng=random.Random(44)
for kind in ['audit','forms']:
 m=Image.new('L',(52*12,82*6),215)
 labels=[]
 for j,(g,s) in enumerate([('ch','000'),('ch','111'),('sh','000'),('sh','111'),('sh','222'),('sh','?')] if kind=='audit' else [('sh','111'),('sh','222')]*3):
    a=[i for i,t in enumerate(r) if t['form']==g and (t['states']==s if s!='?' else t['stable']=='0') and t['clipped']=='0' and (kind=='audit' or (int(t['hole'])>=10 if j<2 else float(t['tilt'])>(0.12 if j<4 else -2) and (j<4 or float(t['tilt'])<-.08)))]
    print(g,s,len(a))
    for k,i in enumerate(rng.sample(a,min(len(a),12))):
        m.paste(Image.fromarray(p[i]),(k*52,j*82));labels.append(i)
 m.save('/tmp/'+kind+'.png')
