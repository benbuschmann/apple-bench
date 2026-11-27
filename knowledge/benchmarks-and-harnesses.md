# Benchmarks and eval harnesses for Apple Foundation Models (AFM 3)

Research date: 2026-11-09. Every claim carries a source URL. Where something could not be verified, it says so. No scores are quoted unless the cited page shows them.

---

## 0. Context: what we are benchmarking

- The AFM 3 family was announced on 2026-06-08 and has five models: AFM 3 Core, AFM 3 Core Advanced, AFM 3 Cloud, ADM 3 Cloud (image) and AFM 3 Cloud Pro. Sources: https://letsdatascience.com/news/apple-debuts-third-generation-foundation-models-and-afm-core-d7aeb6dc, https://lilting.ch/en/articles/apple-foundation-models-3-google-pcc
- **Size caveat.** Secondary sources describe **AFM 3 Core Advanced as a ~20B-total sparse model with 1-4B active parameters**, not a 3B dense model. AFM 3 Core is described as the ~3B model. This means the "on-device" bucket may hold a 20B-total MoE-like model. Sources: https://www.deeplearning.ai/the-batch/large-model-ai-for-apple-devices, https://lilting.ch/en/articles/apple-foundation-models-3-google-pcc
- **No public benchmarks yet.** As of that coverage, Apple had published no AFM 3 benchmark numbers, only internal human-preference results, and promised a tech report later. No independent AFM evals were found on Artificial Analysis or Arena. Sources: https://www.deeplearning.ai/the-batch/large-model-ai-for-apple-devices, https://letsdatascience.com/news/apple-debuts-third-generation-foundation-models-and-afm-core-d7aeb6dc
- **Context window.** The on-device model has a **4096-token context window per session, and input and output share it**. Exceeding it throws `exceededContextWindowSize` instead of truncating. Source: https://developer.apple.com/tutorials/data/documentation/technotes/tn3193-managing-the-on-device-foundation-model-s-context-window.md. The PCC model is reported at 32K, also shared between input and output, but this figure comes from the WWDC26 session and forum posts, not a doc page: https://developer.apple.com/videos/play/wwdc2026/8121/, https://developer.apple.com/forums/thread/833642
- **What Apple has reported before (2025 generation).** Apple named MMLU, MGSM, IFEval and AlpacaEval (GPT-4o as judge), plus human evaluations. On-device comparison models were Qwen-2.5-3B, Qwen-3-4B and Gemma-3-4B. Server comparison models were Llama-4-Scout, Qwen-3-235B and GPT-4o. Source: https://machinelearning.apple.com/research/apple-foundation-models-2025-updates. Tech report: https://arxiv.org/abs/2507.13575

---

## A. Benchmarks reported by labs for small and mid open models (2025-2026)

### A.1 Model cards surveyed (benchmark names as listed on each card)

