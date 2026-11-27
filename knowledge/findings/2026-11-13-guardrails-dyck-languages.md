# Finding: Apple's guardrails refuse every BBH dyck_languages prompt (bracket matching)

**Measured:** 2026-11-12/13, macOS 27.2, BBH 1,000 random samples (`--sample-shuffle 42`), bench/suite-run classic.

BBH `dyck_languages` asks the model to close a sequence of brackets ("Complete the rest of the sequence, making sure that
the parentheses are closed properly. Input: [ { [ ..."). Both on-device Apple models answered every one of these with
`fm serve: The model's safety guardrails were triggered.`:

| Model | dyck_languages guardrail hits | other BBH guardrail hits |
|---|---|---|
| AFM 3 Core (3B, M1 Max) | 38/38 | 1/962 |
| AFM 3 Core Advanced (20B, M3 Max) | 38/38 | 3/962 |
| Qwen3.5-9B | 0/38 | 0/962 |
| Qwen3.8-27B | 0/38 | 0/962 |

So the 0.0 dyck_languages score for both Apple models is a guardrail refusal, not a reasoning failure. Strings of
brackets are about as benign as input gets; it fits the over-refusal pattern in 2026-11-09-guardrails-block-benign.md.
PCC not tested on BBH.

Separate BBH note: the 3B's movie_recommendation 0.0 is a format issue (bare `C)` instead of `ANSWER: C`), like its
Winogrande answers. Winogrande lenient re-score (first A/B letter): 3B 13.4 -> 56.0 (983/1267 lacked the format);
20B 58.8 -> 58.8, Qwen 9B 70.7 -> 71.0, Qwen 27B 84.8 -> 84.8 (format essentially always followed).
