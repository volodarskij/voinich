from infrared import *
channels=['rgb','uv','fl','ir','tx','cmp']
fetch([('glyph/atlas-'+a,'https://voynichatlas.com/assets/img/msi/voynich-f116v-'+a+'.jpg') for a in channels],'glyph/atlas.tsv')
Y=arr(T/'f116v.jpg',.9)
for a in channels:
 A=arr(T/f'atlas-{a}.jpg',.65)
 h,w=A.shape
 print(a,h,w)
 for box in [(280,145,710,235),(180,135,498,255),(197,165,310,237)]:
    x,y,u,v=box
    V=Y[y:v,x:u]
    # independent search for the line, the two word groups, and first group.
    def trial(s):
        J=V[np.ix_(np.arange(0,v-y,1/s).astype(int),np.arange(0,u-x,1/s).astype(int))]
        M=cc(A[:400,:w*3//4],J)
        j,i=np.unravel_index(abs(M).argmax(),M.shape)
        return abs(float(M[j,i])),int(i),int(j),s,np.sign(M[j,i])
    r,X,Z,s,sign=max(trial(z) for z in np.arange(.36,.491,.005))
    print(x,round(r*sign,3),round(s,3),[tuple(round(q,1) for q in (X+s*(i-x),Z+s*(j-y))) for i,j in [(224,216),(267,210)]])
