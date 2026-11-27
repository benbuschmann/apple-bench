# Prior work: Apple Foundation Models benchmarks, versioning, and the macOS 27 `fm` stack

Research date: 2026-11-09. Machine: Mac15,9 (Apple M3 Max, 128 GB RAM), macOS 27.2 (26B123).

Conventions:
- Every external claim has a URL and the source's publication or retrieval date.
- **[LOCAL]** marks something observed on this machine on 2026-11-09, with the command used.
- **[UNVERIFIED]** marks secondary-source claims I could not confirm against a primary source.
- No score appears here unless a cited page shows it. Where no number exists, the text says so.

---

## TL;DR

1. **No AFM 3 benchmark scores exist publicly** for AFM 3 Core, Core Advanced, Cloud or Cloud Pro, either from Apple or from third parties, as of this search. Apple's June 2026 post promised a tech report "later this summer". I found none on machinelearning.apple.com or arXiv. Apple's only AFM 3 numbers are human-preference win rates.
2. **The most replicable published numbers are all for the earlier generation**, not the model we run:
   - Apple 2025 tech report (on-device about 3B, 2-bit): MMLU 67.85, MMMLU 60.60, MGSM 74.91, IFEval 85.1 at 16 bpw and 82.3 at 2 bpw. Harness: OpenAI simple-evals.
   - Dittmar et al. (TU Darmstadt, WiSec 2026), with code and a raw-result DB, on the 2025 PCC server model `instruct_server_v1`: MMLU 0-shot CoT 77.2, MMLU 5-shot 71.1, MMLU-Pro 0-shot CoT 56.5.
   - `fm-bench` reports performance only, but on the exact model we run (AFM 3 Core Advanced, macOS 27.2 beta).
3. **Versioning.** Apple's official position is that the on-device model "changes when a person updates" the OS: it changed at 26.0, 26.4 and 27.0. Weights ship as UAF MobileAssets (`com_apple_MobileAsset_UAF_FM_GenerativeModels`, hash-named and SIP-protected). There is no public model version string. Usable proxies: OS build, `FoundationModels.framework` CFBundleVersion (2.1.14 here), `GenerativeModels.framework` version (297.12.2.1 here), the asset specifier names, and `contextSize`.
4. **Sizes.**
   - AFM 3 Core: about 3B dense.
   - AFM 3 Core Advanced: 20B total, 1–4B active, sparse IFP experts streamed from flash.
   - AFM 3 Cloud and Cloud Pro: size not disclosed.
   - 2025 AFM-server: size undisclosed, described as "comparable to Llama 4 Scout".

---

## 1. Prior benchmarks

### 1.1 Apple, 2024: "Apple Intelligence Foundation Language Models" (arXiv 2407.21075)
- URL: https://arxiv.org/abs/2407.21075 (v1 July 2024; v2 stamped 27 May 2026). HTML: https://arxiv.org/html/2407.21075
- Models: AFM-on-device, about 3B (2.58B non-embedding plus 0.15B embedding, 49k vocab). AFM-server size is not stated.
- Quantization: 4-bit palettization for projections and 8-bit embeddings, about 3.5 bpw on average (3.7 in production). Rank-16 LoRA adapters.
- Pre-training benchmarks (base models, not instruct):
  - HELM MMLU v1.5.0, 5-shot: on-device **61.4**, server **75.4**.
  - AFM-server on Open LLM Leaderboard v1: MMLU 5-shot **75.3**, GSM8K 5-shot **72.4**, ARC-c 25-shot **69.7**, HellaSwag 10-shot **86.9**, Winogrande 5-shot **79.2**.
  - AFM-server on HELM-Lite v1.5.0: NarrativeQA 77.5, NQ-open 73.8, NQ-closed 43.1, OpenbookQA 89.6, MMLU 67.2, MATH-CoT 55.4, GSM8K 72.3, LegalBench 67.9, MedQA 64.4, WMT14 18.6.
- Post-training (IFEval, AlpacaEval 2.0 LC, Arena-Hard, BFCL, GSM8K 8-shot CoT, MATH 4-shot CoT): numbers appear **only in figures**. I did not extract exact values, so none are quoted. Human side-by-side: on-device wins 47.7% against Phi-3-mini.
- Replicability against our setup is **low**. These are mostly base-model numbers and a different generation. `fm` only exposes the post-trained instruct model.

