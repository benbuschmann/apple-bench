#!/usr/bin/env python3
"""Replay the exact prompts from Dittmar et al., "Unlocking Apple's Private Cloud Compute" (WiSec 2026,
arXiv 2605.24239, code: github.com/mowisec/private-cloud-compute) against today's Apple models.

Their run hit the 2025 PCC server model (instruct_server_v1) Jan-Mar 2026. Because we send the identical
prompt text and score with their identical extractor, any accuracy difference on the same questions is
attributable to the model/checkpoint (plus sampling noise), not to prompt or parser drift. We report
both raw accuracy and a paired comparison (both right / only paper right / only us right / both wrong).

Data: bench/data/pcc-paper-2026-results.jsonl.gz (their `benchmark` table rows, 0-shot CoT, MMLU & MMLU-Pro).

Usage:
  bench/replay_pcc_paper.py --model system --bench MMLU-Pro --n 140 [--concurrency 1] [--seed 0]
"""
import argparse, collections, concurrent.futures as cf, datetime, gzip, json, math, os, random, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "bench/data/pcc-paper-2026-results.jsonl.gz")
PAPER_FULL = {"MMLU-Pro": 56.5, "MMLU": 77.2}  # as reported in the paper (0-shot CoT)


def extract_response_choice(response):
    """Verbatim logic of BenchmarkProvider.extract_response_choice from the paper's repo."""
    try:
        answer_line = response.strip().split("\n")[-1]
        m = re.search(r"(?:answer\s*(?:is|:)\s*)([A-Z])\b", answer_line, re.IGNORECASE)
        if not m and len(answer_line.strip()) == 1:
            m = re.match(r"^([A-Z])\b", answer_line.strip())
        return m.group(1).upper() if m else None
    except Exception:
        return None


