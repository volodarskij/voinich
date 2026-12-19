"""Aggregate held-out predictions, never count replicas as new observations."""
import json
import torch
from experiment import evaluate
from collections import defaultdict
from statistics import mean
import csv


def credit(margin):
    return float(margin > 0) + .5 * (margin == 0)


def summarize(fits, path):
    groups = defaultdict(list)
    for result in fits:
        for task in ('main', 'eo'):
            for q, p, k, model, base in result[task]:
                groups[result['source'], task, q, p, k].append((model, base))
    totals = defaultdict(list)
    with path.open('w', encoding='utf-8', newline='') as f:
        out = csv.writer(f)
        out.writerow(('source', 'task', 'quire', 'page', 'id', 'margin', 'base_margin', 'runs'))
        for (src, task, q, p, k), vals in groups.items():
            val = mean(v[0] for v in vals)
            base = vals[0][1]
            assert all(v[1] == base for v in vals)
            out.writerow((src, task, q, p, k, round(val,7), base, len(vals)))
            totals[src, task].append((q, credit(val), credit(base)))
    table = []
    for (src, task), vals in totals.items():
        score = mean(r[1] for r in vals)
        base = mean(r[2] for r in vals)
        qs = sorted({r[0] for r in vals})
        wins = sum(sum(x-y for k,x,y in vals if k == q) > 0 for q in qs)
        table.append(dict(corpus=src, task=task, n=len(vals), correct=sum(x for _,x,y in vals),
                          accuracy=round(100*score,2), baseline=round(100*base,2),
                          delta_pp=round(100*(score-base),2), better_quires=wins, quires=len(qs)))
    return sorted(table, key=lambda x: (x['task'] != 'main', x['corpus']))


def run_grid(corpora, pairs_by_source, output, folds, seeds, epochs, device, save_models):
    output.mkdir(exist_ok=True, parents=True)
    jobs = [(s, f, seed) for seed in seeds for f in folds for s in corpora]
    fits = []
    for n, (s, held, seed) in enumerate(jobs, 1):
        key = f'{s}-{held}-{seed}-{epochs}'
        file = output / (key+'.json')
        weights = output / (key+'.pt')
        if file.exists() and (not save_models or weights.exists()):
            result = json.loads(file.read_text())
            action = 'из кэша'
        else:
            net, result = evaluate(corpora[s], pairs_by_source.get(s, []),
                                   held, epochs, seed, device)
            result.update(source=s, torch=str(torch.__version__), device=str(device),
                          hardware=torch.cuda.get_device_name(0) if device=='cuda' else 'CPU')
            if save_models:
                torch.save(net.state_dict(), weights)
            tmp = file.with_suffix('.tmp')
            tmp.write_text(json.dumps(result), encoding='utf8')
            tmp.replace(file)
            del net
            action = f"{result['seconds']} c"
        fits.append(result)
        acc = mean(credit(r[3]) for r in result['main'])
        base = mean(credit(r[4]) for r in result['main'])
        print(f'{n:2d}/{len(jobs)}  {key:24s}  {acc:6.1%}    {base:6.1%}    {action}', flush=True)
    table = summarize(fits, output/'predictions.csv')
    (output/'summary.json').write_text(json.dumps(table, indent=2))
    return table
