"""Write a manifest of Yale IIIF regions or download verbatim copies with --fetch."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source import B,write,fetch,url
d='witness'
regions={
 'f67v1full': ('f67v1','2500,100,2500,2900','full',0),
 'f67r2full': ('f67r2','2500,100,2500,2900','full',0),
 'f67v2full': ('f67v2','0,0,2500,3000','full',0),
 'f67v1n': ('f67v1','3250,225,1010,265','1700,',0),
 'f67v1s': ('f67v1','3190,2635,985,230','1650,',180),
 'f67v1case': ('f67v1','2540,1650,875,770','full',0),
 'f67v1case1': ('f67v1','4010,1570,830,715','full',0),
 'f67r2n': ('f67r2','3120,250,1010,235','1900,',0),
 'f67r2s': ('f67r2','3660,2420,668,285','1500,',180),
 'f67r2se': ('f67r2','4200,2140,485,386','1000,',145),
 'f67r2sw': ('f67r2','3030,2380,650,365','1100,',200),
 'f67r2nw': ('f67r2','2610,443,550,480','1050,',45),
 'rad17': ('f67v1','3710,380,292,705','full',74),
 'rad19': ('f67v1','4060,830,630,480','full',34),
 'rad20': ('f67v1','4070,1400,800,195','1200,',0),
 'rad21': ('f67v1','4070,1610,760,334','full',343),
 'rad25': ('f67v1','3360,1960,320,775','full',255),
 'rad27': ('f67v1','2790,1790,610,530','full',222),
 'f67r1full': ('f67r1','110,670,2390,2450','1800,',0),
 'f67r2right': ('f67r2','3730,2600,229,105','1500,',180),
}
if __name__=='__main__':
 pairs=[(f'{d}/view/{name}',url(*spec)) for name,spec in regions.items()]
 if '--fetch' in sys.argv:fetch(pairs,f'{d}/regions.tsv')
 else:write(B/d/'regions.tsv',[dict(file=k+'.jpg',url=v) for k,v in pairs])
