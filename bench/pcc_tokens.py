#!/usr/bin/env python3
"""pcc_tokens: PCC usage ledger + archive from fm-proxy's audit log (every request/response pair through :1977).

  uv run bench/pcc_tokens.py            # totals and per-day table: requests by HTTP code, input/cached/output/reasoning tokens
  uv run bench/pcc_tokens.py --archive  # also copy every PCC record into results/pcc-archive/pcc-<date>.jsonl (append-only,
                                        # de-duplicated by timestamp), so the PCC data survives audit-log rotation/cleanup

Usage comes from the response's `usage` block (non-streamed, or the final SSE chunk when streamed). Replies cut by
fm-proxy at max_tokens carry an estimated completion count ("estimated": true); those are counted and flagged.
Batched requests (pcc-batcher) are single PCC requests and count once here; results/pcc-batches.jsonl maps them to
questions.
"""
import collections, datetime, glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT = os.path.join(ROOT, "results", "fm-audit.jsonl")
ARCH = os.path.join(ROOT, "results", "pcc-archive")


def usage_of(resp):
    if isinstance(resp, dict):
        return resp.get("usage") or {}
    if not isinstance(resp, str):
        return {}
    try:
        return json.loads(resp).get("usage") or {}
    except Exception:
        pass
    u = {}
    for line in resp.splitlines():  # SSE: keep the last usage seen
        if line.startswith("data: {"):
            try:
                u = json.loads(line[6:]).get("usage") or u
            except Exception:
                pass
    return u


def records():
    with open(AUDIT) as f:
        for line in f:
            if '"pcc"' not in line:
                continue
            try:
                r = json.loads(line)
            except Exception:
                continue
            if isinstance(r.get("request"), dict) and r["request"].get("model") == "pcc":
                yield r


def main():
    days = collections.defaultdict(lambda: collections.Counter())
    tot = collections.Counter()
    archive = "--archive" in sys.argv
    seen, out_files = {}, {}
    if archive:
        os.makedirs(ARCH, exist_ok=True)
        for p in glob.glob(os.path.join(ARCH, "pcc-*.jsonl")):
            seen[p] = {json.loads(l)["ts"] for l in open(p) if l.strip()}
    added = 0
    for r in records():
        day = datetime.datetime.fromtimestamp(r["ts"]).date().isoformat()
        u = usage_of(r.get("response"))
        c = collections.Counter()
        c["requests"] += 1
        c[f"http_{r.get('status')}"] += 1
        if r.get("guardrail"):
            c["guardrail"] += 1
        c["input"] += u.get("prompt_tokens") or 0
        c["cached"] += (u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        c["output"] += u.get("completion_tokens") or 0
        c["reasoning"] += (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
        if u.get("estimated"):
            c["estimated_output"] += u.get("completion_tokens") or 0
        days[day].update(c); tot.update(c)
        if archive:
            p = os.path.join(ARCH, f"pcc-{day}.jsonl")
            s = seen.setdefault(p, set())
            if r["ts"] not in s:
                out_files.setdefault(p, open(p, "a")).write(json.dumps(r) + "\n"); s.add(r["ts"]); added += 1
    for f in out_files.values():
        f.close()
    cols = ["requests", "http_200", "http_429", "guardrail", "input", "cached", "output", "reasoning"]
    print(f"{'day':12}" + "".join(f"{c:>11}" for c in cols))
    for d in sorted(days):
        print(f"{d:12}" + "".join(f"{days[d][c]:>11,}" for c in cols))
    print(f"{'TOTAL':12}" + "".join(f"{tot[c]:>11,}" for c in cols))
    print(f"input+output tokens: {tot['input'] + tot['output']:,}  (output incl. {tot['estimated_output']:,} estimated at max_tokens cuts)")
    if archive:
        print(f"archive: {added} new records -> {ARCH}")


if __name__ == "__main__":
    main()
