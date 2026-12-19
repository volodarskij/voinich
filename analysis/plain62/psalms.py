from pathlib import Path
import urllib.parse,subprocess,time
B=Path(__file__).resolve().parent
def titles():
    for name in ['Liber_Genesis','Liber_Psalmorum','Liber_Ecclesiastes','Canticum_Canticorum','Evangelium_Secundum_Matthaeum','Evangelium_Secundum_Joannem','Apocalypsis']:
        yield name,'https://la.wikisource.org/wiki/Vulgata_Clementina/'+urllib.parse.quote(name)
if __name__=='__main__':
    for name,url in titles():
        path=B/'source'/(name+'.html')
        if path.exists(): continue
        r=subprocess.run(['curl','-fsSL','--max-time','20','-A','VoynichSourceStudy/1.0 (textual comparisons, noncommercial)',url],capture_output=True)
        if r.returncode==0 and b'mw-parser-output' in r.stdout:
            path.write_bytes(r.stdout)
            print(name,len(r.stdout),flush=True)
        else: print(name,r.stderr[:90],flush=True)
        time.sleep(0.7)
