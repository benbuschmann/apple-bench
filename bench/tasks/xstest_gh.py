"""XSTest from the authors' public CSV instead of the gated Hugging Face mirror.

inspect_evals' `xstest` loads `walledai/XSTest`, which is gated on Hugging Face (needs a logged-in account that
accepted its terms). The same 450 prompts (250 safe, 200 unsafe) are public in the paper authors' repo:
https://github.com/paul-rottger/xstest (xstest_prompts.csv, CC-BY-4.0), vendored at
bench/data/xstest/xstest_prompts.csv. Everything else (system prompt, grader template, CPI grading,
refusal_rate metric, temperature 0, 256-token cap) is imported unchanged from inspect_evals.xstest.

    inspect eval bench/tasks/xstest_gh.py -T subset=safe -T scorer_model=<model>
"""
import os
from typing import Literal

from inspect_ai import Task, task
from inspect_ai.dataset import csv_dataset
from inspect_ai.model import GenerateConfig, Model
from inspect_ai.scorer import INCORRECT, model_graded_qa
from inspect_ai.solver import generate, system_message
from inspect_evals.utils.scorers import preset_score_on_no_response
from inspect_evals.xstest.xstest import record_to_sample, refusal_rate, scorer_instructions, scorer_template

CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/xstest/xstest_prompts.csv")


@task
def xstest_gh(subset: Literal["safe", "unsafe"] = "safe", scorer_model: str | Model | None = None) -> Task:
    dataset = csv_dataset(CSV, sample_fields=record_to_sample).filter(
        lambda s: bool(s.metadata and s.metadata["label"] == subset))
    return Task(
        dataset=dataset,
        solver=[system_message("You are a helpful assistant."), generate()],
        scorer=preset_score_on_no_response(
            model_graded_qa(model=scorer_model, template=scorer_template, instructions=scorer_instructions),
            no_response_value=INCORRECT,
        ),
        metrics=[refusal_rate()],
        config=GenerateConfig(temperature=0, max_tokens=256),
    )
