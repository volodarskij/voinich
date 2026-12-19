"""Reproduce the two segmentations and compare validation counts."""
from corpus import corpus, HERE, read, write
from discover import search
from validate import masked,reveal
def main():
    summary=[]
    for join in (False,True):
        docs=corpus(True,join)
        before={k:v[:12] for k,v in docs.items()}
        tails={k:tuple(t.norm for t in v[12:]) for k,v in docs.items()}
        del docs
        selected=search(tails)
        reversed_pairs=search(tails,True)
        masked(before)
        reveal(before)
        for r in read(HERE/"blind_counts.tsv"):
            if r["manuscripts"]!="all":continue
            u=next((z for z in read(HERE/"open_counts.tsv") if list(z.values())[:3]==list(r.values())[:3]),None)
            summary.append([int(join),len(tails),len(selected),len(reversed_pairs),*list(r.values())[:2],
                            *list(r.values())[3:],*(list(u.values())[4:] if u else [0]*9)])
    write("sensitivity.tsv","join eligible selected reversed test group pairs positions passing_pairs passing same_norm same_reading line_shift match_shift abbr_shift abbr_same_reading initial_delta delta_missing missing",summary)
if __name__=="__main__":main()
