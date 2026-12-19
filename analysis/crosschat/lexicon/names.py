from lex import *
text=(D/'oldid.html').read_text(encoding='latin1')
sets=defaultdict(set)
for table in re.findall(r'<TABLE.*?</TABLE>',text,re.I|re.S):
    if 'Silene scambis' not in table:continue
    for line in re.findall('<TR.*?</TR>',table,re.I|re.S):
        cells=re.findall('<TD[^>]*>(.*?)</TD>',line,re.I|re.S)
        if not cells or not cells[0].startswith('f'):continue
        for name in re.findall(r'\b[A-Z][a-z]{3,}\b',re.sub('<[^>]*>',' ', ' '.join(cells[1:]))):
            sets[name].add(cells[0].strip())
if __name__=='__main__':
    for w,l in sets.items():
        if len(l)>1:print(w,sorted(l))
