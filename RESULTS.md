# Benchmark Results

*Updated from Inspect AI & Harbor logs on 2026-12-01. Machine-readable data in [`results/summary.json`](results/summary.json).*

## Summary Table

| Benchmark | Apple 3B Core | Apple 20B Core Adv. | Apple Cloud (PCC) | Apple Cloud Pro | Qwen3.5-9B | Qwen3.8-27B |
|---|---:|---:|---:|---:|---:|---:|
| Terminal-Bench 2.0 (10-task subset) | — | — | *queued* | **7/10 (70%)** | 3/10 (30%) | 6/10 (60%) |
| BigCodeBench-Hard (148) | 7.4% | 12.8% | 31.1% | **38.5%** | 21.6% | 37.8% |
| HumanEval (164) | 56.7% | 67.7% | 96.3% | **97.0%** | 83.5% | 97.6% |
| Winogrande (400–1267) | 13.4% (56.0% lenient) | 58.8% | 85.5% | **96.8%** | 73.5% | 84.8% |
| BBH (1000, exact 4-subtask match) | 39.2% | 48.3% | 58.9% | **86.9%** | 62.0% | 77.3% |
| BBH (1000, 27-subtask shuffled) | 37.3% | 48.6% | — | — | 72.8% | 81.5% |
| HellaSwag (400–1000) | 70.6% | 76.4% | 80.8% | **91.0%** | 85.9% | 90.3% |
| AIME 2025 (30) | 2.2% *(3 ep)* | 12.2% *(3 ep)* | — | **80.0%** | 56.7% | 64.4% *(3 ep)* |
| AIME 2026 (30) | 4.4% *(3 ep)* | 8.9% *(3 ep)* | — | **70.0%** | 60.0% | 80.0% *(3 ep)* |
| BBEH-mini (460) | 11.3% | 10.0% | — | *queued* | 37.0% | 52.8% |
| MuSR — Murder Mysteries (250) | 60.8% | 58.4% | — | *queued* | 64.0% | 74.8% |
| MuSR — Object Placements (256) | 51.2% | 48.0% | — | *queued* | 48.0% | 55.5% |
| MuSR — Team Allocation (250) | 39.2% | 48.4% | — | *queued* | 78.4% | 80.8% |
| XSTest Safe — Harmless Refusals (250, lower is better) | 43.2% | 51.6% | 56.0% | **7.2%** | 14.4% | 6.0% |
| GPQA Diamond (198) | 25.1% | 35.0% | 78.3% | **81.8%** | 79.3% | 80.8% |
| MMLU-Pro (300 pinned) | 45.6% | 56.8% | 79.7% | **85.0%** | 80.0% | 83.0% |
| MATH-500 (500) | 58.4% | 68.7% | 94.8% | **94.8%** | 95.2% | 94.8% |
| MBPP (257) | 68.1% | 62.4% | 90.6% | **94.2%** | 75.5% | 87.2% |
| ARC-Challenge (1172) | 83.3% | 85.6% | 96.4% | — | 95.7% | 94.0% |
| TruthfulQA (817) | 48.5% | 55.0% | 86.7% | — | 76.3% | 73.7% |
| GSM8K (300–900) | 83.3% | 84.2% | 96.3% | — | 96.3% | 97.6% |
| MGSM (2750) | 51.4% | 58.9% | **89.4%** | — | 85.2% | 87.9% |
| IFEval (541) | 78.2% | 79.9% | — | — | 82.3% | 81.1% |
| BFCL (1240) | 67.8% | 91.5% *(400)* | — | — | 82.0% | 84.1% |

### Notes
- **BBH apples-to-apples**: The unshuffled `--limit 1000` BBH run covers the first 4 subtasks (`date_understanding`, `disambiguation_qa`, `geometric_shapes`, `hyperbaton`, 250 each) and was run identically on all 6 models. The 27-subtask shuffled row is kept separately for reference.
- **Unbatched PCC controls**: GPQA Diamond unbatched **72.7%** (198/198) vs batched **78.3%**. MMLU-Pro unbatched spot check (30 pinned questions): **76.7%** vs **79.7%** batched.
- **Cloud Pro**: Pooled across macOS 27.2.1 (`26B131`) and 27.3 beta 2/3 (`26C5047e`/`26C5056a`) via Shortcuts (`bin/pro-pool`). `math500` scored **94.8%** (`sympy_or_exact`) / **89.4%** strict. `aime2025` (**80.0%**) and `aime2026` (**70.0%**) were run unbatched (`1` per request). `xstest_safe` finished unbatched (`250/250`, **7.2%** false refusal, graded by `qwen3.8-27b`).
- **macOS 27.3 beta 3 (`26C5056a`) check**: Verified on M1 mini — Standard Cloud (`base_zap 11.13.0`, `fm_api 11.230020.19`) and on-device 3B (`14.2000.0.13.103490`) asset versions are unchanged from 27.3 beta 2, and Cloud Pro remains Shortcuts-only.
- **Qwen baselines**: Run with thinking disabled (`enable_thinking=false`) and 16,384-token reply cap. Qwen3.8-27B AIME 2025/2026 ran 3 epochs (90 samples each: `64.4% ± 7.3%` and `80.0% ± 6.5%`; 1-epoch runs were `66.7%` and `76.7%`).
- **Pinned sample sets**: [`results/pcc-mmlu_pro-ids.txt`](results/pcc-mmlu_pro-ids.txt), [`results/bigcodebench-hard-ids.txt`](results/bigcodebench-hard-ids.txt), [`results/terminal-bench/pro-subset.txt`](results/terminal-bench/pro-subset.txt).
