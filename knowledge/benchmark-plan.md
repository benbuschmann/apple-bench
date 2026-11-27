# Suggested benchmark plan for AFM 3

Sources: `benchmarks-and-harnesses.md` (survey of 14 model cards), `prior-work.md`, and `measured-local.md`. Constraints that shape the plan:

- On-device context is 8K, shared by prompt and output.
- PCC context is about 32K, with a daily quota (about 1,000 requests per day observed in the paper).
- The on-device model decodes at roughly 40 tok/s, and its chain-of-thought often runs 2–5K tokens.
- No AFM 3 accuracy numbers have been published by anyone yet (as of 2026-11-09).

## Tier 0: anchor to prior work (in progress)

| Benchmark | Why | Runner |
|---|---|---|
| MMLU-Pro 0-shot CoT, the paper's exact prompts | The only independent PCC number, with per-question answers; a paired comparison shows whether the checkpoint changed | `bench/replay_pcc_paper.py` |
| MMLU 0-shot CoT, the paper's exact prompts | Same paper (77.2%); also comparable to Apple's 2025 report (on-device 67.85, server 80.20) | `bench/replay_pcc_paper.py --bench MMLU` |

## Tier 1: what 20–50B open-model cards report, and what fits the window

Use **Inspect AI + inspect_evals** pointed at `http://127.0.0.1:1977/v1`. It is the easiest harness to aim at a custom OpenAI-compatible endpoint, and the proxy makes `fm serve` look standard to it.

| Benchmark | On-device | PCC | Notes |
|---|---|---|---|
| **GPQA Diamond** (198) | yes | yes | On all 14 cards surveyed. Run 4–8 epochs; n is small. |
| **MMLU-Pro** (12k; use a 1–2k fixed subsample) | yes | yes | On 10/14 cards. |
| **IFEval** (541) / **IFBench** (300) | yes | yes | Short prompts and rule-based scoring, a good fit for 8K. Apple reported IFEval for the 2025 model. |
| **GSM8K** (1,319) / **MATH-500** | yes | yes | AIME is too long for 8K on device. |
| **MGSM / MMMLU** | yes | yes | Apple's own multilingual choice in 2025. |
| **BFCL** single-turn | yes | yes | `fm serve` does native tool calls. |
| **AIME 2025/26** (30 each, many repeats) | no (truncates) | yes | On 10/14 cards. Watch PCC reasoning-token usage. |
| **LiveCodeBench v6** | maybe (short subset) | yes | Apple engineers advise against on-device coding; worth confirming. |
| **tau2-bench** | no | yes | Agentic tool use; on 7/14 cards. |

Report truncation and guardrail rates as separate metrics alongside every score.

## Tier 2: agentic, through omp sessions

Use `bin/omp-apple <model>` for Terminal-Bench 2.x or DeepSWE-style tasks (PCC only, realistically).

- **Harness choice matters.** The harness leaderboard shows a 16–40 point spread between harnesses on the same model.
- **Single runs are unreliable.** Rerunning the same harness flips 23% of task outcomes, so run at least 3 repeats.
- **Compare harnesses.** Run at least two harnesses (omp vs mini-swe-agent, or Hermes) before attributing a score to the model.

## Tracking versions over time

Keep a **fixed canary set**: 140 MMLU-Pro questions, seed 0, plus IFEval at temperature 0. Re-run it after every OS update, and weekly for PCC. Results are stored per question, so a McNemar test on the canary shows whether the checkpoint moved.
