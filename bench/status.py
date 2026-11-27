#!/usr/bin/env python3
"""One-screen status of every apple-bench Inspect run since SINCE (default: today 00:00).

    uv run bench/status.py [SINCE=YYYYMMDD-HHMM]

Prints, per results/inspect/<stamp>_<model>_<task> dir: status, samples done/total, headline metrics when
finished, a live score for running PCC/XSTest runs, plus PCC request counts (throttle lane :1992),
M1 tunnel health and the on-device service memory (TGOnDeviceInferenceProviderService).
"""
import datetime, glob, os, subprocess, sys, urllib.request

from inspect_ai.log import read_eval_log, read_eval_log_sample_summaries

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEYS = ("accuracy", "stderr", "prompt_strict_acc", "prompt_strict_stderr", "refusal_rate")


def main():
    since = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().strftime("%Y%m%d") + "-0000"
    print(datetime.datetime.now().strftime("%a %H:%M"))
    for d in sorted(glob.glob(f"{ROOT}/results/inspect/2*_*_*")):
        name = os.path.basename(d)
        logs = sorted(glob.glob(d + "/*.eval"), key=os.path.getmtime)
        if not logs:
            continue
        h = read_eval_log(logs[-1], header_only=True)
        if name[:13] < since and h.status == "success":
            continue
        n = len(read_eval_log_sample_summaries(logs[-1]))
        ep = h.eval.config.epochs or 1
        tot = h.eval.dataset.samples * ep
        if h.eval.config.limit:
            tot = min(tot, int(h.eval.config.limit) * ep)
        ms = ""
        if h.status == "success" and h.results:
            ms = {k: round(v.value, 4) for s in h.results.scores for k, v in s.metrics.items() if k in KEYS}
        elif "xstest" in name:
            v = [next(iter(s.scores.values())).value for s in read_eval_log_sample_summaries(logs[-1]) if s.scores]
            ms = f"live C/P/I {v.count('C')}/{v.count('P')}/{v.count('I')}"
        print(f"{name:<42} {h.status:<8} {n}/{tot} {ms}")
    tl = os.path.expanduser("~/.local/state/apple-bench/throttle-proxy-1992.log")
    if os.path.exists(tl):
        codes = [l.split()[3] for l in open(tl) if " POST " in l]
        print("PCC lane :1992 requests by HTTP code:", {c: codes.count(c) for c in set(codes)})
    # PCC token ledger (all requests through fm-proxy) + archive refresh; last line of bench/pcc_tokens.py output
    pt = subprocess.run(["uv", "run", os.path.join(os.path.dirname(os.path.abspath(__file__)), "pcc_tokens.py"), "--archive"],
                        capture_output=True, text=True).stdout.strip().splitlines()
    if pt:
        print("PCC tokens:", " ".join(next((l for l in pt if l.startswith("TOTAL")), "").split()[1:]), "|", pt[-2] if len(pt) > 1 else "")
    try:
        print("tunnel :1988", "up" if b"models" in urllib.request.urlopen("http://127.0.0.1:1988/health", timeout=5).read() else "?")
    except Exception as e:
        print("tunnel :1988 DOWN", e)
    pids = subprocess.run(["pgrep", "-f", "TGOnDeviceInferenceProviderService"], capture_output=True, text=True).stdout.split()
    mem = [subprocess.run(["top", "-l", "1", "-pid", p, "-stats", "mem"], capture_output=True, text=True).stdout.split()[-1]
           for p in pids]
    print("on-device service memory:", mem)


if __name__ == "__main__":
    main()
