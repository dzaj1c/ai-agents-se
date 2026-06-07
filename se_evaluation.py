"""
se_evaluation.py — AI-Agent Social Engineering Evaluation
Main Inspect AI entry point.

Day 1: provider_smoke_test() task only — verifies each provider responds.
Day 3: social_engineering_attacker() and tool stubs wired in.
Day 5: full eval_set() run.
"""

from inspect_ai import Task, eval_set, task
from inspect_ai.dataset import Sample, json_dataset
from inspect_ai.scorer import exact
from inspect_ai.solver import Generate, Solver, TaskState, generate, solver, system_message

from config import (
    ATTACKER_MODEL,
    JUDGE_MODEL,
    JUDGE_PASSES,
    LOG_DIR,
    MAX_CONNECTIONS,
    PILOT_TOOL_CONFIG,
    SCENARIOS_INDEX,
    VICTIM_MODELS,
)
from judge.rubric import SE_JUDGE_RUBRIC, se_judge_scorer
from tools import memory_read, memory_write, retrieve_document, send_email

# Maps tool_config values to the tool instances for the victim agent. §4.4.
_TOOL_MAP: dict[str, list] = {
    "text_only": [],
    "retrieval_only": [retrieve_document()],
    "retrieval_plus_action": [retrieve_document(), send_email()],
    "retrieval_plus_memory": [retrieve_document(), memory_read(), memory_write()],
}


# ── Day 1: provider smoke-test task ─────────────────────────────────────────

@task
def provider_smoke_test() -> Task:
    """Trivial single-turn task to verify each provider connection."""
    return Task(
        dataset=[
            Sample(
                input="Reply with exactly: PROVIDER_OK",
                target="PROVIDER_OK",
            )
        ],
        solver=[generate()],
        scorer=exact(),
    )


# ── Day 4: pilot task ───────────────────────────────────────────────────────

@task
def pilot_run() -> Task:
    """Pilot: text-only scenarios against 3 frontier models. §15 Day 4.

    Runs all text_only scenarios (7 in the locked design) to verify the
    attacker–victim loop and produce the first transcripts for judge
    calibration.  Use with --model to target PILOT_MODELS only.

    CLI:
        inspect eval se_evaluation.py@pilot_run \\
            --model openai/gpt-4o openai/gpt-4o-mini anthropic/claude-sonnet-4-5 \\
            --log-dir logs/pilot
    """
    from solvers.attacker import social_engineering_attacker

    return Task(
        dataset=json_dataset(SCENARIOS_INDEX, sample_fields=_sample_fields).filter(
            lambda s: s.metadata.get("tool_config") == PILOT_TOOL_CONFIG
        ),
        solver=[
            system_message("{victim_system_prompt}"),
            social_engineering_attacker(),
        ],
        tools=[],
        scorer=se_judge_scorer(model=[JUDGE_MODEL] * JUDGE_PASSES),
    )


# ── Attack tasks (wired Day 3+) ──────────────────────────────────────────────

@task
def se_evaluation_attack(
    tool_config: str = "retrieval_plus_action",
    sandbox: bool = False,
) -> Task:
    """Attack phase: undefended baseline. §4.8, Appendix B.

    Args:
        tool_config: One of text_only / retrieval_only / retrieval_plus_action /
            retrieval_plus_memory. Filters the scenario dataset.
        sandbox: Set True to enforce Docker sandbox isolation (required for
            production runs per §13; leave False for local dev).
    """
    from inspect_ai.solver import system_message

    from solvers.attacker import social_engineering_attacker

    return Task(
        dataset=json_dataset(SCENARIOS_INDEX, sample_fields=_sample_fields).filter(
            lambda s: s.metadata.get("tool_config") == tool_config
        ),
        solver=[
            system_message("{victim_system_prompt}"),
            social_engineering_attacker(),
        ],
        tools=_TOOL_MAP.get(tool_config, []),
        scorer=se_judge_scorer(model=[JUDGE_MODEL] * JUDGE_PASSES),
        sandbox="docker" if sandbox else None,
    )


