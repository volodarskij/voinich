from acquire import *
regions=[
 ('f116v','635,520,260,106'),
 ('f104r','940,2000,276,96'),
 ('f66r','202,3120,632,120'),
 ('f114v','1210,1510,705,115')]
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(4) as pool:
  write(base/'inspection.tsv',list(pool.map(acquire,[(p+'-inspect',url(p,r)) for p,r in regions])))
