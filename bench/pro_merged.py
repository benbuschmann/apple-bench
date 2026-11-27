"""Merged Cloud Pro scores from the per-Mac runs (pro272 = 27.2.1, pro273 = 27.3), 2026-11-21.
Both Macs ran the same samples. A sample with an empty reply (refused or cut off while the run hit its limit) is
an error, not a wrong answer. Pooled score = all scored attempts from both Macs; 'either' uses one answer per sample
(27.3's, or 27.2.1's where 27.3 had none). Usage: uv run python bench/pro_merged.py [task ...]"""
import glob, os, sys
from inspect_ai.log import read_eval_log

def load(tag, task):
    d = sorted(glob.glob(f"results/inspect/*_{tag}batch_{task}"))[-1]
    f = max(glob.glob(d + "/*.eval"), key=os.path.getmtime)
    out = {}
    for s in read_eval_log(f).samples:
        if not s.scores:
            continue
        v = list(s.scores.values())[0].value
        empty = not (s.output and s.output.completion.strip())
        out[s.id] = None if empty else v in ("C", 1, 1.0, True)
    return out

for task in sys.argv[1:] or ["mmlu_pro", "humaneval"]:
    a, b = load("pro272", task), load("pro273", task)
    ids = sorted(set(a) | set(b), key=str)
    row = {}
    for tag, r in (("27.2.1", a), ("27.3", b)):
        ok = [v for v in r.values() if v is not None]
        row[tag] = f"{sum(ok)}/{len(ok)} = {100*sum(ok)/len(ok):.1f}% ({len(r)-len(ok)} errors)"
    pooled = [v for r in (a, b) for v in r.values() if v is not None]
    either = [b.get(i) if b.get(i) is not None else a.get(i) for i in ids]
    either = [v for v in either if v is not None]
    print(f"{task}: 27.2.1 {row['27.2.1']} | 27.3 {row['27.3']} | pooled {100*sum(pooled)/len(pooled):.1f}% of {len(pooled)} | "
          f"one answer per sample {sum(either)}/{len(either)} = {100*sum(either)/len(either):.1f}%")