| Model (card) | Benchmarks reported (as named on card) |
|---|---|
| Qwen3.5-27B — https://huggingface.co/Qwen/Qwen3.5-27B | Knowledge: MMLU-Pro, MMLU-Redux, C-Eval, SuperGPQA. IF: IFEval, IFBench, MultiChallenge. Long ctx: AA-LCR, LongBench v2. STEM: HLE, GPQA Diamond, HMMT Feb 25 / Nov 25. Coding: SWE-bench Verified, Terminal Bench 2, LiveCodeBench v6, CodeForces, OJBench, FullStackBench. Agent: BFCL-V4, TAU2-Bench, VITA-Bench, DeepPlanning. Search: HLE w/ tool, BrowseComp(-zh), WideSearch, Seal-0. Multilingual: MMMLU, MMLU-ProX, NOVA-63, INCLUDE, Global PIQA, PolyMATH, WMT24++, MAXIFE. Comparisons include Qwen3.5-35B-A3B, GPT-5-mini, GPT-OSS-120B |
| Qwen3.6-35B-A3B (2026) — https://huggingface.co/Qwen/Qwen3.6-35B-A3B | Coding agent: SWE-bench Verified / Multilingual / Pro, Terminal-Bench 2.0, Claw-Eval, SkillsBench, QwenClawBench, NL2Repo, QwenWebBench. General agent: TAU3-Bench, VITA-Bench, DeepPlanning, Tool Decathlon, MCPMark, MCP-Atlas, WideSearch. Knowledge: MMLU-Pro, MMLU-Redux, SuperGPQA, C-Eval. STEM: GPQA, HLE, LiveCodeBench v6, HMMT Feb 25 / Nov 25 / Feb 26, IMOAnswerBench, AIME26 |
| Qwen3-30B-A3B-Instruct-2507 — https://huggingface.co/Qwen/Qwen3-30B-A3B-Instruct-2507 | Knowledge: MMLU-Pro, MMLU-Redux, GPQA, SuperGPQA. Reasoning: AIME25, HMMT25, ZebraLogic, LiveBench. Coding: LiveCodeBench v6, MultiPL-E, Aider-Polyglot. Alignment: IFEval, Arena-Hard v2, Creative Writing v3, WritingBench. Agent: BFCL-v3, TAU1/TAU2 (Retail, Airline, Telecom). Multilingual: MultiIF, MMLU-ProX, INCLUDE, PolyMATH. Separate RULER table |
| Qwen3-4B-Instruct-2507 (small class) — https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507 | Same list as Qwen3-30B-A3B-2507 above |
| Gemma 4 (31B, 26B A4B, 12B, E4B, E2B) — https://ai.google.dev/gemma/docs/core/model_card_4 | MMLU Pro, AIME 2026 (no tools), LiveCodeBench v6, Codeforces ELO, GPQA Diamond, Tau2 (avg of 3), HLE (no tools / with search), BigBench Extra Hard, MMMLU, MRCR v2 8-needle 128k, plus vision (MMMU Pro, OmniDocBench 1.5, MATH-Vision, MedXPertQA MM) and audio (CoVoST, FLEURS) |
| Gemma 3 27B — https://huggingface.co/google/gemma-3-27b-it | HellaSwag, BoolQ, PIQA, SocialIQA, TriviaQA, NQ, ARC-c/e, WinoGrande, BBH, DROP, MMLU, MMLU-Pro (CoT), AGIEval, MATH, GSM8K, GPQA, MBPP, HumanEval, MGSM, Global-MMLU-Lite, WMT24++, FloRes, XQuAD, ECLeKTic, IndicGenBench, plus vision benchmarks |
| Mistral Small 3.2 24B — https://huggingface.co/mistralai/Mistral-Small-3.2-24B-Instruct-2506 | Wildbench v2, Arena Hard v2, internal IF, internal "Infinite Generations", MMLU, MMLU Pro (5-shot CoT), MATH, GPQA Main / Diamond (5-shot CoT), MBPP Plus, HumanEval Plus, SimpleQA, plus vision |
| Mistral Small 4 (119B A6B, 2026-03) | The full card table was not retrievable. Vendor claims mention AA-LCR and LiveCodeBench: https://the-decoder.com/mistrals-new-small-4-model-punches-above-its-weight-with-128-expert-modules/ |
| gpt-oss-20b / 120b — https://arxiv.org/abs/2508.10925 (card) | AIME 2024/2025, GPQA Diamond, HLE, MMLU, MMMLU, Codeforces, SWE-Bench Verified, Tau-Bench Retail/Airline, Aider Polyglot, HealthBench (+Hard, Consensus) |
| OLMo 3 32B Think — https://huggingface.co/allenai/Olmo-3-32B-Think | MATH, AIME 2024/2025, OMEGA, BBH, ZebraLogic, AGI Eval, HumanEvalPlus, MBPP+, LiveCodeBench v3, IFEval, IFBench, MMLU, PopQA, GPQA, AlpacaEval 2 LC, safety |
| NVIDIA Nemotron 3 Nano 30B-A3B — https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16 | MMLU-Pro, AIME25 (no tools / with tools), GPQA (no tools / with tools), LiveCodeBench v6, SciCode, HLE, MiniF2F, Terminal Bench (hard subset), SWE-Bench (OpenHands), TauBench V2 (Airline / Retail / Telecom), BFCL v4, IFBench, Multi Challenge, Arena-Hard-V2, AA-LCR, RULER-100 @256k/512k/1M, MMLU-ProX, WMT24++ |
| Phi-4-reasoning (14B) — https://huggingface.co/microsoft/Phi-4-reasoning | AIME 24/25, OmniMath, GPQA-D, LiveCodeBench, FlenQA (3K subset), IFEval Strict, ArenaHard, HumanEvalPlus, MMLU-Pro, Kitab, Toxigen, PhiBench |
| Phi-4-mini (3.8B, small class) — https://huggingface.co/microsoft/Phi-4-mini-instruct | Arena Hard, BBH, MMLU, MMLU-Pro, ARC-C, BoolQ, GPQA, HellaSwag, OpenBookQA, PIQA, Social IQA, TruthfulQA, Winogrande, Multilingual MMLU, MGSM, GSM8K, MATH. The fetch returned only part of the table |
| DeepSeek-R1-0528-Qwen3-8B (distill) — https://huggingface.co/deepseek-ai/DeepSeek-R1-0528-Qwen3-8B | AIME 24, AIME 25, HMMT Feb 25, GPQA Diamond, LiveCodeBench (2408-2505). The R1-0528 parent card adds MMLU-Redux/Pro, SimpleQA, FRAMES, HLE, Codeforces, SWE Verified, Aider-Polyglot, CNMO, BFCL_v3_MultiTurn, Tau-Bench |
| SmolLM3-3B (small class) — https://huggingface.co/HuggingFaceTB/SmolLM3-3B | Instruct: AIME 2025, GSM-Plus, LiveCodeBench v4, GPQA Diamond, IFEval, MixEval Hard, BFCL, Global MMLU. Base: HellaSwag, ARC, Winogrande, CSQA, MMLU-CF, MMLU-Pro CF/MCF, PIQA, OBQA, BoolQ, HumanEval+, MBPP+, MATH, GSM8k, RULER 32k/64k/128k, Belebele, Flores |

