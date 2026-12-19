"""Check optional public inputs. Only --fetch connects to their publishers. Never replace a file."""
import argparse, hashlib, sys, time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request
from verify import checked_file,valid_name
from dossier import rows

HOSTS={'collections.library.yale.edu','simoneresearch.com','www.ic.unicamp.br',
       'www.intcal.org','www.voynich.nu','voynich.nu','zenodo.org'}
LIMIT=32*1024*1024

def allowed(addr):
    p=urlsplit(addr)
    if p.scheme!='https' or p.netloc not in HOSTS:
        raise ValueError('Unlisted origin '+addr)
    return addr

class PublicRedirects(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        return super().redirect_request(req,fp,code,msg,headers,allowed(newurl))

def download(opener,row,path):
    time.sleep(0.35)
    request=Request(allowed(row['url']),headers={'User-Agent':'MS408-writing-research/1.0'})
    with opener.open(request,timeout=60) as stream:
        data=stream.read(LIMIT+1)
    if len(data)>LIMIT or hashlib.sha256(data).hexdigest()!=row['sha256']:
        raise ValueError('Unexpected version or response. No file saved')
    with path.open('xb') as f:
        f.write(data)

def run(mode,folder,fetch):
    src=[r for r in rows('source_files') if mode=='full' or r['set']=='text']
    if fetch:folder.mkdir(parents=True,exist_ok=True)
    opener=build_opener(PublicRedirects()) if fetch else None
    good=saved=0
    failed=[]
    for r in src:
        assert valid_name(r['filename'])
        p=folder/r['filename']
        try:
            if p.exists() or p.is_symlink():
                if not p.is_file() or checked_file(p)!=r['sha256']:
                    raise ValueError('Existing input differs. Left unchanged')
                good+=1
            elif fetch:
                print('Request',r['filename'],flush=True)
                download(opener,r,p)
                saved+=1
            else:
                raise FileNotFoundError('Missing input')
        except (OSError,ValueError) as ex:
            failed.append((p.name,str(ex),r['url']))
    print('Already present:',good,' Downloaded:',saved,' Missing or changed:',len(failed))
    if failed:
        for record in failed:print(*record,sep='\t',file=sys.stderr)
        raise SystemExit(1)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mode',choices=['text','full'])
    ap.add_argument('folder',type=Path)
    ap.add_argument('--fetch',action='store_true',help='Retrieve missing public files over HTTPS and validate their SHA-256 before saving.')
    args=ap.parse_args()
    run(args.mode,args.folder,args.fetch)
