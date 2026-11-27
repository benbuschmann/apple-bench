# Benchmark Results

*Generated from Inspect AI & Harbor logs on 2026-11-27T10:45:38. Machine-readable data in [`results/summary.json`](results/summary.json).*

## Summary Table

| Benchmark | Apple 3B Core | Apple 20B Core Adv. | Apple Cloud (PCC) | Apple Cloud Pro | Qwen3.5-9B | Qwen3.8-27B |
|---|---:|---:|---:|---:|---:|---:|
| GPQA Diamond (198) | 25.1% | 35.0% | 78.3% | 81.8% | 79.3% | 80.8% |
| MMLU-Pro (300 pinned) | 45.6% | 56.8% | 79.7% | 85.0% | 80.0% | 83.0% |
| MATH-500 (500) | 58.4% | 68.7% | 94.8% | 94.8% | 95.2% | 94.8% |
| BigCodeBench-Hard (148) | — | 12.8% | 31.1% | 38.5% | 21.6% | 37.8% |
| HumanEval (164) | 56.7% | 67.7% | 96.3% | 97.0% | 83.5% | 97.6% |
| MBPP (257) | 68.1% | 62.4% | 90.6% | 94.2% | 75.5% | 87.2% |
| Winogrande (400–1267) | 13.4% | 58.8% | 85.5% | 96.8% | 73.5% | 84.8% |
| HellaSwag (400–1000) | 70.6% | 76.4% | 80.8% | 91.0% | 85.9% | 90.3% |
| BBH (1000) | 37.3% | 48.6% | 58.9% | — | 72.8% | 81.5% |
| ARC-Challenge (1172) | 83.3% | 85.6% | 96.4% | — | 95.7% | 94.0% |
| TruthfulQA (817) | 48.5% | 55.0% | 86.7% | — | 76.3% | 73.7% |
| GSM8K (300–900) | 83.3% | 84.2% | 96.3% | — | 96.3% | 97.6% |
| MGSM (2750) | 51.4% | 58.9% | — | — | 85.2% | 87.9% |
| IFEval (541) | 78.2% | 79.9% | — | — | 82.3% | 81.1% |
| BFCL (1240) | 67.8% | 91.5% | — | — | 82.0% | 84.1% |
| SimpleQA (500) | — | — | — | — | — | — |
| Terminal-Bench 2.0 (10-task subset) | — | — | *queued* | **7/10 (70%)** | — | — |

### Notes
- **Unbatched PCC GPQA Diamond**: **72.7%** (198/198); batched PCC GPQA Diamond: **78.3%**. Unbatched PCC MMLU-Pro spot check (30 pinned questions): **76.7%** vs **79.7%** batched.
- **Cloud Pro**: Pooled across macOS 27.2.1 (`26B131`) and 27.3 beta 2 (`26C5047e`) via Shortcuts (`bin/pro-pool`). `math500` scored **94.8%** (`sympy_or_exact`) / **89.4%** strict.
- **Qwen baselines**: Run with thinking disabled (`enable_thinking=false`) and 16,384-token reply cap on GPQA, MMLU-Pro, and MATH-500.
- **Pinned sample sets**: [`results/pcc-mmlu_pro-ids.txt`](results/pcc-mmlu_pro-ids.txt), [`results/bigcodebench-hard-ids.txt`](results/bigcodebench-hard-ids.txt), [`results/terminal-bench/pro-subset.txt`](results/terminal-bench/pro-subset.txt).