### A.2 Frequency tally (14 instruct/reasoning cards above, excluding Mistral Small 4)

Counted from the table in A.1. A family counts as reporting a benchmark if any variant or version appears (e.g. "GPQA" counts GPQA Main and Diamond).

| Benchmark | Cards (of 14) | Notes |
|---|---|---|
| GPQA (mostly Diamond) | 14 | universal |
| MMLU-Pro | 10 | not on gpt-oss, OLMo 3, R1 distill, or SmolLM3 instruct cards |
| LiveCodeBench (v3–v6) | 10 | version and date window vary per card |
| AIME (24/25/26) | 10 | Qwen3.5 uses HMMT instead; Gemma 4 and Qwen3.6 moved to AIME 2026 |
| tau-bench / tau2 / tau3 | 7 | the most common agentic benchmark |
| IFEval | 6 | IFBench on 3 (Qwen3.5, OLMo 3, Nemotron 3) |
| Arena-Hard (v2) | 6 | needs an LLM judge |
| HLE | 5 | |
| BFCL (v3/v4) | 5 | |
| MMLU (original) | 5 | mostly older cards (Gemma 3, Mistral 3.2, Phi-4-mini, OLMo, gpt-oss) |
| HMMT (Feb 25 etc.) | 5 | |
| MATH (full or subset) | 5 | none of these cards lists **MATH-500** explicitly |
| SWE-bench Verified | 4 | Qwen3.5/3.6, gpt-oss, Nemotron (OpenHands) |
| MMLU-Redux | 4 | Qwen family |
| HumanEval(+)/MBPP(+) | 4 | older or base-model style |
| BBH / BBEH | 4 | |
| Terminal-Bench (2.0 / hard) | 3 | 2026 cards: Qwen3.5, Qwen3.6, Nemotron 3 |
| Aider Polyglot | 3 | Qwen3-2507, gpt-oss |
| Codeforces | 3 | |
| Long context | RULER 2 (+SmolLM3 base), AA-LCR 2, MRCR 1, LongBench v2 1, FlenQA 1 | no single standard |
| Multilingual | MMLU-ProX / MMMLU / Global-MMLU / INCLUDE / MGSM are common | |