def call(base, model, prompt, max_tokens, retries=3):
    body = {"model": model, "stream": False, "messages": [{"role": "user", "content": prompt}]}
    if max_tokens:
        body["max_tokens"] = max_tokens
    last = None
    for attempt in range(retries):
        t0 = time.time()
        try:
            req = urllib.request.Request(base + "/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            d = json.load(urllib.request.urlopen(req, timeout=600))
            return {"text": d["choices"][0]["message"].get("content") or "",
                    "finish_reason": d["choices"][0].get("finish_reason"), "usage": d.get("usage"),
                    "latency_s": round(time.time() - t0, 3), "error": None}
        except urllib.error.HTTPError as e:
            last = e.read().decode("utf-8", "replace")
            # Guardrail / context errors are deterministic outcomes, not transient: record, don't retry.
            if "guardrail" in last or "context size" in last:
                break
        except Exception as e:
            last = repr(e)
        time.sleep(2 * (attempt + 1))
    return {"text": None, "finish_reason": None, "usage": None, "latency_s": None, "error": last}


def stratified_sample(rows, n, seed):
    by_cat = collections.defaultdict(list)
    for r in rows:
        by_cat[r["category"]].append(r)
    rng = random.Random(seed)
    cats = sorted(by_cat)
    per = max(1, n // len(cats))
    out = []
    for c in cats:
        pool = sorted(by_cat[c], key=lambda r: str(r["dataset_id"]))
        out += rng.sample(pool, min(per, len(pool)))
    return out


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=["system", "pcc"])
    ap.add_argument("--bench", default="MMLU-Pro", choices=["MMLU-Pro", "MMLU"])
    ap.add_argument("--n", type=int, default=140, help="total questions, stratified evenly over categories")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--concurrency", type=int, default=1)
    ap.add_argument("--max-tokens", type=int, default=0, help="0 = server default (paper used defaults)")
    ap.add_argument("--base", default=os.environ.get("APPLE_BASE_URL", "http://127.0.0.1:1977/v1"))
    ap.add_argument("--tag", default="")
    ap.add_argument("--resume", default=None, help="earlier run dir: reuse its answered samples, re-ask only errored/missing ones")
    a = ap.parse_args()

    rows = [json.loads(l) for l in gzip.open(DATA, "rt")]
    rows = [r for r in rows if r["benchmark"] == a.bench]
    sample = stratified_sample(rows, a.n, a.seed)
    # Submit round-robin across categories, so a run cut short by the PCC quota is still a balanced sample.
    by = collections.defaultdict(list)
    for r in sample:
        by[r["category"]].append(r)
    sample = [lst[i] for i in range(max(len(v) for v in by.values())) for lst in by.values() if i < len(lst)]

    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    outdir = os.path.join(ROOT, "results", f"{stamp}_{a.model}_{a.bench.lower()}-replay_n{len(sample)}_s{a.seed}{('_' + a.tag) if a.tag else ''}")
    os.makedirs(outdir)
    fp = subprocess.run([os.path.join(ROOT, "bin/fm-server"), "fingerprint"], capture_output=True, text=True).stdout
    open(os.path.join(outdir, "fingerprint.json"), "w").write(fp)
    json.dump(vars(a) | {"n_actual": len(sample), "data": DATA, "started": stamp}, open(os.path.join(outdir, "config.json"), "w"), indent=2)

    results = []
    done = {}
    if a.resume:
        for l in open(os.path.join(a.resume, "samples.jsonl")):
            x = json.loads(l)
            if x.get("error") is None:
                done[str(x["dataset_id"])] = x
    with open(os.path.join(outdir, "samples.jsonl"), "w") as f, cf.ThreadPoolExecutor(a.concurrency) as ex:
        for r in sample:
            if str(r["dataset_id"]) in done:
                rec = done[str(r["dataset_id"])] | {"resumed_from": a.resume}
                results.append(rec); f.write(json.dumps(rec) + "\n")
        print(f"resumed {len(results)} answered samples from {a.resume}", file=sys.stderr)
        futs = {ex.submit(call, a.base, a.model, r["prompt"], a.max_tokens): r for r in sample if str(r["dataset_id"]) not in done}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            r, res = futs[fut], fut.result()
            letter = extract_response_choice(res["text"]) if res["text"] else None
            idx = ord(letter) - 65 if letter else None
            n_choices = r["prompt"].count("\n") and len(re.findall(r"^[A-Z]\) ", r["prompt"], re.M))
            ok = None if idx is None or not (0 <= idx < n_choices) else int(idx == r["correct_choice"])
            rec = {"dataset_id": r["dataset_id"], "category": r["category"], "correct_choice": r["correct_choice"],
                   "predicted_choice": idx, "is_correct": ok, "paper_is_correct": r["is_correct"],
                   "paper_predicted_choice": r["predicted_choice"], **res}
            results.append(rec)
            f.write(json.dumps(rec) + "\n"); f.flush()
            acc = sum(x["is_correct"] == 1 for x in results) / len(results)
            print(f"[{i}/{len(sample)}] acc so far {100*acc:.1f}%  err={sum(x['error'] is not None for x in results)}", file=sys.stderr, flush=True)

    n = len(results)
    k = sum(x["is_correct"] == 1 for x in results)
    pk = sum(x["paper_is_correct"] == 1 for x in results)
    pair = collections.Counter((x["paper_is_correct"] == 1, x["is_correct"] == 1) for x in results)
    b, c = pair[(True, False)], pair[(False, True)]
    # Exact two-sided McNemar (binomial) test on discordant pairs.
    nd = b + c
    p_mc = min(1.0, 2 * sum(math.comb(nd, i) for i in range(0, min(b, c) + 1)) / 2 ** nd) if nd else 1.0
    by_cat = collections.defaultdict(lambda: [0, 0, 0])
    for x in results:
        by_cat[x["category"]][0] += 1
        by_cat[x["category"]][1] += x["is_correct"] == 1
        by_cat[x["category"]][2] += x["paper_is_correct"] == 1
    summary = {
        "model": a.model, "bench": a.bench, "n": n,
        "accuracy": round(100 * k / n, 2), "accuracy_95ci": wilson(k, n),
        "unparsed": sum(x["is_correct"] is None and x["error"] is None for x in results),
        "errors": sum(x["error"] is not None for x in results),
        "error_kinds": collections.Counter((x["error"] or "")[:80] for x in results if x["error"]).most_common(5),
        "truncated": sum(x["finish_reason"] == "length" for x in results),
        "paper_2025_pcc_on_same_questions": round(100 * pk / n, 2),
        "paper_2025_pcc_full_dataset_reported": PAPER_FULL[a.bench],
        "paired": {"both_right": pair[(True, True)], "only_paper_right": b, "only_ours_right": c,
                   "both_wrong": pair[(False, False)], "mcnemar_exact_p": round(p_mc, 4)},
        "by_category": {cat: {"n": v[0], "ours": round(100 * v[1] / v[0], 1), "paper": round(100 * v[2] / v[0], 1)}
                        for cat, v in sorted(by_cat.items())},
        "median_latency_s": sorted(x["latency_s"] for x in results if x["latency_s"])[len(results) // 2] if results else None,
        "outdir": outdir,
    }
    json.dump(summary, open(os.path.join(outdir, "summary.json"), "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