### 1.2 Apple, 2025: "Apple Intelligence Foundation Language Models Tech Report 2025" (arXiv 2507.13575)
- URLs: https://arxiv.org/abs/2507.13575 (July 2025; v2 dated 26 Aug 2025; a v3 exists at https://arxiv.org/html/2507.13575v3) and https://machinelearning.apple.com/research/apple-foundation-models-tech-report-2025. Companion blog (June 2025): https://machinelearning.apple.com/research/apple-foundation-models-2025-updates
- Models:
  - AFM On-Device: about 3B, with a 300M ViTDet-L vision encoder. Shipped at **2 bpw** via QAT, with 4-bit embeddings and an 8-bit KV cache.
  - AFM Server: a PT-MoE (Parallel-Track MoE), compressed with ASTC to about 3.56 bpw. Exact size undisclosed, described as comparable to Llama 4 Scout.
- Harness: "OpenAI's Simple-Evals", instruct, non-thinking. Evaluation is restricted to languages AFM supports. **Shot count is not stated in the paper.**
  - [UNVERIFIED] simple-evals defaults are 0-shot with its own templates: MMLU uses an "Answer: $LETTER" template and MGSM uses 0-shot CoT. Confirm this against https://github.com/openai/simple-evals before replicating.
- Table 1, on-device versus open models:

| Model | MMLU | MMMLU | MGSM |
|---|---|---|---|
| AFM On-Device | **67.85** | **60.60** | **74.91** |
| Qwen-2.5-3B | 66.37 | 56.53 | 64.80 |
| Qwen-3-4B | 75.10 | 66.52 | 82.97 |
| Gemma-3-4B | 62.81 | 56.71 | 74.74 |
| Gemma-3n-E4B | 57.84 | 50.93 | 77.77 |

- Table 2, server:

| Model | MMLU | MMMLU | MGSM |
|---|---|---|---|
| AFM Server | **80.20** | **74.60** | **87.09** |
| Llama 4 Scout | 84.88 | 80.24 | 90.34 |
| Qwen-3-235B | 87.52 | 82.95 | 92.00 |
| GPT-4o | 85.70 | 84.00 | 90.30 |

- Table 3, effect of compression. "Opt" is the shipped configuration:

| Model | MMLU | IFEval (instruct) | bpw |
|---|---|---|---|
| AFM On-Device | 67.8 | 85.1 | 16 |
| AFM On-Device Opt | **64.4** | **82.3** | 2 |
| AFM Server | 80.0 | 89.1 | 16 |
| AFM Server Opt | 79.2 | 90.2 | 3.6 |

