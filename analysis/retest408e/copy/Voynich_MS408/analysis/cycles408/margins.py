"""Centres of readable additions and comparable forms."""
from core import *
ADDITIONS=[
 ('caption',192,550,3328,0,955,2.26),
 ('line66',192,555,3184,0,800,7),
 ('daiin',192,437,3191,0,158,2.02),
 ('german',192,171,3369,0,296,1.88),
 ('rot',82,1680,3030,0,234,0.82),
 ('numbers',171,818,714,0,445,.7),
 ('left',171,804,714,0,300,.5),
 ('middle',171,827,1450,0,300,.5),
 ('right',171,807,2126,0,300,.5),
 ('end',277,1150,551,3,1210,7),
 ('last',277,767,567,6,290,2.7),
 ('nim',277,1406,541,2,536,3.4),
 ('same',256,1080,2040,0,328,2.8),
 ('other',217,1547,2853,0,395,3.4),
 ('second',210,679,2922,0,434,3.55),
 ('third',269,1450,386,0,425,3.55),
 ('outside',277,1090,404,2,1580,3.25)]
def spots():return {s:c for s,*c in ADDITIONS}
if __name__=='__main__':write('additions.tsv','example image x y angle width aspect',ADDITIONS)
def spectral():
    rows=read(B.parent/'stage34/originals.tsv')
    out={}
    for i,img in enumerate(sorted((B.parent/'stage34/ms').glob('Voynich_116v*.jpg'))):
        info=next(r for r in rows if r['title']==img.name)
        assert img.stat().st_size==int(info['size'])
        out[str(3000000+i)]=['../stage34/ms/'+img.name,6132,8176,info['url']]
    assert len(out)==2
    return out
def more_spectral():
    return {str(3000002+j):['inputs/RIT/'+r['local'],6132,8176,r['url']] for j,r in enumerate(read('inputs/RIT/sources.tsv'))}
# Additional centres, after taking the JPEG orientation flag into account.
OWNER={'yale':(76,1141,3120,0,1430),'bottom':(3000002,1765,6448,0,2580),
       'colour':(3000003,1765,6448,0,2580),'number':(3000002,2420,6795,0,980),
       'first':(3000004,4140,2113,0,425),'april1':(3000005,3922,3565,-7,371),
       'april2':(3000006,2842,4385,-14,379)}
CROSS={'line':(277,1170,446,4,1260),'ma':(277,1657,431,0,305),'rit':(3000000,4460,1146,0,568),
       'one':(277,877,476,0,170),'two':(277,1122,461,0,170),'three':(277,1687,445,0,170),
       'rival':(277,793,405,0,170)}
