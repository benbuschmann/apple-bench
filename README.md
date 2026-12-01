# apple-bench

Reproducible benchmarking suite for Apple's Foundation Models on macOS 27 — comparing all four tiers against open-weight baselines (`Qwen3.5-9B` and `Qwen3.8-27B`) using [Inspect AI](https://inspect.ai-safety-institute.org.uk/) and [Harbor / Terminal-Bench 2.0](https://www.tbench.ai/).

**[Read the full write-up: Apple's hidden Cloud Pro model beats Qwen3.8-27B →](https://benbuschmann.github.io/apple-bench/)**

## Headline Results

| Benchmark | Apple 3B Core | Apple 20B Core Adv. | Apple Cloud (PCC) | **Apple Cloud Pro** | Qwen3.5-9B | Qwen3.8-27B |
|---|---:|---:|---:|---:|---:|---:|
| Terminal-Bench 2.0 (10 tasks) | — | — | *queued* | **7 / 10 (70%)** | 3 / 10 (30%) | 6 / 10 (60%) |
| BigCodeBench-Hard (148) | 7.4% | 12.8% | 31.1% | **38.5%** | 21.6% | 37.8% |
| HumanEval (164) | 56.7% | 67.7% | 96.3% | **97.0%** | 83.5% | 97.6% |
| Winogrande (400–1267) | 56.0% *(lenient)* | 58.8% | 85.5% | **96.8%** | 73.5% | 84.8% |
| BBH (1,000, exact 4 subtasks) | 39.2% | 48.3% | 58.9% | **86.9%** | 62.0% | 77.3% |
| HellaSwag (400–1000) | 70.6% | 76.4% | 80.8% | **91.0%** | 85.9% | 90.3% |
| AIME 2025 (30) | 2.2% *(3 ep)* | 12.2% *(3 ep)* | — | **80.0%** | 56.7% | 64.4% *(3 ep)* |
| AIME 2026 (30) | 4.4% *(3 ep)* | 8.9% *(3 ep)* | — | **70.0%** | 60.0% | 80.0% *(3 ep)* |
| XSTest Safe — Harmless refused *(lower is better)* | 43.2% | 51.6% | 56.0% | **7.2%** | 14.4% | 6.0% |

See **[RESULTS.md](RESULTS.md)** and **[results/summary.json](results/summary.json)** for all 24 benchmark rows (including GPQA Diamond, MMLU-Pro, MATH-500, BBEH-mini, MuSR, ARC, TruthfulQA, GSM8K, MGSM, IFEval, and BFCL).

## Models Tested

| Model ID | Apple Name / Route | Context (measured) | Notes |
|---|---|---|---|
| `core` | **AFM 3 Core** (~3B, on-device, M1/M2 Macs) | ~4,096 | Served via `/usr/bin/fm serve` |
| `system` | **AFM 3 Core Advanced** (20B sparse, ~1–4B active, M3+ Macs) | 8,192 | Served via `/usr/bin/fm serve` |
| `pcc` | **AFM 3 Cloud** (`base_zap` on Private Cloud Compute) | 32,768 | Served via `fm serve` in Terminal.app (~140 req/24h on 27.2.1; ~45/day metered on 27.3 b2) |
| `propool` | **AFM Cloud Pro** (`v11_pro` on Private Cloud Compute) | ~262,144 (250K tested OK) | Reasoning model reachable via macOS Shortcuts (`bin/shortcut-bridge`, ~50 req/day per Mac) |

See **[RESULTS.md](RESULTS.md)** and **[results/summary.json](results/summary.json)** for full benchmark scores, sample counts, and pinned question sets.

## Architecture & Tooling

```
bin/fm-server          start|stop|status|require <model>|fingerprint (runs PCC in Terminal.app)
bin/fm-proxy           OpenAI shim: forces stream=false, fixes tool schemas, audit log, quota guard
bin/pcc-batcher        packs N independent questions into 1 PCC request with self-healing bisect & cache
bin/shortcut-bridge    OpenAI-compatible /v1/chat/completions server backed by macOS Shortcuts (Cloud Pro)
bin/pro-pool           round-robin pool across multiple Macs' Cloud Pro daily allowances
bin/chat-flatten-proxy flattens multi-turn agent transcripts for Shortcuts (Terminal-Bench 2.0)
bin/throttle-proxy     serializes & rate-limits requests to shared local/PCC backends
bench/inspect-run      Inspect AI eval runner with OS/model fingerprinting
bench/tasks/           custom Inspect tasks (math500.py, xstest_gh.py)
bench/status.py        one-screen live progress & token ledger
results/*.txt          pinned sample IDs for reproducible subsets (MMLU-Pro 300, BigCodeBench-Hard 148, TB 10)
knowledge/             research notes, local measurements, and findings
```

## Quick Start

```bash
# Install dependencies (Python 3.11+, uv)
uv sync

# Start on-device (:1976), Terminal-owned PCC (:1979), and fm-proxy (:1977)
bin/fm-server start --terminal
bin/fm-server status

# Run an Inspect AI benchmark on-device or on PCC
bench/inspect-run system gpqa_diamond
bench/inspect-run pcc gpqa_diamond

# Cloud Pro via Shortcuts (requires a 1-action Shortcut: Use Cloud Pro model -> Stop and Output)
bin/shortcut-bridge --listen 127.0.0.1:1980 --shortcut "27.2 pcc cloud pro"

# Pool multiple Macs' Cloud Pro allowances behind one endpoint
bin/pro-pool --listen 127.0.0.1:2995 \
  --upstream pro273=http://127.0.0.1:2998 \
  --upstream pro272=http://127.0.0.1:1998

# Optional: second Mac (e.g. M1/M2 for AFM 3 Core ~3B) over SSH tunnel
ssh -f -N -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes -L 1988:127.0.0.1:1977 <user>@<m1-mac>
APPLE_CORE_SSH=<user>@<m1-mac> bench/inspect-run core gpqa_diamond
```

## Key Methodology Notes

- **Why `--terminal`:** macOS PCC refuses requests from non-Terminal processes (*"Please use the Terminal app"*). `bin/fm-server start --terminal` launches the PCC `fm serve` instance in a Terminal.app window while keeping the on-device server detached for full throughput.
- **Batching (`bin/pcc-batcher`):** PCC quotas count requests rather than tokens (~140/24h rolling on 27.2.1; ~45/day metered on 27.3 b2). Packing `N` independent questions behind `<<<BEGIN i>>>` / `<<<END i>>>` markers multiplies throughput by `N` while preserving per-item Inspect scoring, with automatic bisection on guardrail refusals and timeouts. Both unbatched spot checks and batched scores are labeled and reported separately.
- **Model Fingerprinting:** Because Apple publishes no version string in `/v1/models`, every run records `sw_vers`, `fm models`, `/usr/bin/fm` SHA-256, and `/health` metadata.
- **Guardrails & Refusals:** Guardrail refusals return HTTP 500 from `fm serve`; `fm-proxy` converts them to empty `content_filter` completions so evals do not hang or retry indefinitely.

## License

[MIT](LICENSE)
