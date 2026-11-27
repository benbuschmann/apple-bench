#!/usr/bin/env python3
"""pcc_limit_probe.py: count PCC requests until the daily limit (stdlib only, Python 3.9+).

Sends tiny, varied PCC chat requests (max_tokens 24) through fm-proxy at random --gap..--gap-max second intervals
and writes one CSV row
per request. On a 429 it backs off (--backoff s) and retries. It stops after --stop-after consecutive 429s that
span at least --min-block seconds, so a short rate limit isn't mistaken for the daily cap. Every --health-every
requests it records the /health quota flags. Run it on the Mac being measured; fm serve must be Terminal-owned.

  python3 pcc_limit_probe.py --base http://127.0.0.1:1977 --out probe.csv
"""
import argparse, csv, json, os, random, socket, subprocess, sys, time, urllib.error, urllib.request

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:1977")
ap.add_argument("--out", required=True)
ap.add_argument("--gap", type=float, default=30.0, help="minimum seconds between requests")
ap.add_argument("--gap-max", type=float, default=60.0, help="maximum seconds (uniform random gap)")
ap.add_argument("--backoff", type=float, default=300.0)
ap.add_argument("--stop-after", type=int, default=5)
ap.add_argument("--min-block", type=float, default=1800.0)
ap.add_argument("--health-every", type=int, default=25)
ap.add_argument("--max-requests", type=int, default=5000)
args = ap.parse_args()


def sh(*a):
    try:
        return subprocess.run(a, capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


ORIGIN = {"host": sh("scutil", "--get", "LocalHostName") or socket.gethostname(), "hw_model": sh("sysctl", "-n", "hw.model"),
          "os_version": sh("sw_vers", "-productVersion"), "os_build": sh("sw_vers", "-buildVersion")}


def health():
    try:
        d = json.load(urllib.request.urlopen(args.base + "/health", timeout=10))
        q = [m.get("quota") for m in d.get("models", []) if m.get("name") == "pcc"]
        return json.dumps(q[0] if q else None)
    except Exception as e:
        return f"error: {e}"


def apple_status():
    """Active Apple System Status incidents (outages can masquerade as the daily limit)."""
    try:
        t = urllib.request.urlopen("https://www.apple.com/support/systemstatus/data/system_status_en_US.js", timeout=15).read().decode()
        d = json.loads(t[t.find("{"):t.rfind("}") + 1])
        return "; ".join(s["serviceName"] for s in d.get("services", [])
                         for e in s.get("events", []) if e.get("eventStatus") not in ("resolved", "completed"))
    except Exception as e:
        return f"status error: {e}"


PROMPTS = [
    "What's the capital of {c}? One word.", "How do you say thank you in {l}? Just the phrase.",
    "Give me a synonym for {w}. One word.", "What is {a} plus {b}? Just the number.",
    "Is a {x} a mammal? Yes or no.", "Spell {w} backwards.", "What color is a ripe {f}? One word.",
    "Name one ingredient in {d}. One word.", "How many legs does a {x} have? Just the number.",
    "Translate '{w}' into {l}. One word.", "What's {a} times {b}? Just the number.",
]
FILL = {"c": ["France", "Japan", "Kenya", "Peru", "Canada", "Norway", "Egypt", "Chile", "India", "Spain"],
        "l": ["Spanish", "French", "German", "Italian", "Japanese", "Portuguese"],
        "w": ["happy", "quick", "bright", "calm", "large", "tiny", "brave", "cold", "garden", "river"],
        "x": ["dolphin", "spider", "penguin", "horse", "bat", "lizard", "ant", "whale", "owl", "dog"],
        "f": ["banana", "tomato", "lime", "plum", "cherry", "lemon"],
        "d": ["pesto", "guacamole", "pancakes", "hummus", "risotto", "salsa"]}


def prompt():
    t = random.choice(PROMPTS)
    return t.format(a=random.randint(2, 99), b=random.randint(2, 99), **{k: random.choice(v) for k, v in FILL.items()})


def ask(n):
    body = {"model": "pcc", "stream": False, "max_tokens": 24,
            "messages": [{"role": "user", "content": prompt()}]}
    req = urllib.request.Request(args.base + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        r = urllib.request.urlopen(req, timeout=180)
        code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    except Exception as e:
        return 0, round(time.time() - t0, 2), "", None, None, str(e)[:200]
    lat = round(time.time() - t0, 2)
    try:
        d = json.loads(raw)
    except Exception:
        return code, lat, "", None, None, raw[:200].decode(errors="replace")
    if code == 200:
        u = d.get("usage") or {}
        txt = ((d.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return code, lat, txt.strip()[:60], u.get("prompt_tokens"), u.get("completion_tokens"), ""
    return code, lat, "", None, None, json.dumps(d.get("error", d))[:200]


new = not os.path.exists(args.out)
f = open(args.out, "a", newline="")
w = csv.writer(f)
if new:
    w.writerow(["n", "at", "unix", "http", "latency_s", "reply", "prompt_tokens", "completion_tokens", "ok_total",
                "error", "health_quota", "apple_status", "host", "hw_model", "os_version", "os_build"])
ok, start = 0, 1
if not new:
    with open(args.out) as fr:
        rows = list(csv.DictReader(fr))
    ok = sum(1 for r in rows if r.get("http") == "200")
    start = len(rows) + 1
streak, streak_start = 0, None
print(f"probe start {time.strftime('%F %T')} {ORIGIN}", flush=True)
for n in range(start, start + args.max_requests):
    code, lat, txt, pt, ct, err = ask(n)
    if code == 200:
        ok += 1
        streak, streak_start = 0, None
    hq = health() if (n % args.health_every == 0 or code == 429 or n == 1) else ""
    st = apple_status() if (code != 200 or n == 1) else ""
    w.writerow([n, time.strftime("%Y-%m-%dT%H:%M:%S"), round(time.time(), 1), code, lat, txt, pt, ct, ok, err, hq, st,
                ORIGIN["host"], ORIGIN["hw_model"], ORIGIN["os_version"], ORIGIN["os_build"]])
    f.flush()
    if code != 200:
        print(f"{time.strftime('%T')} n={n} http={code} ok_total={ok} {err[:120]}", flush=True)
    elif ok % 25 == 0:
        print(f"{time.strftime('%T')} ok_total={ok}", flush=True)
    if code == 429:
        streak += 1
        streak_start = streak_start or time.time()
        if streak >= args.stop_after and time.time() - streak_start >= args.min_block:
            print(f"LIMIT: {ok} successful requests before a sustained 429 ({time.strftime('%F %T')})", flush=True)
            break
        time.sleep(args.backoff)
        continue
    time.sleep(random.uniform(args.gap, args.gap_max))
f.close()
