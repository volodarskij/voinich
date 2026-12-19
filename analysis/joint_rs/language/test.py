from score import *
def heldout(samples,models,truth):
    assert Path('frozen.sha256').read_text().split()[0]==hashlib.sha256(Path('frozen.tsv').read_bytes()).hexdigest()
    metrics_rows=[];keys=[];perms=[];details=[]
    rng=random.Random(941323)
    for row in csv.DictReader(open('frozen.tsv'),delimiter='\t'):
        tag,name,rule,sign,key=row['sample'],row['source'],row['feature'],int(row['direction']),row['key']
        names,blocks=represent(samples[tag],rules[rule])
        abc,p=models[name]
        tbl=np.array([show(name,abc).index(c) for c in key])
        tr=rawcounts(blocks[0])
        keys.extend((tag,names[j],key[j],tr[j]) for j in range(48))
        for i in [2,3]:
            lines=sequence(blocks[i],sign)
            observed=stats(tbl,p,tr,lines)
            hit=''
            if tag in truth:
                actual=show(tag,truth[tag][i])
                rec=''.join(key[t] for line in lines for t in line)
                hit=sum(a==b for a,b in zip(rec,actual,strict=True))
            # Each within-run randomization keeps both edge words.
            null=[]
            for j in range(199):
                shuffled=[x[:1]+rng.sample(x[1:-1],len(x)-2)+x[-1:] if len(x)>3 else x for x in lines]
                gain=stats(tbl,p,tr,shuffled)[4]
                null.append(gain)
                perms.append((tag,parts[i],j+1,gain))
            tail=(1+sum(x>=observed[4]-1e-12 for x in null))/200
            metrics_rows.append((tag,name,rule,sign,parts[i],*observed,hit,np.mean(null),tail))
            print(*metrics_rows[-1],flush=True)
            details.append((tag,parts[i],len(lines),sum(max(len(l)-2,0) for l in lines if len(l)>3),
                            sum(x.count(47) for x in lines)))
    tsv('keys','sample class letter count_train',keys)
    tsv('test','sample source feature direction part '+metrics+' correct_letters mean_permuted_gain p',metrics_rows)
    tsv('permutations','sample part permutation gain_train',perms)
    tsv('coverage','sample part runs shuffled_slots catchall',details)
if __name__=='__main__':heldout(*load())
