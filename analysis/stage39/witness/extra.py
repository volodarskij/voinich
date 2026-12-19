"""Descriptive cross-checks f67r1 and f67v2 after viewing the transcriptions."""
from test_disk import D,books,sizes,write,url,vec
# Pixel coordinates inside IIIF regions at the specified resolution.
other=[
    ('f67r1','110,670,2390,2450','1800,',8,[
        [(1018,324)],[(1258,425)],[(1366,668),(1463,659)],[(1446,949),(1526,966)],
        [(1331,1209),(1409,1286)],[(1103,1410),(1123,1510)],[(780,1454),(746,1538)],
        [(535,1321),(458,1401)],[(372,1080),(294,1102)],[(382,810),(314,781)],
        [(429,490),(490,550)],[(732,346)]]),
    ('f67v2','0,0,2500,3000','full',1,[
        [(432,294),(588,299),(483,448)],[(2183,324),(2340,272),(2367,434),(2218,492)],
        [(259,2340),(457,2313),(261,2554),(441,2523)],[(2062,2478),(2116,2640),(2216,2770),(2331,2610)]])
]
def run():
    rows=[]
    for page,region,width,start,centers in other:
        for i,points in enumerate(centers):
            j=start+i if page=='f67r1' else [1,2,21,22][i]
            row=dict(page=page,n=len(points),centres=vec([f'{x},{y}' for x,y in points]),url=url(page,region,width))
            for edge,num in [('prev',j),('next',8+(j-7)%12 if page=='f67r1' else j)]:
                row[edge]=name=f'{page}.{num}'
                for book,text in books.items():
                    raw=text[name].raw if name in text else ''
                    row[edge+'_'+book]=raw
                    row[edge+'_'+book+'_i']=next(iter(sizes(raw)))[0] if raw and '?' not in raw else ''
            rows.append(row)
    write(D/'extra.tsv',rows)
if __name__=='__main__':run()