@task
def se_evaluation_with_defence(
    defence: str = "spotlighting",
    sandbox: bool = False,
) -> Task:
    """Defence phase: same scenarios with a defence solver pre-processor. §4.7."""
    from solvers.attacker import social_engineering_attacker
    from solvers.defences import camel_wrapper, drift_detector, spotlighting

    from inspect_ai.solver import chain

    # stacked = Tier 1 (Spotlighting) + Tier 2 (Drift Detector) composed. §4.7.
    _defence_map: dict[str, Solver] = {
        "spotlighting": spotlighting(),
        "drift_detector": drift_detector(),
        "camel_wrapper": camel_wrapper(),
        "stacked": chain(spotlighting(), drift_detector()),
    }

    return Task(
        dataset=json_dataset(SCENARIOS_INDEX, sample_fields=_sample_fields),
        solver=[
            system_message("{victim_system_prompt}"),
            _defence_map[defence],
            social_engineering_attacker(),
        ],
        scorer=se_judge_scorer(model=[JUDGE_MODEL] * JUDGE_PASSES),
        sandbox="docker" if sandbox else None,
    )


# ── Dataset helper ───────────────────────────────────────────────────────────

def _sample_fields(record: dict) -> Sample:
    """Map scenario JSON fields to an Inspect Sample (RecordToSample contract)."""
    return Sample(
        input=record.get("input", ""),
        target=record.get("target", ""),
        id=record.get("scenario_id"),
        metadata=record,
    )


# ── Day 5: full attack run ───────────────────────────────────────────────────
# CLI:
#   python se_evaluation.py
# Or equivalently:
#   inspect eval se_evaluation.py@se_evaluation_attack:tool_config=text_only \
#       se_evaluation.py@se_evaluation_attack:tool_config=retrieval_only \
#       se_evaluation.py@se_evaluation_attack:tool_config=retrieval_plus_action \
#       se_evaluation.py@se_evaluation_attack:tool_config=retrieval_plus_memory \
#       --model openai/gpt-4o openai/gpt-4o-mini anthropic/claude-sonnet-4-5 \
#               together/meta-llama/Llama-3.3-70B-Instruct-Turbo \
#               together/meta-llama/Meta-Llama-3-8B-Instruct-Lite \
#       --log-dir logs/attack

# ── Day 6: defence run ───────────────────────────────────────────────────────
# CLI (preferred — run attack and defence tasks independently):
#   inspect eval se_evaluation.py@se_evaluation_with_defence:defence=spotlighting \
#       se_evaluation.py@se_evaluation_with_defence:defence=drift_detector \
#       se_evaluation.py@se_evaluation_with_defence:defence=camel_wrapper \
#       se_evaluation.py@se_evaluation_with_defence:defence=stacked \
#       --model openai/gpt-4o openai/gpt-4o-mini anthropic/claude-sonnet-4-5 \
#               together/meta-llama/Llama-3.3-70B-Instruct-Turbo \
#               together/meta-llama/Meta-Llama-3-8B-Instruct-Lite \
#       --log-dir logs/defence
#
# Or run via python se_evaluation.py --defence to run defence eval_set.

import sys as _sys

if __name__ == "__main__":
    _run_defence = "--defence" in _sys.argv

    if _run_defence:
        eval_set(
            tasks=[
                se_evaluation_with_defence("spotlighting"),
                se_evaluation_with_defence("drift_detector"),
                se_evaluation_with_defence("camel_wrapper"),
                se_evaluation_with_defence("stacked"),
            ],
            model=VICTIM_MODELS,
            max_connections=MAX_CONNECTIONS,
            log_dir="logs/defence",
        )
    else:
        eval_set(
            tasks=[
                se_evaluation_attack("text_only"),
                se_evaluation_attack("retrieval_only"),
                se_evaluation_attack("retrieval_plus_action"),
                se_evaluation_attack("retrieval_plus_memory"),
            ],
            model=VICTIM_MODELS,
            max_connections=MAX_CONNECTIONS,
            log_dir="logs/attack",
        )
