"""Optional download of public editions, no manuscript material is sent."""
from pathlib import Path
import subprocess, time, sys
base=Path(__file__).resolve().parent/'sources'
base.mkdir(exist_ok=True)
books={'pliny':('Naturalis_Historia/Liber_', 'II XII XIII XIV XV XVI XVII XVIII XIX XX XXI XXII XXIII XXIV XXV XXVI XXVII XXVIII XXIX XXX XXXI XXXII'),
       'celsus':('De_medicina_(Celsus)/','I II III IV V VI VII VIII'),
       'isidore':('Etymologiarum_libri_XX/Liber_','III IV XI XII XVI XVII XX')}
def items():
    for name,(stem,nums) in books.items():
        for num in nums.split():
            yield name+'_'+num,'https://la.wikisource.org/wiki/'+stem+num
if __name__=='__main__':
    for name,url in items():
        if len(sys.argv)>1 and name not in sys.argv[1:]: continue
        target=base/(name+'.html')
        if target.exists(): continue
        r=subprocess.run(['curl','-fsSL','--max-time','18','--retry','1','-A','VoynichSourceStudy/1.0 (textual comparisons, noncommercial)',url],capture_output=True)
        if r.returncode==0 and len(r.stdout)>18000 and b'mw-parser-output' in r.stdout:
            target.write_bytes(r.stdout)
            print(name,len(r.stdout),flush=True)
        else: print(name,'failed',len(r.stdout),r.stderr[:150],flush=True)
        time.sleep(0.65)
