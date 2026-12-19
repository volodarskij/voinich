"""Change just one disputed fragment in f66r.82. Keep the rest of the line intact."""
from bridge import *
def main():
    rows=[]
    for ed in FILES:
        s=flat(data(ed)['f66r.82'][2]);assert s.startswith('otcheo')
        tail=s[6:].removeprefix('daiin')
        for insert in ('','a','daiin'):
            other=units('otcheo'+insert+tail,True)
            for x in ('aror','oror'):
                for label in ('dermusdel','dermusmel','dermussdel'):
                    left=((x,'so'),('Seey','nim'));right=((other,label),)
                    vals=compare(left,right)
                    merged=list(solutions(left+right))
                    assert len(merged)==vals[5]
                    rows.append((ed,x,insert or '-',other,label,len(merged),example(fixed(merged)),vals[7]))
    write('bridge_omit.tsv','source66 start116 inserted EVA66 goal66 count fixed example',rows)
if __name__=='__main__':main()
