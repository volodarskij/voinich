"""Visual annotation from https://collections.library.yale.edu/iiif/2/1006195/2500,100,2500,2900/full/0/default.jpg.
All hand coordinates in this file are relative to that IIIF region in original pixels.
The +2500,+100 offset restores the full scan. No text data are used here.
"""
import numpy as np
OFF=np.array([2500,100])
# Axes hand marked at inner and outer ends of the radial text, clockwise from left of noon.
axes=np.array([
[1106,958,1070,499],
[1267,950,1460,324],
[1450,1010,1718,642],
[1660,1129,2110,825],
[1633,1373,2270,1416],
[1645,1590,2228,1764],
[1586,1752,2002,2134],
[1434,1850,1734,2351],
[1286,1927,1378,2546],
[1100,1925,937,2542],
[937,1829,697,2279],
[798,1749,363,2147],
[762,1596,348,1794],
[714,1495,436,1548],
[722,1285,195,1147],
[827,1110,407,772],
[950,1024,795,599]
])
# Star centres listed top to bottom. Includes three green stars and faint/dark ones.
stars=np.array([
[921,424],[1232,443],[1595,472],[926,617],[537,624],[1503,650],[1196,675],[1908,696],
[644,796],[1750,803],[768,897],[284,937],[406,1036],[2144,1074],[2000,1103],[601,1109],
[1868,1185],[230,1361],[421,1371],[2050,1572],[2219,1577],[335,1676],[195,1689],[644,1737],
[503,1870],[2055,1911],[369,1951],[270,1965],[671,2057],[582,2135],[1749,2139],[1166,2152],
[842,2233],[476,2239],[1496,2258],[1850,2269],[1144,2391],[799,2417],[1555,2422]
])
visual=[2,2,2,3,2,1,2,2,2,2,3,4,2,2,3,3,2]
def group():
    """Clockwise side of earlier axis, anticlockwise side of later axis."""
    vec=axes[:,2:]-axes[:,:2]
    vec=vec/np.linalg.norm(vec,axis=1,keepdims=True)
    dist=(stars[:,None,:]-axes[None,:,:2])*vec[None,:,::-1]
    d=dist[:,:,1]-dist[:,:,0]
    side=(d>0)&(np.roll(d,-1,axis=1)<0)
    assert np.all(side.sum(axis=1)==1)
    groupid=side.argmax(axis=1)
    sep=np.minimum(d,-np.roll(d,-1,axis=1))[side]
    return groupid,sep
if __name__=='__main__':
    groupid,sep=group()
    print(len(stars),np.bincount(groupid),min(sep))
    for j in range(len(axes)):print(j+1,stars[groupid==j].tolist(),sep[groupid==j].round(1))
