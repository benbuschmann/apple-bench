#!/usr/bin/env python3
"""pcc_next_probe: seconds until the PCC quota should reopen, assuming a rolling 24 h limit on requests.

  uv run bench/pcc_next_probe.py [--limit 140] [--window-h 24] [--explain]

Model (2026-11-16, DECISIONS D-026): PCC allows ~LIMIT requests in any WINDOW_H-hour span. Counted: every PCC request
fm-proxy logged with a status other than 429 (successes, guardrail blocks, 500s), plus upstream timeouts that only
pcc-batcher's ledger saw (http 504/599; PCC probably still did the work). When the count in the last WINDOW_H hours is
at or over LIMIT, the quota reopens once the oldest counted requests age out. Prints a wait in seconds, clamped to
[MIN, MAX] (default 10 min .. 2 h); when the model says it should already be open but PCC still answered 429, prints
the fallback (30 min).
"""
import argparse, datetime, json, os, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument("--limit", type=int, default=140)
ap.add_argument("--window-h", type=float, default=24)
ap.add_argument("--min", type=int, default=600)
ap.add_argument("--max", type=int, default=7200)
ap.add_argument("--fallback", type=int, default=1800)
ap.add_argument("--explain", action="store_true")
args = ap.parse_args()

now = time.time()
since = now - args.window_h * 3600
ts = []
with open(os.path.join(ROOT, "results", "fm-audit.jsonl")) as f:
    for line in f:
        if '"pcc"' not in line:
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if isinstance(r.get("request"), dict) and r["request"].get("model") == "pcc" and r.get("status") != 429 \
                and r["ts"] >= since - 2 * 3600:
            ts.append(r["ts"])
led = os.path.join(ROOT, "results", "pcc-batches.jsonl")
if os.path.exists(led):
    for line in open(led):
        r = json.loads(line)
        if r.get("http") in (504, 599):
            t = datetime.datetime.fromisoformat(r["at"]).timestamp() - (r.get("latency_s") or 0)
            ts.append(t)
ts = sorted(t for t in ts if t >= since)
n = len(ts)
if n >= args.limit:
    reopen = ts[n - args.limit] + args.window_h * 3600 + 60
    wait, why = reopen - now, f"{n} counted requests in the last {args.window_h:g} h; reopens ~{datetime.datetime.fromtimestamp(reopen):%m-%d %H:%M}"
else:
    wait, why = args.fallback, f"only {n} counted in the last {args.window_h:g} h but still blocked: model off, fallback"
wait = int(min(max(wait, args.min), args.max))
if args.explain:
    print(why)
print(wait)
