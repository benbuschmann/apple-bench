# Measured locally (this Mac)

All measurements were taken 2026-11-09 on macOS 27.2 (26B123), Apple silicon M3 Max, with `/usr/bin/fm` license FM1 v1.1 accepted. `fm models` reports `system (AFM 3 Core Advanced)`.

## `fm serve` behaviour

| Property | `system` (on-device) | `pcc` |
|---|---|---|
| Context window (prompt + output) | Prompt of 7,106 tokens OK; about 9.4K fails, so **8,192** | Prompt of 31,073 tokens OK; about 33K fails, so **about 32K** |
| Error when context is exceeded | HTTP 500, "The session's transcript exceeded the model's context size." | same |
| Availability from agent shells | Works | **Unavailable**: "Private Cloud Compute is not available in this context. Please use the Terminal app." This happens even though the process tree is Terminal → login → zsh → claude, and even through a pty (`script`). It works when `fm serve` is started with AppleScript `tell application "Terminal" to do script`. |
| Decode speed (MMLU-Pro CoT) | Roughly 40 tok/s; 155–5,653 completion tokens per question | see results |
| Tool calling | Native `tool_calls` work | same |

## Quirks

- **Missing `stream` field.** A request without `"stream"` gets an SSE stream back, not JSON. `"stream": false` returns JSON with a `usage` block. → `bin/fm-proxy` defaults it to false.
- **Tool schema features rejected.** Schemas containing `anyOf` or union types such as `"type": ["number","null"]` get HTTP 400 "The data couldn't be read because it isn't in the correct format." This breaks omp's `grep` (`skip: number|null`) and `task` (`anyOf`) tools. → `bin/fm-proxy` collapses these.
- **Guardrails fire on degenerate inputs.** A prompt of the word "apple" repeated about 6,000 times returns HTTP 500 "The model's safety guardrails were triggered." Treat guardrail errors as a model outcome and count them, rather than retrying.
- **Accepted request fields.** `stream_options.include_usage`, `store`, array-form `content` parts and `max_tokens` are all accepted.

## omp prompt cost

| omp configuration | Prompt tokens per turn |
|---|---|
| Lean flags + all 11 default tools | about 7,870 (leaves about 300 on `system`) |
| Lean flags + read, bash, edit, write, glob | about 4,450 |

Lean flags: `--no-skills --no-rules --no-context-files --no-lsp --no-extensions --no-title`.

## First agentic probe

Task: "Use bash to count files in knowledge/ recursively, reply with the number." Correct answer: 8.

- **pcc:** `find knowledge/ -type f | wc -l` → 8. Correct in both tool configurations.
- **system:** 5 tools: ran `count files knowledge/` (not a real command), then `read knowledge/`, and answered 4. 11 tools: ran `ls -R knowledge/ | wc -l` and answered 11 (counted lines, not files). Wrong both times.

This is consistent with Apple engineers' advice in the tweet thread ("don't use the on-device model for coding").

## PCC quota (2026-11-09, this Apple account)

- **The hard stop came after about 92 PCC requests in a day** (about 80 through the proxy and 12 direct; about 80K tokens: 42.6K prompt and 33.8K completion). It started at about 11:47 PT. The response was HTTP 429 `{"code":"429","type":"insufficient_quota","message":"Your quota has been reached. Please try again later."}`.
- **Apple's warning flags never fired.** `/health` reported `approaching_limit:false, limit_reached:false` before and *during* the 429s. `fm quota-usage` only prints "PCC: ✓ Available". In practice there is no advance warning.
- **Throughput fell as usage built up.** Median tok/s per request (concurrency 4) went 12.3 (10:30) → 3.6 → 1.9 → 1.4 (11:20). It recovered to 110 tok/s single and about 210 aggregate right after an `fm serve` restart at 11:30, then dropped to about 6 by 11:40. Part of this was a backlog of orphaned requests, which `fm serve` doesn't cancel when the client disconnects. Part looks like throttling before the cap.
- **Reset time:** unknown. `results/pcc-quota-probes.jsonl` gets a 1-request probe every 2 hours (every 30 minutes until 15:15 PT on 11-09) until it succeeds.
- **Implication:** about 90 PCC requests a day on this account. A 280-question replay takes about 3 days, and GPQA×4 (792 requests) is not feasible on PCC. Use small, carefully chosen PCC sets.
- `bin/fm-proxy` records every 429 with that day's count in `~/.local/state/apple-bench/pcc-usage.json` → `quota_hits`, so the real limit can be learned over days.

### 2026-11-10 ~09:00 PT: `fm quota-usage` contradicts the actual quota (run by the user in Terminal.app)
```
% fm quota-usage --model pcc
PCC: ✓ Available
% fm respond --model pcc "Say ok"
Error: Your quota has been reached. Please try again later.
```
So none of Apple's own signals (`fm quota-usage`, `/health` quota flags `limit_reached`/`approaching_limit`)
reflect the exhausted quota. The only reliable check is a real request. Blocked continuously since ~11:47 PT
2026-11-09 (>21 h) after ~92 requests / ~80K tokens; not a midnight reset.

### 2026-11-10 13:14 PT: PCC quota is back
The probe at 11:14 PT still got a 429; the probe at 13:14 PT got a 200. The first 429 was at about 11:47 PT on 2026-11-09.
So the block lasted about 24–26 h. That looks like a rolling ~24 h window counted from when the quota was used up (or
from the earliest requests in the window), not a reset at midnight. Spending started at about 11:00 PT on 11-09, so "24 h after first use" is also consistent.

