"""MATH-500 (HuggingFaceH4/MATH-500): the fixed 500-problem subset most model cards report.

inspect_evals' `math` with `--limit 500` takes a *random, unseeded* 500 of the 5,000 test problems, so two models
would see different questions. This task uses the standard fixed subset instead, with inspect_evals.math's own
solver (zero-shot, answer on a final "ANSWER:" line) and its two rule-based scorers (exact match after
normalisation, and sympy equivalence). The model-graded `expression_equivalance` scorer is left out on purpose:
by default it uses the model under test as its own grader.

    inspect eval bench/tasks/math500.py --model <model>
"""
from typing import Any

from inspect_ai import Task, task
from inspect_ai.dataset import Sample, hf_dataset
from inspect_ai.model import GenerateConfig
from inspect_ai.scorer import Scorer, Target, accuracy, scorer, stderr
from inspect_ai.solver import TaskState
from inspect_evals.math.math import expression_exact_match, expression_exact_match_sympy, math_solver


def record_to_sample(r: dict[str, Any]) -> Sample:
    return Sample(id=r["unique_id"], input=r["problem"], target=r["answer"],
                  metadata={"level": str(r["level"]), "subject": r["subject"].lower(), "solution": r["solution"]})


@scorer(metrics=[accuracy(), stderr()])
def sympy_or_exact() -> Scorer:
    """inspect_evals' sympy-equivalence scorer, falling back to its normalised exact match when sympy cannot
    parse the target (e.g. tuples like \\left(3,\\frac{\\pi}{2}\\right)) instead of erroring the sample."""
    sym, exact = expression_exact_match_sympy(), expression_exact_match()

    async def score(state: TaskState, target: Target):
        try:
            return await sym(state, target)
        except Exception:
            return await exact(state, target)
    return score


@task
def math500() -> Task:
    return Task(
        dataset=hf_dataset("HuggingFaceH4/MATH-500", split="test", sample_fields=record_to_sample),
        solver=math_solver(fewshot=0, fewshot_seed=42),
        scorer=[sympy_or_exact(), expression_exact_match()],
        config=GenerateConfig(temperature=0.5),  # same as inspect_evals.math
    )
