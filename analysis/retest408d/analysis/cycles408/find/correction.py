from hook2 import *
def main():
    ctrl=list(controls())
    bad=ctrl[8]
    assert bad[1]=='f85r2.15.w2'
    # Quarter under the central diagram. Text runs to the left on the sheet.
    # Junction was at 142,158 in a 330x270 window, centre 1867,2573 at 3x.
    row=(*bad[:3],1867+(165-142)/3,2573+(135-158)/3,180.,-1.,0.,*bad[8:])
    v=measure2(row)
    table('correction','id name family method dx dy page x y angle score u h rx ry d1 d2 d3 d4 d5',[[round(float(t),6) if isinstance(t,(np.floating,float)) else t for t in r] for r in v])
    for fam,fn in product(('full','short'),('min','second','avg4')):
        s=[r[10] for r in v if r[2]==fam and r[3]==fn]
        print(fam,fn,[round(float(a),1) for a in (s[0],min(s),np.median(s),max(s))])
if __name__=='__main__':main()
