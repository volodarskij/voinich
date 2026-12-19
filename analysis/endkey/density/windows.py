from source import *
from spectrum import maxgrid,verify
def show(z):
    return ''.join(z)
def search(group,part,data):
    counts=Counter(data)
    for n,e in [(1,False),(1,True),(2,False)]:
        row=[group,part,len(data),len(counts),n,int(e)]
        for r in [False,True]:
            score,p,s=maxgrid(counts,n,e,r)
            marks=lambda x:show(x[::-1] if r else x) or '∅'
            row.extend([score,','.join(map(marks,p)),','.join(map(marks,s))])
        yield row
def main():
    verify()
    words=original()
    assert len(words)==9078
    groups=lists()
    chunks={}
    for source in ['ZL','IT']:
        skip={re.match('f[0-9]+',a)[0] for g in json.loads((LEX / check.P).read_text()) for p in g for a in p}
        chunks[source]=[tuple(re.findall('c[ktpf]h|[cs]h|i{1,3}n|ee+|.',w)) for row in check.c.iv.read(source) if row.kind.startswith('P') and re.match('f[0-9]+',row.p)[0] not in skip for w in row.words if w]
    stats=[]
    for g,value in {'open56':words,'open56-raw':list(map(show,words)),**chunks,**groups}.items():
        rows=[]
        for i in range(len(value)//len(words)):
            block=value[len(words)*i:len(words)*(i+1)]
            rows.extend(search(g,i,block))
        print(g,len(value),'blocks',len(rows)//3,'max 5 normal / with empty / twice (each direction)',
              [(max(r[6] for r in rows[j::3]),max(r[9] for r in rows[j::3])) for j in range(3)],flush=True)
        stats+=rows
    write('windows.tsv','source sample tokens types min_count allow_empty max_starts starts ends max_finals finals openers',stats)
if __name__=='__main__':main()
