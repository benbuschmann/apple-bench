#!/usr/bin/env python3
"""pcc_ab: compare a batched PCC run (pcc-batcher) with the unbatched run of the same task, question by question.

  uv run bench/pcc_ab.py <task>        e.g. gpqa_diamond, mmlu_pro, math500

Uses the newest results/inspect/*_pcc_<task>/ and *_pccbatch_<task>/ logs. Reports accuracy on the questions both runs
answered, agreement, answer length, and PCC requests used (from the batch ledger).
"""
import datetime, glob, json, os, sys
from inspect_ai.log import read_eval_log, read_eval_log_sample_summaries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def newest(pattern):
    files = [f for d in glob.glob(os.path.join(ROOT, "results", "inspect", pattern)) for f in glob.glob(d + "/*.eval")]
    return max(files, key=os.path.getmtime) if files else None


def samples(path):
    out = {}
    full = read_eval_log(path).samples or []
    if not full:  # run still in progress: completed samples live in Inspect's buffer, read via summaries
        for s in read_eval_log_sample_summaries(path):
            if s.error or not s.scores:
                continue
            v = list(s.scores.values())[0]
            out[(s.id, s.epoch)] = (v.value, v.answer, 0)
        return out
    for s in full:
        if s.error or not s.scores:
            continue
        v = list(s.scores.values())[0]
        out[(s.id, s.epoch)] = (v.value, v.answer, len(s.output.completion or ""))
    return out


def main():
    task = sys.argv[1]
    a_path, b_path = newest(f"*_pcc_{task}"), newest(f"*_pccbatch_{task}")
    if not a_path or not b_path:
        sys.exit(f"need both runs: unbatched={a_path} batched={b_path}")
    a, b = samples(a_path), samples(b_path)
    both = sorted(set(a) & set(b), key=str)
    ok = lambda v: v in ("C", 1, 1.0, True)
    n = len(both)
    if not n:
        sys.exit("no overlapping questions yet")
    acc_a = sum(ok(a[k][0]) for k in both) / n
    acc_b = sum(ok(b[k][0]) for k in both) / n
    agree = sum(a[k][1] == b[k][1] for k in both) / n
    flips = {"unbatched only": sum(ok(a[k][0]) and not ok(b[k][0]) for k in both),
             "batched only": sum(ok(b[k][0]) and not ok(a[k][0]) for k in both)}
    med = lambda xs: sorted(xs)[len(xs) // 2]
    ledger = os.path.join(ROOT, "results", "pcc-batches.jsonl")
    since = datetime.datetime.strptime(os.path.basename(os.path.dirname(b_path))[:15], "%Y%m%d-%H%M%S").timestamp()
    reqs = 0
    if os.path.exists(ledger):
        for line in open(ledger):
            r = json.loads(line)
            if datetime.datetime.fromisoformat(r["at"]).timestamp() >= since and r.get("http") == 200:
                reqs += 1
    print(f"{task}: {n} questions answered by both runs")
    print(f"  accuracy   unbatched {100*acc_a:.1f}   batched {100*acc_b:.1f}   (diff {100*(acc_b-acc_a):+.1f})")
    print(f"  same answer {100*agree:.1f}%   correct in only one run: {flips}")
    print(f"  median reply chars   unbatched {med([a[k][2] for k in both])}   batched {med([b[k][2] for k in both])}")
    print(f"  batched run: {len(b)} answered with ~{reqs} PCC requests (unbatched: 1 request per question)")


if __name__ == "__main__":
    main()
