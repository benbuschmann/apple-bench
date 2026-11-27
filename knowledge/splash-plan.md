# Splash plan: AFM 3 results nobody has published

As of 2026-11-09, nobody has published accuracy numbers for AFM 3: not Apple (its tech report was promised but hasn't appeared), and no third party either (see `prior-work.md`). Any careful result is therefore a first. The aim is results that are **new, reproducible, and say something useful**, not just a leaderboard row.

## The three tiers

| Tier | What it is | Context | How we reach it |
|---|---|---|---|
| AFM 3 Core | about 3B, dense, on device | 4K–8K | **Not on this Mac.** Each device gets exactly one on-device model. Needs an M1/M2 Mac, a base iPhone 17, or an older iPad on OS 27. |
| AFM 3 Core Advanced | 20B total, 1–4B active, sparse, on device | 8,192 | `fm serve` → `system` (this M3 Max) |
| AFM 3 Cloud (Pro?) | size unknown, PCC | about 32K | `fm serve` → `pcc` (quota-limited, unpublished limit) |

## Headline candidates, ranked by "new + interesting + cheap"

1. **"Apple silently upgraded its cloud model."** We replay the exact prompts from the WiSec 2026 PCC paper and compare question by question against the 2025 model's recorded answers. Partial result: 94% vs 70% on the same questions; discordant answers 14 to 1; McNemar p ≈ 0.001. *Status: running.*
2. **"Apple's free built-in model vs open weights, same harness."** Run AFM 3 Core Advanced (20B sparse, free, on every M3+ Mac) against open models of its class (Qwen3.8-27B on spark, Gemma 4 26B on darkbloom, gpt-oss-20b) on identical Inspect tasks, prompts and token budgets. Report accuracy alongside tok/s, privacy and price. This is the comparison most people will want.
3. **"How often does Apple's model refuse harmless requests?"** We have already seen guardrail errors on harmless inputs: a repeated-word prompt, and an MMLU-Pro history question on PCC. Run XSTest and OR-Bench-Hard (benign prompts that look risky) plus a toxic control set. Report refusal and guardrail-error rates for each tier. These numbers have never been published, and they matter to every developer building on the framework.
4. **"Can the free on-device model drive an agent? It depends on the harness."** At 8K, harness overhead decides the outcome: stock omp uses 7.9K tokens before the task starts, our slim omp 1.6K. Run a small Terminal-Bench subset across harnesses × models with 3 repeats. Publish the overhead table and the success matrix. This fits the timing of the Siri App Intents developer preview (Nov 3), which is tool-driven.
5. **Tool calling and structured output, the uses Apple actually pitches.** BFCL for tool calling. JSON-schema adherence via `fm`'s guided generation (`fm respond --schema`) against free-form JSON over the API. Apple claims constrained decoding makes structured output reliable, and this checks the claim.
6. **"AFM tracker."** A fixed canary set run after every OS update (27.3 beta is out now) and weekly for PCC, published as a living page. Nobody else can show checkpoint drift over time.
7. **Speed and energy.** Time to first token, tok/s and watts (`powermetrics`) on device vs PCC latency. This answers the practical question of when local is worth it.

## "What is each tier good for?": capability matrix

Columns are the model tiers plus 1–2 open-weight reference models. Rows are task families, each with one standard benchmark:

| Family | Benchmark | Why |
|---|---|---|
| Instruction following | IFEval / IFBench | Apple's core use cases (rewrite, summarize, format) |
| Structured output | JSONSchemaBench subset, plus `fm --schema` | Apple's main selling point |
| Tool calling | BFCL single-turn (+ multi-turn on PCC) | App Intents / Siri |
| Extraction and tagging | a small entity-extraction set (e.g. CoNLL subset) | Apple's `content-tagging` use case |
| Knowledge | MMLU-Pro subset, SimpleQA (hallucination) | general use |
| Reasoning | GSM8K, MATH subset; AIME on PCC only | Apple engineers say it's "not for" this |
| Science | GPQA Diamond ×4 | standard bar for 20–50B model cards |
| Multilingual | MGSM | Apple's own choice in its 2025 report |
| Refusal | XSTest, OR-Bench | developer pain point |
| Agentic coding | Terminal-Bench subset ×3 per harness | the "can it code" question |
| Speed and cost | TTFT, tok/s, watts, quota | when to use which tier |

Output: a single heatmap of tier × family, each cell marked "good / OK / avoid".

## The harness question, in three layers

1. **Capability, with no agent harness.** Inspect AI calls the API directly through `fm-proxy`, so prompts are standardized and there's no harness confound. This produces every number in the matrix except the agentic row.
2. **What app developers actually get.** Spot-check the same items through the native path (`fm respond`, guided generation, `--use-case content-tagging`, Swift Evaluations framework). This confirms `fm serve` isn't distorting results, and shows whether the adapters and guided generation change them.
3. **Agent harnesses.** Fixed task set, 3+ repeats, model × harness grid:
   - harnesses: omp-slim, stock omp (where it fits), mini-swe-agent (bash-only, tiny prompt, top of the harness leaderboard), Hermes;
   - per run, report: success rate, harness overhead in tokens, compaction events, invalid tool calls.
   - The harness leaderboard showed that a single run per harness is unreliable, so always repeat.

## Constraints

- **PCC budget:** 350 requests/day, enforced by `fm-proxy`. GPQA×4 alone is 792, so PCC work runs as daily slices. On-device runs have no quota.
- **One model and one job on `fm serve` at a time.** Restart `fm serve` after killing any client.
- **Contamination caveat:** AFM 3 is reportedly distilled from Gemini, so public test sets (MMLU-Pro, GSM8K) may be inflated. Prefer post-cutoff sets (AIME 2026, LiveCodeBench windows after mid-2026) for the headline claims.
