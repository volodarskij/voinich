from frame import *
for ed in ['ZL','IT']:
 for region in [True,False]:
  for mode in ['full','spaced','one']:
   g=groups(ed,mode,region);z,_=calc(g);diff=z[:,1]-z[:,2]
   print(ed,region,mode,diff[0],round(diff[1:].mean(),1),np.mean(diff>=diff[0]))