- Notes on the 2025 report:
  - Table 1 (67.85) evidently uses the uncompressed model, and the shipped 2-bit model is 64.4 per Table 3. The paper has small internal inconsistencies: server MMLU is 80.20 in one table and 80.0 in another, and server compression is 3.56 in the text and 3.6 in the table.
  - The 2025 blog post reports compression "regressions" for the on-device model of MGSM about −4.6% and MMLU about +1.5%. That direction conflicts with Table 3 [as reported by search summaries of https://machinelearning.apple.com/research/apple-foundation-models-2025-updates; not re-verified].
- Replicability: **medium**. The benchmarks are public and simple-evals is open source. However, the model generation differs (AFM 2025 versus AFM 3), and we can only reach the post-trained, guardrailed, quantized model.

### 1.3 Apple, 2026: "Introducing the Third Generation of Apple's Foundation Models" (AFM 3)
- URL: https://machinelearning.apple.com/research/introducing-third-generation-of-apple-foundation-models. Published 2026-06-08, updated 2026-09-09; the only change noted is an opt-in data footnote.
- **No standard benchmark scores.** Results are human side-by-side preference only:
  - AFM 3 Core vs 2025 on-device, general text: preferred 45.6% vs 23.3%. Image understanding: preferred in more than 61% of cases where a preference was expressed.
  - AFM 3 Cloud vs 2025 AFM Server, text: preferred 64.7% vs 8.7%. Single-sided scoring: about +36% relative satisfaction and +21% relative instruction following. Image: 37.8% vs 9.6%.
  - AFM 3 Cloud Pro vs AFM 3 Cloud: about +10% text satisfaction, +14% image, +14% math (relative).
  - AFM 3 Core Advanced TTS MOS: 4.15 vs 3.87 general, 4.24 vs 3.82 conversational. Dictation at **1B active**: preferred 44.7% vs 17.6%.
- The page promises "a technical report later this summer" with "updated evaluations and benchmarks". **I found no such report as of 2026-11-09** after searching machinelearning.apple.com, arXiv and news sites. DeepLearning.AI (2026-06-26) also states that no benchmarks were published: https://www.deeplearning.ai/the-batch/large-model-ai-for-apple-devices

### 1.4 Third party: Dittmar, Stephan, Völkl, Hollick, Classen, "Unlocking Apple's Private Cloud Compute" (WiSec 2026)
- Paper: https://arxiv.org/abs/2605.24239 (submitted 2026-05-22). HTML: https://arxiv.org/html/2605.24239v1. DOI: 10.1145/3765613.3811691
- Code and data: https://github.com/mowisec/private-cloud-compute (GPL-3.0). It includes `PCC-Benchmarking/benchmark.db` with every per-question result, plus the MMLU and MMLU-Pro CSVs from Kaggle.
- Model: the PCC server model, identified on-device as `instruct_server_v1.base` / `instruct_server_v1.tokenizer` with the "open-ended tone" setting. This is the **2025-generation AFM-server, not AFM 3 Cloud**. The authors observed the model unchanged from Dec 2025 to early March 2026. Client OS: macOS 15.5 and iOS 26.2. The exact benchmark OS is not stated.
- Access method: private XPC to `privatecloudcomputed`, with TGT/OTT tokens pulled from the keychain. It requires **SIP and AMFI disabled** and uses Frida.
- Results (English only):
  - MMLU 0-shot CoT **77.2%**
  - MMLU 5-shot **71.1%**
  - MMLU-Pro 0-shot CoT **56.5%**
- The 5-shot result is "noticeably below" Apple's reported numbers. The authors attribute the gap to dataset variant, prompting, configuration, or a different model.
- Failure modes on MMLU-Pro: no answer, multiple answers, infinite reasoning loops (median RTT about 22.4 s), and garbled output.
- Quota observations: one TGT covers about 1,000 requests per day before a hard limit. About 400 consecutive requests per day can deactivate a TGT for 1–2 months.
- Replicability: **high for methodology**, because code, prompts, datasets and raw outputs are all public. We can reproduce the prompt formats against `fm --model pcc` (now AFM 3 Cloud, via a supported path) without their hacks, but the **PCC daily quota** will limit a full MMLU run of 14k questions.

### 1.5 Third party: `fm-bench` (dvnold)
- URL: https://github.com/dvnold/fm-bench (undated example run; v0.8.0).
- Measures **performance only**, no accuracy: TTFT, end-to-end latency, TPOT, prefill and decode tokens/s, RPS, chunk timing, success rate, and output-hash repeatability.
- Example run: macOS 27.2 (26B5091g, a beta), Apple **M5 Pro**, model `system` reported as **"AFM 3 Core Advanced"**, standard profile with 3 prompts, 3 runs, concurrency 1, streaming. Results:
  - TTFT 620 ms
  - E2E 687 ms, P95 1.43 s
  - 40.6 user tok/s, 78.1 decode tok/s, 40.7 prefill tok/s
  - 100% repeatability
- Replicability: **high**, since it is the same model family and OS line. Our hardware differs (M3 Max).

### 1.6 Other third-party material (no accuracy numbers found)
- **apfel** (Arthur-Ficial) is a Swift CLI and OpenAI-compatible server for the on-device model on macOS 26: https://github.com/Arthur-Ficial/apfel (README: https://cdn.jsdelivr.net/gh/arthur-ficial/apfel@main/README.md). It states a 4096-token context on macOS 26. A review measured latency only, apfel v0.9.4 on an M1 Air: https://cbuctok.github.io/digitaliziran.si/2026/04/09/testing-apples-on-device-llm-apfel-review (2026-04-09). **No MMLU/GSM8K-style scores.**
- **afm / maclocal-api** (scouzi1966) is a Swift OpenAI-compatible server for Apple FM plus MLX, published on PyPI as `macafm`: https://pypi.org/project/macafm/. Its benchmark harness is for concurrency and throughput and defaults to MLX Qwen. **No AFM accuracy scores found.**
- **fm-guide** (llostinthesauce): https://github.com/llostinthesauce/fm-guide. Tested 2026-09-06 on macOS 27.0 (26A5425a) with FoundationModels 2.0.68.
  - 8,192 context, of which about 54 tokens are a hidden system prompt, leaving 8,132 for the prompt.
  - 42–46 tok/s decode, 1,000–1,900 tok/s prefill.
  - `fm serve` accepts `max_tokens` but **ignores** it. `stop`, `n` and `reasoning_effort` return HTTP 400.
  - `temperature: 0` is deterministic.
  - Tool calling was broken on 2.0.68.
  - `fm respond --schema` needs `x-order`.
- **modelfit.io** article: https://modelfit.io/blog/macos-27-fm-cli-local-model-terminal/. It cites a 4,096-token limit, measured by clews.id.au on macOS 27.0 26A428, where about 3,950 tokens failed. This likely reflects an **AFM 3 Core (non-Advanced) device**; see §3.
- **evanwtf/local-llm #630** (2026-09-21) is a plan to evaluate `fm` as a coding backend. It contains no results: https://github.com/evanwtf/local-llm/issues/630
- I found **no lm-eval-harness or inspect-ai adapter** for Apple FM, and no Reddit r/LocalLLaMA or HN threads with accuracy numbers, after multiple searches on 2026-11-09. Apple's own guidance is to use the Evaluations framework (Xcode 27) or the Python SDK with an LLM judge (WWDC26 session 334: https://developer.apple.com/videos/play/wwdc2026/334/).
- An X post (2025-07-17) amplifying Apple's 2025 numbers: https://x.com/LeakerApple/status/1946000652750221530. It is not an independent run.

---

## 2. Versioning and checkpoints

### 2.1 What Apple says
- Model changes are tied to OS updates. The Foundation Models updates log (https://developer.apple.com/documentation/updates/foundationmodels.md) says:
  - **Feb 2026:** "the model changes when a person updates to iOS 26.4 … macOS 26.4 … test your prompts with the new model … update and maintain prompts for each model version."
  - **June 2026:** "the model changes when a person updates to iOS 27, iPadOS 27, macOS 27".
  - The same 26.4 statement appears in the developer newsletter: https://developer.apple.com/hello/march26
- The Apple article "Updating prompts for new model versions" recommends **OS availability checks (`#available`) to version prompts**. That makes the OS version Apple's official proxy for the model version: https://developer.apple.com/tutorials/data/documentation/foundationmodels/updating-prompts-for-new-model-versions.md
- Adapters are locked to one model version. "Each adapter is compatible with a single specific system model version". The toolkit history shows Beta 0.2.0 "Updates for new base model version" within the 26 betas, and toolkit 26.0.0 is "not compatible with … 27 and later": https://developer.apple.com/apple-intelligence/foundation-models-adapter/ (retrieved 2026-11-09). A forum report says the framework checks a "base model signature" at load time and that the signature is not exposed: https://developer.apple.com/forums/topics/machine-learning-and-ai/machine-learning-and-ai-foundation-models
- **I found no Apple statement that the on-device LLM updates independently of OS updates.** Apple has said "Foundation Models framework utilities" (a Swift package) update between OS releases, but that package is code, not weights (WWDC26 session 241: https://developer.apple.com/videos/play/wwdc2026/241/).
- PCC models can change server-side without notice. Dittmar et al. saw no change Dec 2025 to Mar 2026, despite the January 2026 announcement of a new model ([arXiv 2605.24239](https://arxiv.org/html/2605.24239v1)).

### 2.2 On-disk evidence
- [LOCAL] Model assets live under `/System/Library/AssetsV2/com_apple_MobileAsset_UAF_FM_GenerativeModels/purpose_auto/<sha1>.asset`. Siblings include `UAF_FM_Overrides`, `UAF_FM_Visual` and `UAF_FM_CodeLM` (the guardrail), among others. The directory is **not readable** ("Operation not permitted"), even though it is world-readable by mode. It is TCC/SIP-protected. The Apple Wiki documents the same layout: https://theapplewiki.com/wiki/Apple_Intelligence (403 to WebFetch; content via search summary, **[UNVERIFIED]**).
- [LOCAL] The readable log `/System/Library/AssetsV2/history/MAAutoAsset_Atomic_History_*.log` lists the **`com.apple.modelcatalog`** atomic set: 224 asset specifiers under domain `com.apple.UnifiedAssetFramework`. The full list is saved at `knowledge/modelcatalog-specifiers-2026-11-09.txt`. Relevant specifiers:
  - `com.apple.fm.language.instruct_3b.base.generic_sparse` and `…base.draft.generic_sparse` (a draft model, probably for speculative decoding **[UNVERIFIED interpretation]**)
  - `com.apple.fm.language.instruct_3b.fm_api_generic_1b.generic_sparse`, `…fm_api_generic_2b…`, `…fm_api_generic_3b…`, `…fm_api_generic_legacy…`, `…fm_api_generic.draft…`. These are likely the Foundation Models API adapters or configurations at 1B, 2B and 3B active, which matches Core Advanced's "1–4B active" elasticity. **[UNVERIFIED interpretation]**
  - `com.apple.fm.language.instruct_3b.fm_api_content_tagger.adapter_metadata_override.generic_sparse` (the `--use-case content-tagging` adapter)
  - `com.apple.fm.language.instruct_300m.*` (safety, guard and classifier models), `instruct_85m`, `instruct_9m`
  - `com.apple.fm.speech.tokenizer_v1.generic_sparse`
  - `com.apple.gm.server.instruct_server_v1.*` and `instruct_server_small.*` (server-side adapter and config descriptors). The server base name is still `instruct_server_v1`, the same name Dittmar et al. saw for the 2025 server.
  - `com.apple.fm.generativemodels.uaf.metadata` (probably carries versions but is unreadable)
- Naming history:
  - macOS 15.1 (2024) used specifiers such as `com.apple.fm.language.instruct_3b.summarization.generic`: https://swiftly-detecting.notion.site/A-Brief-Look-at-Apple-Intelligence-Prompts-3bd90489310148df85fa02e05ca3cf76
  - On 27.2 the suffix is **`generic_sparse`**, consistent with the sparse Core Advanced model. "instruct_3b" persists as a legacy family name. **[UNVERIFIED interpretation]**
- [LOCAL] Asset lifecycle evidence:
  - The OS was installed 2026-10-22 (`SystemVersion.plist` mtime).
  - On 2026-10-21 the error log records `RECLAIMED_ASSET` of old `FM_GenerativeModels` assets.
  - The modelcatalog set does a daily server lookup (`SET_CONFIG_LOOKUP_RESPONSE … fromPallas:0103`; Pallas is Apple's asset catalog server).
  - So assets *could* be re-vended from the server between OS updates. I saw no evidence that this happened, and Apple has not said so.
- [LOCAL] `/usr/bin/modelcatalogdump` exists. Its help strings mention "AFM + ADM Subscriptions", `--resource`, `--resource-bundle`, `--use-case` and `--verbose`. From this sandboxed agent shell it hung or printed nothing. **Try it from Terminal.app**; PCC similarly says "not available in this context. Please use the Terminal app." For example: `modelcatalogdump --verbose` or `modelcatalogdump --resource com.apple.fm.language.instruct_3b.base.generic_sparse`.
- [LOCAL] Version proxies to record with every benchmark run:
  - `sw_vers`: 27.2 / 26B123.
  - `FoundationModels.framework` CFBundleVersion **2.1.14**. fm-guide reported 2.0.68 on 27.0 26A5425a.
  - `GenerativeModels.framework` **297.12.2.1**, `ModelCatalog.framework` **308.12**.
  - `fm models` → "system (AFM 3 Core Advanced)".
  - `SystemLanguageModel.default.contextSize` → **8192**.
  - A SHA-1 listing of the asset directory names, if readable from Terminal or with Full Disk Access **[untested]**.
  - `fm serve` `/v1/models` returns only ids `system`/`pcc` with no version.

### 2.3 Model names and sizes

| Name | Where | Size | Source |
|---|---|---|---|
| AFM-on-device (2024) | device | ~3B (2.58B + 0.15B emb) | arXiv 2407.21075 |
| AFM-server (2024) | PCC | undisclosed | same |
| AFM On-Device (2025) | device | ~3B, 2-bit QAT | arXiv 2507.13575 |
| AFM Server (2025), PT-MoE, `instruct_server_v1` | PCC | undisclosed ("comparable to Llama 4 Scout") | same; arXiv 2605.24239 |
| (26.4 model update, Feb 2026) | device | not stated | developer.apple.com updates log |
| **AFM 3 Core** | device | ~3B dense | Apple MLR 2026-06-08 |
| **AFM 3 Core Advanced** | device (newer hardware) | **20B total, 1–4B active**, sparse IFP, experts paged from NAND | Apple MLR 2026-06-08; DeepLearning.AI 2026-06-26 |
| AFM 3 Cloud | PCC (Apple silicon) | undisclosed | Apple MLR |
| ADM 3 Cloud (Image) | PCC | undisclosed (diffusion) | Apple MLR |
| AFM 3 Cloud Pro | PCC on NVIDIA GPUs in Google Cloud | undisclosed | Apple MLR; 9to5Mac 2026-06-11 https://9to5mac.com/2026/06/11/apples-new-foundation-models-explained-on-device-ai-cloud-ai-and-everything-in-between/ |

- AFM 3 is "distilled from" Gemini under a January 2026 Apple–Google agreement ("distillation-based, not a wholesale adoption of Gemini", per Amar Subramanya): DeepLearning.AI, 2026-06-26.
- Core Advanced device eligibility [UNVERIFIED, secondary]: iPhone 17 Pro, Pro Max and Air (12 GB), plus M3-or-later Macs and iPads with 12 GB or more. Sources: https://tech.yahoo.com/ai/apple-intelligence/articles/only-3-iphones-getting-best-123458673.html, https://zenn.dev/pochimutech/articles/6a7db91e2b4632, https://x.com/Nao_9615/status/2064306917972013406. [LOCAL] is consistent with this: an M3 Max reports Core Advanced.
- **Which model does `fm --model pcc` hit?** Apple says the PCC model is "the very same one that powers many of the Apple Intelligence features" and is "much bigger" than on-device (session 241). Apple does not say whether developer PCC is AFM 3 Cloud or Cloud Pro. **[UNKNOWN]** It is presumably AFM 3 Cloud.

---

## 3. What macOS 27 / the `fm` CLI exposes

### Sources
- WWDC26 session 241, "What's new in the Foundation Models framework": https://developer.apple.com/videos/play/wwdc2026/241/
- Session 319, "Build with the new Apple Foundation Model on Private Cloud Compute": https://developer.apple.com/videos/play/wwdc2026/319/
- Session 334, "Build AI-powered scripts with the fm CLI and Python SDK": https://developer.apple.com/videos/play/wwdc2026/334/
- Session 339, "Bring an LLM provider…": https://developer.apple.com/videos/play/wwdc2026/339/
- All are from June 2026.

### Context windows
- **On-device** reports 8192 on this machine: [LOCAL] `SystemLanguageModel.default.contextSize` → 8192. Apple's session 319 code comment reads "4096 on 26.0 / 8192 on 27.0 (newer devices)", and the narration says "4k". Session 241 shows `// 8192`.
- **Implication:** devices on AFM 3 Core (non-Advanced) likely remain at 4096. Third-party "4096 on macOS 27" reports (modelfit/clews) are probably from such devices **[UNVERIFIED]**.
- The 4096 figure in TN3193 and in `knowledge/benchmarks-and-harnesses.md` is out of date for this Mac.
- **PCC** has 32,768 tokens. Reasoning tokens count against it (session 319).

### Reasoning
- PCC only: `ContextOptions(reasoningLevel: .light | .moderate | .deep)`.
- The on-device model does not reason (session 319).
- Through `fm serve`, `reasoning_effort` returns 400 per fm-guide on 27.0 **[re-test on 27.2]**.

### Quotas and eligibility
- PCC has a per-user daily limit counted against the iCloud account, and the limit is higher with iCloud+. No numbers are published.
- Apps are free if they have under 2M first-time downloads, the developer applies, and the app has the entitlement.
- APIs: `model.quotaUsage.status`, `isApproachingLimit`, `isLimitReached`.
- On-device has no limit (sessions 241 and 319).
- `fm quota-usage` exists. [LOCAL] It returned "PCC: unavailable (Private Cloud Compute is not available in this context. Please use the Terminal app.)" from this agent shell. **PCC benchmarking must run from Terminal.app.** fm-bench notes the same restriction.

### Other framework features
- Image input on-device, with arbitrary size.
- `OCRTool` and `BarcodeReaderTool`.
- `response.usage` gives input, cached, output and reasoning token counts.
- The `LanguageModel` protocol, with `CoreAILanguageModel` and `MLXLanguageModel`. Anthropic and Google Swift packages are announced.
- DynamicProfile.
- Evaluations framework (Xcode 27).
- Python SDK `apple_fm_sdk` (https://github.com/apple/python-apple-fm-sdk; on-device only per the session).

### `fm` CLI on 27.2 [LOCAL, `fm --help` and subcommand help]
- Commands: `chat`, `config` (`~/.fm/config.json`), `count-tokens` (on-device only), `license`, `models`, `quota-usage`, `respond`, `schema`, `serve`.
- `fm respond` flags:
  - `-m system|pcc`, `--model-provider`
  - `-i` (instructions), `--schema`, `--image`/`--label`, `--tool barcode|ocr`
  - `--resume`/`--save-transcript`
  - `-g/--greedy`, `--[no-]stream`, `-v`
  - system-only: `--use-case general|content-tagging`, `--guardrails default|permissive-content-transformations`
  - There is **no temperature or seed flag** on the CLI. `--greedy` is the deterministic option.
- `fm serve`: `--host`/`--port` or `--socket`. Endpoints are `GET /health`, `GET /v1/models` (returns `system`, `pcc`) and `POST /v1/chat/completions`.
  - [LOCAL] A request **without** `"stream"` returned an SSE stream. Set `"stream": false` explicitly in the harness and verify.
  - fm-guide says the default port is 1976. `--help` shows 1976 only as an example.
- `fm license` must be accepted first (`sudo fm license` per fm-guide).

---

## 4. Replication recommendations (for our harness)

1. **simple-evals MMLU (0-shot) + MGSM + IFEval** on `system`. Report against the 2025 numbers: 67.85 / 74.91 / 85.1 for 16 bpw, and 64.4 MMLU / 82.3 IFEval for 2 bpw. Use temperature 0 or `--greedy`. Record guardrail refusals as a separate category.
2. **MMLU 0-shot CoT, MMLU 5-shot and MMLU-Pro 0-shot CoT** using the exact prompts in `mowisec/private-cloud-compute`. Compare `pcc` against 77.2 / 71.1 / 56.5 (2025 server) and also run `system`. Budget for the PCC daily quota by subsampling, and run from Terminal.app.
3. **fm-bench** performance profile, to compare with M5 Pro 27.2-beta numbers.
4. Stamp every result with: `sw_vers`, FoundationModels 2.1.14, GenerativeModels 297.12.2.1, the `fm models` string, `contextSize`, and if obtainable the `modelcatalogdump` output from Terminal.

## 5. Open questions / not found
- No AFM 3 tech report or benchmark numbers were found as of 2026-11-09.
- No public model version string for on-device weights. The asset hashes and `uaf.metadata` are unreadable without elevated access.
- It is unknown whether developer PCC is AFM 3 Cloud or Cloud Pro.
- PCC daily quota numbers have not been published.
- No third-party accuracy evals of AFM 3 Core or Core Advanced exist on Artificial Analysis, Arena, HF or Reddit, per search.
