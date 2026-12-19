"""Trace selected dark strokes from the versos only, before examining their rectos.

Coordinates from the local browser at native scale factor 1, image centre
(1090,3090) or (982.5,1367.5); vertical origin in the second view includes
the 546 px height of the first frame. Points are measurements, not readings.
"""
import numpy as np
BOXES={'f1':(945,1340,1020,1395),'f66':(780,2880,1400,3300)}
PATHS={
'f1': (
    (350,647,371,647,397,670,427,668,451,688,444,699,507,696,553,698),
    (248,703,287,727,302,754,333,759,360,746,392,739,420,696,435,653),
    (396,740,379,791,408,817,421,855,407,891,394,920,360,933,322,962,244,964,200,947,159,921,189,873,211,853,246,866)
),
'f66':(
    (62,46,87,137,94,211,92,255),
    (127,164,129,180,146,209,187,276),
    (186,176,213,228,251,264),
    (260,199,295,243,330,294,341,264,387,223,352,188,289,134,286,69),
    (230,254,286,248,323,222,353,184,396,154),
    (416,226,433,288,463,338,465,349,457,284,446,269),
    (508,344,565,271,548,215,566,133,630,116,676,55),
    (635,9,674,52,735,114,742,172,740,241),
    (568,262,617,228,645,225,676,279,683,305,660,264,639,291,619,355,615,400),
    (647,265,639,319,604,354,552,428),
    (616,110,656,96,684,62)
)}
def trace(page):
    x,y,z = (780,2880,1.3) if page=='f66' else (982.5-403/8,1367.5-819/8,8)
    points={}
    for i,coords in enumerate(PATHS[page],1):
        path=np.array(coords).reshape(-1,2)/z + np.array([x,y])-.5
        for a,b in zip(path,path[1:]):
            n=max(2,int(2*np.linalg.norm(a-b)))
            for p in np.linspace(a,b,n).round().astype(int):
                points.setdefault((p[0],p[1]),i)
    return np.array([(*key,id) for key,id in points.items()])

