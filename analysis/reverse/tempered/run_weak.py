"""One pre-specified interpolation after looking at both extremes."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'feedback'))
import run
class Weak(run.Tracker):
    def __init__(self,n,mode):
        assert mode=='tempered'
        super().__init__(n,'layers')
    def predict(self,rows,c,p):
        u,v=super().predict(rows,c,p)
        return u, .75*u+.25*v

if __name__=='__main__':
    run.Tracker=Weak
    run.D=D
    run.TAGS=['tempered']
    run.run(sys.argv[1],'--check' in sys.argv)