Trend in 2026 cards (Qwen3.5/3.6, Gemma 4, Nemotron 3): the lists drift toward agentic benchmarks (Terminal-Bench 2.0, SWE-bench variants, tau2/tau3, BFCL v4, MCP benchmarks), HLE, newer math contests (AIME 26, HMMT 25/26) and AA-LCR. Older staples (MMLU, MATH, HumanEval, GSM8K) mostly appear on 2025 or older cards.

### A.3 Per-benchmark practicality over a Chat Completions API

"Cheap" means a few hundred to a few thousand single-turn calls with no sandbox. "4k fit" means it plausibly fits the on-device model's **4096 tokens shared between input and output**.

| Benchmark | Size (source) | Chat-API cheap? | Needs tool calling? | 4k fit? |
|---|---|---|---|---|
| MMLU-Pro | 12,032 test Qs (https://huggingface.co/datasets/TIGER-Lab/MMLU-Pro) | yes (subsample possible); 10-option MCQ via generated answer | no | yes for 0-shot CoT; 5-shot CoT prompts are long |
| GPQA Diamond | 198 Qs (https://huggingface.co/datasets/Idavidrein/gpqa, gated; Diamond split is 198 per the GPQA paper https://arxiv.org/abs/2311.12022) | yes, very cheap | no | yes for non-thinking; long CoT gets truncated |
| AIME 2025 / 2026 | 30 problems/year (https://huggingface.co/datasets/math-ai/aime25) | yes, but high variance, so run many repeats | no | **poor**: reasoning traces usually exceed 4k |
| HMMT Feb 25 | 30 (https://huggingface.co/datasets/MathArena/hmmt_feb_2025) | yes | no | poor |
| MATH-500 | 500 (https://huggingface.co/datasets/HuggingFaceH4/MATH-500) | yes | no | mostly yes |
| GSM8K | 1,319 test (https://huggingface.co/datasets/openai/gsm8k) | yes | no | yes |
| MMLU-Redux 2.0 | 57 subjects x 100 (https://huggingface.co/datasets/edinburgh-dawg/mmlu-redux-2.0) | yes | no | yes |
| IFEval | 541 prompts (https://huggingface.co/datasets/google/IFEval) | yes; rule-based scoring with no judge | no | yes |
| IFBench | 300 prompts, 58 OOD constraints (https://huggingface.co/datasets/allenai/IFBench_test, https://arxiv.org/abs/2507.02833) | yes; rule-based | no | yes |
| SimpleQA | 4,326 (https://huggingface.co/datasets/basicv8vc/SimpleQA) | yes, but needs an LLM grader | no | yes |
| HLE | ~2.5k (gated: https://huggingface.co/datasets/cais/hle); count not verified here | moderate; needs an LLM judge, some items multimodal | no (text-only subset) | mostly yes |
| Arena-Hard v2 | not verified here | needs a strong LLM judge (costly) | no | prompts fit, long answers may not |
| LiveCodeBench | release_v6 = 1,055 problems, May 2023–Apr 2025 (https://huggingface.co/datasets/livecodebench/code_generation_lite, https://docs.nvidia.com/nemo/evaluator/latest/evaluation/benchmarks/catalog/all/harnesses/livecodebench.html); cards use a date-windowed subset | yes, plus local code execution (sandbox) | no | borderline: problem plus code fits, reasoning does not |
| Aider Polyglot | 225 Exercism exercises (https://aider.chat/docs/leaderboards/); not re-verified here | moderate; aider's own harness, 2 attempts, edit formats | no (edit format in text) | **no**: multi-file context |
| BFCL v3/v4 | multi-category, thousands of items (https://gorilla.cs.berkeley.edu/leaderboard.html); exact count not verified | yes, single-turn categories are cheap | **yes** (FC mode), or prompt mode | single-turn yes; multi-turn and agentic no |
| tau2-bench | airline 50, retail 114, telecom 114 (https://maseval.readthedocs.io/en/stable/benchmark/tau2/) | moderate; multi-turn, plus an LLM user simulator (extra cost) | **yes** | **no**: policies and tool schemas are long |
| SWE-bench Verified | 500 (https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified) | **expensive**: Docker per task, agent loop | yes (or bash-only via mini-swe-agent) | no |
| Terminal-Bench 2.0 | 89 tasks (https://arxiv.org/abs/2601.11868) | expensive: Harbor plus containers, agent loop | yes (or bash text protocol) | no |
| RULER | synthetic, configurable lengths (https://github.com/NVIDIA/RULER) | yes | no | only at ≤4k length, which says little |
| AA-LCR | 100 Qs (https://huggingface.co/datasets/ArtificialAnalysis/AA-LCR) | moderate; very long inputs | no | **no** (~100k-token docs) |
| MGSM / MMMLU | multilingual; Apple used MGSM before (https://machinelearning.apple.com/research/apple-foundation-models-2025-updates) | yes | no | yes |

### A.4 Artificial Analysis Intelligence Index (current composition)

Source: https://artificialanalysis.ai/methodology/intelligence-benchmarking (fetched 2026-11-09)

- The current version is **v5.0.1**: four categories, each weighted 25%.
  - **Knowledge Work:** AA-Briefcase v1.1 (15%), AutomationBench-AA (5%), GDP.pdf (5%)
  - **Coding:** FrontierCode 2.0 (15%), Terminal-Bench 4.0 (10%)
  - **Science:** Terminal-Bench-Science 0.1 (15%), CritPt v2 Hard Subset (10%)
  - **General:** AA-Omniscience v1.1 (15%), HLE-Diamond (10%)
- **How it is run.** Temperature is 0 for non-reasoning models and 0.6 for reasoning models. Max output is 16,384 tokens for non-reasoning models; reasoning models get their maximum. Scoring is pass@1, with 3 repeats on the agentic coding and science evals and 5 on CritPt and GDP.pdf. Terminal-Bench evals run in **mini-swe-agent with a bash tool** (up to 500 or 1,000 steps). AA-Briefcase and FrontierCode run in AA's "Stirrup" harness. AutomationBench uses REST tool calls with a 50-turn cap. GDP.pdf, Omniscience and HLE-Diamond use no tools.
- **What this means for us.** v5 is now dominated by long-horizon agentic work, and GDP.pdf feeds in full document text. It is **not runnable or meaningful at 4k context**, and only partly runnable for a 32k PCC model. It also needs AA's private harnesses and datasets. Earlier index versions (v2/v3, 2025) were built from MMLU-Pro, GPQA Diamond, HLE, LiveCodeBench, SciCode, AIME, IFBench, AA-LCR, Terminal-Bench Hard and tau2-Bench Telecom. Treat that composition as from memory: it was not re-fetched here. Its mix of chat-API benchmarks is a reasonable "AA-v3-like" subset to replicate. Third-party listings still show such per-benchmark AA scores (GPQA, HLE, SciCode, LCR, IFBench, Tau2, Terminal Bench Hard) for 2026 models, e.g. https://llmbase.ai/models/mistral/mistral-small-4/

---

## B. Harnesses

### B.1 The Harness Leaderboard (joelniklaus/harness-leaderboard)

Sources: README https://huggingface.co/spaces/joelniklaus/harness-leaderboard/blob/main/README.md, blog draft https://huggingface.co/spaces/joelniklaus/harness-leaderboard/blob/main/docs/blog/post.md, generated numbers https://huggingface.co/spaces/joelniklaus/harness-leaderboard/blob/main/docs/blog/numbers.md (generated 2026-11-02), changelog https://huggingface.co/spaces/joelniklaus/harness-leaderboard/blob/main/CHANGELOG.md (latest release v0.1.2, 2026-11-09). The Space itself is a Docker app that loads dynamically, so the data came from the repo files.

**What it measures.** It answers "which coding-agent harness should you run a given open model in?" The model, weights and reasoning effort are held fixed and only the harness changes.

**Harnesses on the board (9, pinned).** Claude Code 2.1.300, Codex 0.162.1, Pi 1.2.0, OpenCode 1.19.0, Hermes Agent v0.22.1, mini-swe-agent 2.4.6, Kimi Code 2.2.0, Qwen Code 0.25.2, OpenClaw 2026.10.4 (numbers.md).

- **In preparation, not yet on the board:** oh-my-pi/omp (a Pi fork, 18.18.3), Claude Code `--bare` minimal mode, DeepSeek Harness, Grok Build and Vercel's fx (CHANGELOG 2026-11-07 / 11-09).
- **Not part of the board:** OpenHands and Terminus are not among its harnesses.

**Models.** GLM-5.3-Flash (low and high effort, via HF router), DeepSeek-V4.1-Flash (low and high, via DeepInfra) and RecursiveSI "Flint" (default effort, on dedicated HF Inference Endpoints). Source: numbers.md.

**Benchmarks.** Terminal-Bench 2.1 (87 tasks) and DeepSWE v1.1 (111 tasks), run through Harbor on HF Sandboxes and HF Jobs. Each task gets 3 attempts, so one model at one effort is 5,346 trials. The board holds 28,849 trials, which cost $4,746 at its token prices (post.md, numbers.md).

**Method.**

- Every harness gets the same facts: model context window and max output, and effort enforced on every call by a metering proxy in the sandbox.
- There are no step, token or cost caps. Each harness's prompts, tools, compaction and subagents stay as shipped.
- The score is the macro-average resolve rate over the two benchmarks, with a 95% CI. A paired bootstrap marks a harness "tied" with the leader when the CI of their difference covers 0.
- It also reports the share of tasks solved in all 3 and in at least 1 of 3 attempts, and cost per trial and per solve.
- Cheating counts as a fail: looking up solutions, fetching the upstream code a task came from, or calling other models. Trajectories are checked with atif-scan and flagged passes are hand-read.
- DeepSWE runs offline since 2026-10-23. Infra failures are retried, then excluded.

**Results: all models and efforts averaged (macro %, 95% CI)** (numbers.md):

| Rank | Harness | Score | $/solve | vs leader |
|---|---|---|---|---|
| 1 | mini-swe-agent | 51.4 [48.5, 54.2] | 0.526 | leader |
| 2 | Kimi Code | 50.5 | 0.625 | tied |
| 3 | Hermes Agent | 50.3 | 0.652 | tied |
| 4 | Pi | 49.4 | **0.287** | tied |
| 5 | Claude Code | 49.2 | 0.521 | tied |
| 6 | Qwen Code | 44.7 | 0.342 | -6.3 |
| 7 | Codex | 44.5 | 0.705 | -7.5 |
| 8 | OpenCode | 35.5 | 3.354 | -16.2 |
| 9 | OpenClaw | 27.3 | 1.428 | -25.7 |

**Per-model leaders** (numbers.md):

- **GLM-5.3-Flash:** mini-swe-agent 62.1, with Kimi Code, Pi, Hermes and Claude Code tied. Codex is far behind at 47.4.
- **DeepSeek-V4.1-Flash:** Hermes 71.3, with mini-swe-agent, Claude Code, Pi, Codex and Kimi Code tied.
- **Flint:** Kimi Code 21.6, with mini-swe-agent and Hermes tied. Pi, Codex and Claude Code are behind with non-tied gaps.
- OpenCode and OpenClaw are last for every model. The spread between harnesses is 16–40 points depending on model and effort.

**Noise vs harness.** Swapping the harness flips 29.1% of task outcomes. Rerunning the same harness flips 23.4%, so much of the "harness effect" is comparable to run-to-run noise. Single-run harness comparisons are therefore unreliable. Cost per solve varies about 5x: on GLM, Pi costs $0.160 and OpenCode $0.829 (post.md).

**Notable harness bugs found.** These are a useful checklist for our own Apple endpoint.

- Harnesses assume unknown models are text-only, or that they accept images.
- OpenClaw defaulted to an 8,192-token reply cap.
- Kimi Code was told every model has a 1M-token context.
- Claude Code's proxy dropped reasoning when the router's streaming format changed.
- omp closes the stream before the usage chunk arrives, so its tokens went unmetered.
- Harnesses could call other models through the proxy.

Source: CHANGELOG.md.

**Relevance to AFM.** These are long-horizon agentic coding runs. A 4k-context on-device model cannot run them, and a 32k PCC model would struggle. The transferable lessons are:

- Use a simple bash-only harness such as mini-swe-agent. It ties for first, and it is also the harness AA uses for Terminal-Bench.
- Run 3 attempts and report CIs.
- Meter tokens at a proxy.
- Pass the real context window and max output to the harness explicitly.

### B.2 Standard eval harnesses for chat-API models

| Harness | Custom OpenAI-compatible base_url | Notes |
|---|---|---|
| **lm-evaluation-harness** (EleutherAI) | Yes: `--model local-chat-completions --model_args model=...,base_url=http://host:port/v1/chat/completions,num_concurrent=N,max_retries=3` (`pip install "lm_eval[api]"`) | Chat endpoints support **only `generate_until` tasks**, with no loglikelihood or logprobs. So MMLU-style MCQ via logprobs is not available; use generative or CoT variants (e.g. `mmlu_pro`, `gpqa_diamond_cot_zeroshot`, `ifeval`, `gsm8k_cot`). The README recommends checking `--limit 10` first. Sources: https://github.com/EleutherAI/lm-evaluation-harness/blob/main/README.md, https://github.com/EleutherAI/lm-evaluation-harness/blob/main/docs/API_guide.md |
| **Inspect AI + inspect_evals** (UK AISI) | Yes, cleanly: `inspect eval inspect_evals/gpqa_diamond --model openai-api/<name>/<model>` with `<NAME>_BASE_URL` and `<NAME>_API_KEY` env vars, or `--model-base-url`. Tool calling is native, or emulated with `-M emulate_tools=true`, and `-M strict_tools=false` covers providers that reject strict schemas | inspect_evals includes GPQA, MMLU, MMLU-Pro, HLE, SimpleQA, AIME 2024/2025/2026, MATH, GSM8K, BBH, BBEH, IFEval, BFCL, Tau2, SWE-bench Verified, LiveCodeBench-Pro, SciCode, GAIA, and more. Terminal-Bench was not in the index as fetched. It has a log viewer, sandboxes and per-sample transcripts. Sources: https://inspect.aisi.org.uk/providers.html, https://ukgovernmentbeis.github.io/inspect_evals/ |
| **lighteval** (HF) | Yes, via the LiteLLM backend: a YAML config with `model_name: "openai/<model>"`, `base_url: ...` and `api_key`, then `lighteval endpoint litellm config.yaml <tasks>` | Source: https://huggingface.co/docs/lighteval/main/en/use-litellm-as-backend |
| **OpenAI simple-evals** | Not documented. Its samplers use the OpenAI Python client, which reads `OPENAI_BASE_URL`; that is an inference, not verified in the repo | **Deprecated for new results since July 2025**. It contains MMLU, MATH, GPQA, DROP, MGSM, HumanEval, SimpleQA, BrowseComp and HealthBench. Source: https://github.com/openai/simple-evals. Its successor, `gpt_oss.evals` (GPQA, AIME, HealthBench), targets a Responses-API server on localhost: https://github.com/openai/gpt-oss/tree/main/gpt_oss/evals |
| **Evalchemy** (mlfoundations) | Builds on lm-eval-harness; `--model openai-chat-completions` and `--model curator` (LiteLLM). The base_url parameter is not documented on its README | Adds AIME24/25, AMC23, MATH500, LiveCodeBench, GPQA Diamond, IFEval, MT-Bench, WildBench, AlpacaEval, BigCodeBench, and more. Source: https://github.com/mlfoundations/evalchemy |
| Agentic, for reference | Harbor (Terminal-Bench 2.x), mini-swe-agent (SWE-bench), tau2-bench's own runner, BFCL's own runner | Harbor: https://arxiv.org/abs/2601.11868. Harness Leaderboard README: https://huggingface.co/spaces/joelniklaus/harness-leaderboard/blob/main/README.md |

**Easiest to point at a custom endpoint.** Inspect AI. One env-var pair or `--model-base-url` does it. It handles chat and tools, with tool emulation if the server lacks function calling. It has ready-made tasks for most benchmarks above, and logs every sample. lm-eval's `local-chat-completions` is the runner-up: a one-line `base_url`, but generation-only tasks and less control over chat formatting.

---

## C. Recommended benchmark shortlist

### C.1 On-device model (4096 tokens shared between input and output)

> **Correction (measured locally 2026-11-09, macOS 27.2 26B123):** AFM 3 Core Advanced on this Mac accepts a 7,106-token prompt and fails at ~9.4K, i.e. an **8,192** window (matches `SystemLanguageModel.contextSize` = 8192 and the WWDC26 "8192 on 27.0, newer devices"). The 4096 figure (TN3193) applies to 26.x / AFM Core. PCC measured at ~32K (31,073 ok, ~33K fails). See `measured-local.md`.

Use non-thinking or short-CoT settings, cap `max_tokens` to roughly 1–2k, and log truncation and `exceededContextWindowSize` rates as their own metric.

1. **IFEval** (541) and **IFBench** (300). Prompts are short and scoring is rule-based. Apple reported IFEval before.
2. **MMLU-Pro**, 0-shot CoT, possibly a stratified subsample of about 2–3k. This is the most common knowledge benchmark across cards.
3. **GPQA Diamond** (198), reported on all 14 cards. Run it with multiple repeats because the set is small.
4. **MATH-500** and/or **GSM8K**. Prefer these to AIME at 4k, because AIME needs long reasoning.
5. **MGSM / MMMLU** for multilingual, matching Apple's 2025 comparisons.
6. **BFCL**, single-turn categories only, and only if the endpoint exposes tools. This is relevant because the Foundation Models framework centers on tool calling and guided generation.
7. Optional: **SimpleQA** (needs an LLM grader) and **LiveCodeBench** in a recent date window with short outputs.

Skip at 4k: AIME and HMMT (only as a "truncation-limited" figure), tau2, SWE-bench, Terminal-Bench, Aider, AA-LCR and RULER beyond 4k.

### C.2 Server model (PCC, reportedly 32k shared)

1. **GPQA Diamond**
2. **MMLU-Pro**
3. **AIME 2025/2026**, many repeats
4. **IFEval and IFBench**
5. **LiveCodeBench v6**, date-windowed
6. **HLE**, text-only subset
7. **tau2-bench**, if tool calling is exposed. This is the most common agentic benchmark across cards.
8. **BFCL v3/v4**
9. **RULER at 4k–32k**, or **MRCR**, for long context
10. Stretch: **SWE-bench Verified** or **Terminal-Bench 2.x** with mini-swe-agent. This is borderline at 32k context, and AA, the Harness Leaderboard and the 2026 cards all use it.

Run everything through Inspect AI where possible, with lm-eval as the fallback. Report mean ± CI over at least 3 repeats on small sets (GPQA, AIME, IFBench), following the Harness Leaderboard's lesson that rerun noise is large.