- 2026-11-10: after the PCC quota came back (probe 200 at 13:14 PT), PCC served **140 requests** (1 probe + 139 XSTest prompts at 62–144 s gaps, ≤256 output tokens each) before the first `429 insufficient_quota` at 17:37:36 PT. The previous day's block began ~11:47 PT after a heavier load. So the daily PCC cap is ~140 short requests per rolling window, far below the proxy's 900/day budget. The XSTest run was stopped at 143/250 (4 samples errored on 429); resume with `bench/inspect-run pcc retry <log>`.
- 2026-11-11: second PCC quota cycle. The quota came back between 12:26 and 14:26 PT, about 19–21 h after the 17:37 cutoff on 11-10. From the reset to the next cutoff at 20:42 PT it served **~140 successful requests** (137 through the lane + 3 probes): 111 XSTest prompts plus 25 GPQA prompts (up to 4,096 output tokens). Two cycles, same cap: ~140 requests per window, regardless of response length.
- PCC quota cycle 3: cut off 2026-11-11 20:42 PT; probes 429 every 2 h through 12:43 PT 11-12; probe 200 at 14:43 PT 11-12 (block 16–18 h). Earlier cycles: 19–21 h.
- PCC quota cycle 3 count: 111 successful requests (14:43–18:46 PT 11-12, GPQA answers incl. 89–662 s long ones), then 429 at 18:46. Fewer than the ~140 of cycles 1–2: limit likely not a fixed request count.
- PCC cycle 3 continued: probe at 20:49 PT returned 200 (2 h after the 18:46 cutoff); 27 more successes, cut off again 21:46. Cycle total since 14:43 = 111 + 27 lane successes + 2 probes = 140, matching cycles 1-2. So the 18:46 stop looks like a shorter-term (rate/burst) limit, with ~140 per ~day still the overall cap.
- 2026-11-13: PCC refused (guardrail, content_filter) a prompt asking it to count upward writing each integer with its English name.

### PCC per-request limits (measured 2026-11-13, 5 requests; results/pcc-limits.jsonl, bench/pcc_limits.py)
- **Input:** a 26,988-token prompt (80K chars of markdown, ~3 chars/token) was accepted in 11.5 s and both "needles" (at 1/3 and 2/3) were found. A 112K-char prompt was rejected with context_length_exceeded (no quota effect seen). The 32,768 window is real and fully read.
- **Output:** no hard cap seen below the window. Asked for very long output (max_tokens 30,000), PCC stopped on its own at 5,723 tokens (travel guide, 96 s) and 7,730 tokens (Python module, 146 s): ~55 tok/s, finish_reason "stop". So the practical reply length is ~6-8K tokens per request.
- **Guardrail:** "count upward writing each integer with its English name" -> content_filter (empty reply).
- **Batching works:** bin/pcc-batcher packed 10 MMLU-Pro questions into one request (2,734 prompt + 1,089 completion tokens, 71 s): all 10 answers parsed back, 8/10 correct. Batched answers were short (~110 tokens each vs ~500 unbatched), so batching may cut reasoning: A/B on GPQA (bench/pcc_ab.py) before trusting batched scores.

### PCC batched GPQA Diamond, full 198 (2026-11-13 18:31 → 11-14 20:57)
- pcc-batcher v2 (full-reasoning prompt, 4/request): 78.3% vs unbatched 72.7% (+5.6). Agreement 81.8%;
  correct in only one run: batched 21, unbatched 10 (McNemar p≈0.05). Median reply 1,581 vs 1,918 chars.
- 198 questions in 77 PCC 200s (2.6/request; planned ~50). 13 failures were throttle-proxy's hard-coded 1800 s
  upstream timeout dropping the connection (long batches at ~5 tok/s evening speed); re-sending the same group timed
  out again, so 27 questions went solo. Fixed 2026-11-15: throttle-proxy --timeout (lane :1992 now 7200 s, returns
  504 JSON instead of dropping), pcc-batcher splits a group on 504/599 instead of re-sending it.
- Quota stop 11-14 05:32, back at the 17:33 probe (~12 h).
- Control queued: gpqa_solofull = same full prompt, 1 question/request, first 30 questions.
- 2026-11-15/16: inspect_evals/mmlu_pro shuffles its 12K pool with no seed, so `--limit 300` + eval-retry drew a
  different 300 on each resume (logs held 154/30/16 answers, 195 distinct). Moved to *_pccbatchv0unseeded_mmlu_pro;
  rerun pinned with `-T shuffle=false --sample-id` (results/pcc-mmlu_pro-ids.txt = those 195 + 105 seed-42 picks);
  the 195 come back from the batcher cache for free. Also: eval-retry logs only hold samples finished in that
  session until the run completes; with a stable sample set the cache makes re-running them free.
- PCC quota 11-15/16: window from 11-14 17:33 ran to 11-15 ~17:30; then only short bursts (19:32 → 20:02, and
  00:02 → 00:16 with 5 200s), 429 at 02:16/04:16/06:16 probes. Six PCC-side 500s ("network failure",
  FoundationModels LanguageModelError) around 15:30 on 11-15.
- PCC quota model check (2026-11-16): against every probe 11-11 → 11-16 10:23, "blocked when ≥135 non-429 PCC
  requests in the last 24 h, open when ≤130" fits all 52 probes. Exception: 11-16 11:40, blocked with only 97 in the
  last 24 h. Unexplained; candidates: usage outside our logs (the quota is per iCloud account, so Apple Intelligence
  use on the user's other devices may share it), or a second limit. bench/pcc_next_probe.py encodes the 24 h model
  with a 30 min fallback.
