"""Specific modern controls on historical transcriptions. Deliberate counterexamples are fabricated."""
from pathlib import Path
import sys,json,zlib
import numpy as np
from itertools import groupby
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'reader'))
from decode import parity,interval,restore,unpack,ABC
from corpus import pages,write

def fake(windows):
    a=parity([[w for name,w in windows[:280]]])
    result=dict(first=windows[0][0],last=windows[279][0],raw=a.hex(),examples=[])
    for phrase in ['Лист сухой','Лист сырой']:
        data=phrase.encode('utf8')
        goal=(bytes([len(data)])+data+zlib.crc32(data).to_bytes(4,'big')).ljust(35,b'\0')
        mask=bytes(x^y for x,y in zip(a,goal))
        got=unpack(bytes(x^y for x,y in zip(a,mask)))
        assert got==phrase
        result['examples'].append(dict(fabricated=phrase,mask=mask.hex()))
    return result
def main():
    net=restore('ZL',0).double().eval()
    records=[]
    detail=[]
    for ed in ['ZL','IT']:
        cells=[]
        groups=defaultdict(list)
        for p in pages(ed):
            for r in p['lines']:
                for j,w in enumerate(r['words']):
                    if w:
                        item=(r['id']+'.w'+str(j+1),w)
                        cells.append(item)
                        if p['lang'] in ['A','B']:groups[p['q'],p['lang']].append(item)
        digits=np.array([ABC.index(w[0])%2 for label,w in cells],np.uint8)
        windows=np.packbits(np.lib.stride_tricks.sliding_window_view(digits,280),axis=1)
        lengths=hits=0
        for j,x in enumerate(windows):
            lengths+=int(1<=x[0]<=30)
            good=unpack(x.tobytes())
            if good:
                hits+=1
                print('matched',ed,j,repr(good))
        records.append(dict(ed=ed,method='parity',tests=len(windows),valid_length=lengths,hits=hits))
        if ed=='ZL':
            result=fake(cells)
            (D/'fabricated.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
        tt=valid=exact=0
        for (q,lang),items in groups.items():
            for i in range(0,len(items)-299,300):
                rows=[[x[1] for x in items[j:j+10]] for j in range(i,i+300,10)]
                packet,cap=interval(net,lang,rows)
                assert cap>=280
                msg=unpack(packet)
                detail.append(dict(ed=ed,q=q,lang=lang,first=items[i][0],last=items[i+299][0],capacity=cap,length=packet[0],crc_utf8=int(bool(msg))))
                tt+=1
                valid+=int(1<=packet[0]<=30)
                exact+=int(bool(msg))
        records.append(dict(ed=ed,method='interval',tests=tt,valid_length=valid,hits=exact))
    write(D/'historical.tsv',records)
    write(D/'historical_blocks.tsv',detail)
    print(records)
if __name__=='__main__':main()
