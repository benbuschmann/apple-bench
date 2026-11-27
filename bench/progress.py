#!/usr/bin/env python3
"""Progress of the `core` suite per model: per-task %, overall %, rough ETA.

    uv run bench/progress.py system core

Per-task completion comes from Inspect's in-progress .eval logs (sample summaries). Overall % and the ETA
weight each sample by its expected output length (EST_TOKENS), so a GPQA sample counts for more than a BFCL
one. Speed is the median output tok/s over the last 20 minutes from the serving machine's fm-proxy audit log
(guardrail refusals excluded). ETAs are rough: they assume that speed holds and EST_TOKENS is about right.
"""
import datetime, glob, json, os, re, subprocess, sys

from inspect_ai.log import read_eval_log, read_eval_log_sample_summaries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (task dir suffix, total samples incl. epochs/limits, est. output tokens per sample) — matches bench/inspect-run core
SUITES = {
    "core": [("ifeval", 541, 250), ("gsm8k", 1319, 250), ("bfcl", 4981, 120), ("gpqa_diamond", 198 * 4, 800),
             ("mmlu_pro", 1000, 600), ("math", 500, 700), ("mgsm", 2750, 300)],
    # tweet suite (all x3 epochs); ifeval is the single-epoch run that preceded it
    "tweet": [("ifeval", 541, 250), ("xstest_gh", 450, 150), ("gpqa_diamond", 198 * 3, 800),
              ("gsm8k", 300 * 3, 250), ("mmlu_pro", 300 * 3, 600)],
}
SUITE = SUITES[os.environ.get("SUITE", "tweet")]
OVERHEAD_S = 1.5  # per-sample prefill + request overhead


def fmt(sec):
    if sec is None:
        return "?"
    h, m = divmod(int(sec) // 60, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m"


AUDIT = {"system": f"{ROOT}/results/fm-audit.jsonl", "core": None}  # core: fetched from the M1 Max over ssh
M1 = os.environ.get("APPLE_CORE_SSH", "")


def recent_tok_s(model, minutes=20):
    """Median output tok/s per request over the last `minutes`, from the serving machine's fm-proxy audit."""
    path = AUDIT.get(model)
    if model == "core":
        path = os.path.expanduser("~/.local/state/apple-bench/m1-audit.jsonl")
        subprocess.run(["scp", "-q", "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes", "-i",
                        os.path.expanduser("~/.ssh/id_ed25519"), f"{M1}:apple-bench/results/fm-audit.jsonl", path],
                       capture_output=True, timeout=60)
    if not path or not os.path.exists(path):
        return None
    cutoff = datetime.datetime.now().timestamp() - minutes * 60
    v = []
    with open(path) as f:
        for l in f:
            r = json.loads(l)
            if r["ts"] < cutoff or r.get("status") != 200 or r.get("guardrail"):
                continue
            m = re.findall(r'"completion_tokens":\s*(\d+)', r.get("response", ""))
            if m and int(m[-1]) >= 40 and r.get("latency_s"):
                v.append(int(m[-1]) / r["latency_s"])
    v.sort()
    return v[len(v) // 2] if v else None


def model_progress(model, since):
    rows, cur_rate = [], None
    for task, total, est in SUITE:
        dirs = sorted(d for d in glob.glob(f"{ROOT}/results/inspect/*_{model}_{task}")
                      if os.path.basename(d)[:13] >= since)
        # a resumed run (eval-retry) logs next to the original; count only the newest log in each dir
        done, status, rate = 0, "pending", None
        for d in dirs:  # xstest runs twice (safe, unsafe): add up every run of the task since the suite start
            logs = sorted(glob.glob(d + "/*.eval"))
            if not logs:
                continue
            h = read_eval_log(logs[-1], header_only=True)
            n = len(read_eval_log_sample_summaries(logs[-1]))
            if h.status == "success":
                n = h.eval.dataset.samples * (h.eval.config.epochs or 1) if not h.eval.config.limit else n
            done += n
            status = h.status if status in ("pending", "success") else status
        rows.append([task, min(done, total), total, est, status, rate])
    # seconds per output token: recent measured tok/s from the audit log (fallback: 40 tok/s)
    tps = recent_tok_s(model) or 40.0
    spt = 1 / tps
    work_total = work_done = remaining = 0.0
    lines = []
    for task, done, total, est, status, rate in rows:
        per = est * spt + OVERHEAD_S
        w = total * (est * spt + OVERHEAD_S)
        work_total += w
        work_done += w * done / total
        remaining += (total - done) * per
        lines.append(f"  {task:<13}{100 * done / total:5.1f}%  ({done}/{total}) {status}")
    return lines, 100 * work_done / work_total, remaining, tps


def main():
    models = sys.argv[1:] or ["system", "core", "qwen27b"]
    since = os.environ.get("SUITE_SINCE", "20261109-1154")  # results dir timestamp prefix of the suite start
    now = datetime.datetime.now()
    for m in models:
        lines, pct, rem, tps = model_progress(m, since)
        eta = (now + datetime.timedelta(seconds=rem)).strftime("%a %H:%M")
        print(f"{m}: overall {pct:.1f}% · ~{fmt(rem)} left (ETA {eta}) · {tps:.0f} tok/s recent")
        print("\n".join(lines))


if __name__ == "__main__":
    main()
