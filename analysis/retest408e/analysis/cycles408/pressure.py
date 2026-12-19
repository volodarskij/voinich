"""Hard consequences of the month mappings outside the fitted zodiac."""
import hashlib,unicodedata,sys
from ten import *
from latin import corpus
def normal(s):
    s=s.lower().replace('œ','oe').replace('æ','ae').replace('ſ','s')
    return re.sub('[^a-z]','',unicodedata.normalize("NFKD",s))
def check_french(directory):
    for entry in read('oldfrench.tsv'):
        f=Path(directory)/('fro_profiterole-ud-'+entry['subset']+'.conllu')
        raw=f.read_bytes()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['git_blob']
        values=[l[9:] for l in raw.decode().splitlines() if l.startswith('# text = ')]
        line=normal(''.join(values))
        assert [len(values),len(line),line.count('br'),line.count('bre')]==[int(entry[k]) for k in ['sentences','letters','br','bre']]
def compute():
    refs=defaultdict(list)
    for group,name,s in corpus():refs[group].append(s)
    allrows=[];ex=[]
    rows=read('oldfrench.tsv')
    old,br,bre=[sum(int(r[col]) for r in rows) for col in ('letters','br','bre')]
    for group,parts in refs.items():
        s=''.join(parts)
        allrows.append((group,len(s),s.count('br'),s.count('bre'),1000*s.count('br')/len(s)))
    allrows.append(('old_french',old,br,bre,1000*br/old))
    keys=[dict(p.split('=') for p in r['key'].split()) for r in read('ten_maps.tsv')]
    # All mappings, not just the first one.
    fixed={c:v for c,v in keys[0].items() if all(k.get(c)==v for k in keys)}
    assert fixed['q']==fixed['t']=='br'
    assert fixed['o']=='e'
    for ed in FILES:
        d=data(ed)
        for group in ('body','body_clean','zodiac','zodiac_clean','f1r'):
            zone=group.partition('_')[0]
            vals=[flat(units(v,True)) for a,(t,raw,v) in d.items()
                  if ((zone=='body' and a.split('.')[0] not in SIG and t.startswith('P')) or
                      (zone=='zodiac' and a.split('.')[0] in SIG and t in ('Cc','Lz')) or
                      (zone=='f1r' and a.startswith('f1r.') and t.startswith('P'))) and ('clean' not in group or '?' not in v)]
            s='|'.join(vals);n=sum(map(len,vals))
            q=s.count('q');t=s.count('t');m=q+t
            num=sum(s.count(u) for u in ('qo','to'))
            # Even granting 2 letters per unidentified token does not help.
            upper=max(sum(len(key.get(c,'--')) for c in s if c!='|') for key in keys)
            ex.append((ed,group,len(vals),n,s.count('?'),q,t,m,num,2*n,upper,1000*m/(2*n),1000*m/upper,m/(2*n)/(br/old),num/(2*n)/(bre/old)))
    write('forced.tsv','ed group records units missing q t br bre max_letters max_given_key br_per_1000_from_length br_per_1000_from_key ratio_old_french ratio_old_french_bre',ex)
    write('references.tsv','sample letters br bre br_per_1000',allrows)
    write('invariants.tsv','symbol value other_values',((c,fixed.get(c,'-'),' '.join(sorted(set(k.get(c,'?') for k in keys)))) for c in sorted(set().union(*keys))))
if __name__=='__main__':
    if len(sys.argv)>1:check_french(sys.argv[1])
    compute()
