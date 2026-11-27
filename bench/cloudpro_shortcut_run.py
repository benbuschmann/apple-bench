#!/usr/bin/env python3
"""cloudpro_shortcut_run.py: benchmark AFM Cloud Pro through a Shortcuts "Use Model" action (stdlib, Python 3.9+).

fm can only reach `system` and `pcc` (Cloud). Cloud Pro is only exposed in Shortcuts, so this runs each question via
`shortcuts run "<shortcut>" -i q.txt -o a.txt` on the Mac being measured. The shortcut must be: Use [Cloud Pro] model
(prompt = Shortcut Input) -> Stop and output Response.

While it runs, `log stream` records two things to <out>/syslog.ndjson:
  - com.apple.FoundationModels/Instrument RSP lines: model assets, use case and token counts (input/output/thought/cached);
  - com.apple.privatecloudcompute lines, incl. "usage cachedTokensCount=N" (the stock of prepaid PCC request passes).
Each question is one JSON line in <out>/results.jsonl with everything we can get. Resumable (skips finished ids).
Stops at the first daily-limit message (the count is a finding), or after 3 consecutive other errors.

  python3 cloudpro_shortcut_run.py --prompts mmlu_pro_pinned300_prompts.json --out results/cloudpro-mmlu_pro
"""
import argparse, hashlib, json, os, random, re, socket, subprocess, sys, tempfile, time

ap = argparse.ArgumentParser()
ap.add_argument("--prompts", required=True, help="JSON list of {id, target, messages:[{role,content}], category}")
ap.add_argument("--out", required=True)
ap.add_argument("--shortcut", default="pcc cloud pro")
ap.add_argument("--gap", type=float, default=15.0)
ap.add_argument("--gap-max", type=float, default=72.0)
ap.add_argument("--timeout", type=float, default=900.0)
ap.add_argument("--limit", type=int, default=0, help="stop after this many new questions (0 = all)")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
RES = os.path.join(args.out, "results.jsonl")
SYSLOG = os.path.join(args.out, "syslog.ndjson")


def sh(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


ORIGIN = {"host": sh("scutil", "--get", "LocalHostName") or socket.gethostname(), "hw_model": sh("sysctl", "-n", "hw.model"),
          "os_version": sh("sw_vers", "-productVersion"), "os_build": sh("sw_vers", "-buildVersion")}
ANS = re.compile(r"(?i)ANSWER\s*:\s*\$?\(?\s*([A-J])\b")
LIMIT_WORDS = re.compile(r"(?i)(daily limit|reached .*limit|quota|usage limit)")


def extract(text):
    m = ANS.findall(text or "")
    return m[-1].upper() if m else ""


def syslog_since(t0, t1):
    """Return (rsp_data, pass_counts) from syslog.ndjson entries between t0 and t1 (unix seconds)."""
    rsp, passes, other = None, [], []
    try:
        with open(SYSLOG) as f:
            for line in f:
                try:
                    e = json.loads(line)
                except Exception:
                    continue
                ts = e.get("timestamp", "")
                try:
                    t = time.mktime(time.strptime(ts[:19], "%Y-%m-%d %H:%M:%S")) + float("0." + ts[20:26]) if len(ts) > 20 else 0
                except Exception:
                    t = 0
                if not (t0 - 1 <= t <= t1 + 3):
                    continue
                msg = e.get("eventMessage", "")
                if "RSP," in msg and "response_complete" in msg:
                    try:
                        rsp = json.loads(msg.split("::", 1)[1]).get("data")
                    except Exception:
                        pass
                m = re.search(r"cachedTokensCount=(\d+)", msg)
                if m:
                    passes.append(int(m.group(1)))
                if any(k in msg for k in ("RateLimiter", "rate limit", "meteredQuotaEnabled", "MeteredQuota", "Current PCC usage")):
                    other.append(msg[:200])
    except FileNotFoundError:
        pass
    return rsp, passes, sorted(set(other))[:6]


prompts = json.load(open(args.prompts))
done = set()
if os.path.exists(RES):
    for line in open(RES):
        try:
            r = json.loads(line)
            if r.get("status") == "ok":
                done.add(str(r["id"]))
        except Exception:
            pass

pred = ('(subsystem == "com.apple.FoundationModels" AND category == "Instrument") OR '
        'subsystem == "com.apple.privatecloudcompute" OR (subsystem == "com.apple.shortcuts" AND eventMessage CONTAINS "PCC")')
logp = subprocess.Popen(["/usr/bin/log", "stream", "--style", "ndjson", "--level", "info", "--predicate", pred],
                        stdout=open(SYSLOG, "a"), stderr=subprocess.DEVNULL)
time.sleep(2)
print(f"start {time.strftime('%F %T')} {ORIGIN} shortcut={args.shortcut!r} todo={len(prompts) - len(done)}", flush=True)
n_new, errs = 0, 0
try:
    for p in prompts:
        pid = str(p["id"])
        if pid in done:
            continue
        text = "\n\n".join(m["content"] for m in p["messages"])
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as qf:
            qf.write(text)
        afile = qf.name[:-4] + "-answer.txt"
        t0 = time.time()
        try:
            cp = subprocess.run(["shortcuts", "run", args.shortcut, "-i", qf.name, "-o", afile],
                                capture_output=True, text=True, timeout=args.timeout)
            code, err = cp.returncode, (cp.stderr or cp.stdout).strip()
        except subprocess.TimeoutExpired:
            code, err = -1, "timeout"
        t1 = time.time()
        reply = open(afile).read() if os.path.exists(afile) else ""
        for fpath in (qf.name, afile):
            try:
                os.remove(fpath)
            except OSError:
                pass
        time.sleep(3)
        rsp, passes, other = syslog_since(t0, t1)
        letter = extract(reply)
        status = "ok" if code == 0 and reply.strip() else ("limit" if LIMIT_WORDS.search(err) else "error")
        rec = {"id": pid, "category": p.get("category"), "target": p.get("target"), "answer": letter,
               "correct": bool(letter) and letter == p.get("target"), "status": status, "exit_code": code, "error": err[:500],
               "reply": reply, "reply_chars": len(reply), "prompt_sha1": hashlib.sha1(text.encode()).hexdigest(),
               "prompt_chars": len(text), "start": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
               "unix_start": round(t0, 3), "latency_s": round(t1 - t0, 3), "rsp": rsp, "pcc_passes_seen": passes,
               "pcc_log_notes": other, "shortcut": args.shortcut, **ORIGIN}
        with open(RES, "a") as f:
            f.write(json.dumps(rec) + "\n")
        n_new += 1
        tc = (rsp or {})
        print(f"{time.strftime('%T')} n={n_new} id={pid} {status} ans={letter or '-'} tgt={p.get('target')} "
              f"{rec['latency_s']}s out={tc.get('generatedTokenCount')} think={tc.get('thoughtTokenCount')} passes={passes}",
              flush=True)
        if status == "limit":
            print(f"LIMIT after {n_new} new questions: {err[:200]}", flush=True)
            break
        errs = errs + 1 if status == "error" else 0
        if errs >= 3:
            print("stopping after 3 consecutive errors", flush=True)
            break
        if args.limit and n_new >= args.limit:
            break
        time.sleep(random.uniform(args.gap, args.gap_max))
finally:
    logp.terminate()
