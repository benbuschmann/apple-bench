#!/usr/bin/env python3
"""pcc_limits: measure PCC's real per-request limits with a handful of requests (each one costs quota).

  uv run bench/pcc_limits.py input  <approx_prompt_tokens>   # needle-in-haystack: does a prompt this long fit, is all of it read?
  uv run bench/pcc_limits.py output <max_tokens>             # how long an answer will PCC actually write?

Goes through fm-proxy (:1977, model "pcc"), which counts the request against its budget and audits it.
Every result is appended to results/pcc-limits.jsonl.
"""
import glob, json, os, sys, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = os.environ.get("PCC_URL", "http://127.0.0.1:1977/v1/chat/completions")
OUT = os.path.join(ROOT, "results", "pcc-limits.jsonl")


def call(messages, max_tokens):
    body = {"model": "pcc", "messages": messages, "max_tokens": max_tokens, "temperature": 0}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    t0 = time.time()
    try:
        r = json.load(urllib.request.urlopen(req, timeout=1800)); code = 200
    except urllib.error.HTTPError as e:
        r = {"error": e.read().decode("utf-8", "replace")[:500]}; code = e.code
    return code, r, round(time.time() - t0, 1)


def filler(n_chars):
    """Our own notes as natural-language haystack (no third-party text)."""
    parts = []
    for p in sorted(glob.glob(os.path.join(ROOT, "knowledge", "**", "*.md"), recursive=True)):
        try:
            parts.append(open(p).read())
        except OSError:
            pass
    text = "\n\n".join(parts)
    while len(text) < n_chars:
        text += "\n\n" + text
    return text[:n_chars]


def main():
    kind, n = sys.argv[1], int(sys.argv[2])
    if kind == "input":
        hay = filler(n * 4)
        third = len(hay) // 3
        needle_a, needle_b = "The first apple-bench code word is HELIOTROPE.", "The second apple-bench code word is MARZIPAN."
        hay = hay[:third] + "\n" + needle_a + "\n" + hay[third:2 * third] + "\n" + needle_b + "\n" + hay[2 * third:]
        q = ("Below is a long document. Somewhere inside it are two sentences that give an 'apple-bench code word'.\n\n"
             "<document>\n" + hay + "\n</document>\n\nWhat are the first and the second apple-bench code words? "
             "Reply with just the two words.")
        code, r, dt = call([{"role": "user", "content": q}], 64)
        ans = ((r.get("choices") or [{}])[0].get("message") or {}).get("content", "") if code == 200 else ""
        rec = {"test": "input", "target_tokens": n, "prompt_chars": len(q), "http": code, "latency_s": dt,
               "usage": r.get("usage"), "answer": ans[:200],
               "found_both": "HELIOTROPE" in ans.upper() and "MARZIPAN" in ans.upper(), "error": r.get("error")}
    elif kind == "output2":
        q = ("Write a Python module implementing a complete, well-commented library for 2D geometry: points, vectors, "
             "lines, segments, circles, polygons, convex hull, intersections, triangulation, and a full unit-test "
             "suite. Write every function in full with docstrings; do not abbreviate or stop early.")
        code, r, dt = call([{"role": "user", "content": q}], n)
        ch = (r.get("choices") or [{}])[0]
        content = (ch.get("message") or {}).get("content", "") if code == 200 else ""
        lines = [l for l in content.splitlines() if l.strip()]
        rec = {"test": "output2", "max_tokens": n, "http": code, "latency_s": dt, "usage": r.get("usage"),
               "finish_reason": ch.get("finish_reason"), "chars": len(content), "lines": len(lines),
               "last_line": lines[-1][:80] if lines else "", "error": r.get("error")}
    else:
        q = ("Write a complete travel guide to Japan in 40 numbered chapters (one per prefecture or region), "
             "each chapter about 600 words covering history, food, sights and practical tips. Write every chapter "
             "in full; do not summarise, abbreviate or stop early.")
        code, r, dt = call([{"role": "user", "content": q}], n)
        ch = (r.get("choices") or [{}])[0]
        content = (ch.get("message") or {}).get("content", "") if code == 200 else ""
        lines = [l for l in content.splitlines() if l.strip()]
        rec = {"test": "output", "max_tokens": n, "http": code, "latency_s": dt, "usage": r.get("usage"),
               "finish_reason": ch.get("finish_reason"), "chars": len(content), "lines": len(lines),
               "last_line": lines[-1][:80] if lines else "", "error": r.get("error")}
    rec["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(OUT, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
