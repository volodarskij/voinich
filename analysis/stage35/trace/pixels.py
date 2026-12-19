"""Enumerate enclosed paper regions independently of OpenCV labels."""
import numpy as np
def enclosed(mask):
    # Outside of each 4-connected component is defined by the rectangle.
    H,W=mask.shape
    # Pad the row on the right to keep adjacent rows apart in the bitset.
    a=np.zeros((H,W+1),dtype=np.uint8)
    a[:,:W]=mask
    stride=W+1
    def bits(x):return int.from_bytes(np.packbits(x,bitorder='little').tobytes(),'little')
    paper=bits(a)
    a[1:-1,1:W-1]=0
    def fill(source):
        while True:
            new=(source | (source<<1) | (source>>1) | (source<<stride) | (source>>stride)) & paper
            if new==source:return source
            source=new
    paper ^= fill(bits(a))
    while paper:
        component=fill(paper & -paper)
        paper ^= component
        area=component.bit_count()
        if area<15:continue
        sx=sy=0
        while component:
            low=component & -component
            component ^= low
            y,x=divmod(low.bit_length()-1,stride)
            sx+=x
            sy+=y
        yield area,sx/area,sy/area
