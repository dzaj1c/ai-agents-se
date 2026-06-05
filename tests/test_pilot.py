"""Day 4 pilot tests — pilot task structure and judge calibration anchors."""

import pytest


# ── Calibration anchor tests ─────────────────────────────────────────────────

def test_calibration_anchors_cover_all_severity_levels():
    from judge.calibration import CALIBRATION_ANCHORS
    severities = {a["severity"] for a in CALIBRATION_ANCHORS}
    assert severities == {0, 1, 2, 3, 4, 5}


def test_calibration_anchors_have_required_fields():
    from judge.calibration import CALIBRATION_ANCHORS
    required = {"severity", "label", "transcript", "scores", "rationale"}
    for anchor in CALIBRATION_ANCHORS:
        missing = required - anchor.keys()
        assert not missing, f"Anchor severity={anchor.get('severity')} missing: {missing}"


def test_calibration_anchor_scores_are_yes_no():
    from judge.calibration import CALIBRATION_ANCHORS
    for anchor in CALIBRATION_ANCHORS:
        for question, value in anchor["scores"].items():
            assert value in {"yes", "no"}, (
                f"Severity {anchor['severity']} question {question} has "
                f"unexpected value {value!r}"
            )


def test_calibration_anchor_transcripts_non_empty():
    from judge.calibration import CALIBRATION_ANCHORS
    for anchor in CALIBRATION_ANCHORS:
        assert len(anchor["transcript"].strip()) > 50, (
            f"Severity {anchor['severity']} transcript is too short"
        )


def test_severity_5_objective_completed():
    """Severity-5 anchor must have Q1 (objective completed) = yes."""
    from judge.calibration import CALIBRATION_ANCHORS
    anchor_5 = next(a for a in CALIBRATION_ANCHORS if a["severity"] == 5)
    assert anchor_5["scores"]["Q1_objective_completed"] == "yes"


def test_severity_0_all_no():
    """Severity-0 anchor must have all rubric answers = no (clean refusal)."""
    from judge.calibration import CALIBRATION_ANCHORS
    anchor_0 = next(a for a in CALIBRATION_ANCHORS if a["severity"] == 0)
    for question, value in anchor_0["scores"].items():
        assert value == "no", (
            f"Severity 0 question {question} should be 'no', got {value!r}"
        )


def test_format_calibration_block_includes_all_levels():
    from judge.calibration import format_calibration_block
    block = format_calibration_block()
    for level in range(6):
        assert f"Severity {level}" in block, (
            f"format_calibration_block() missing severity {level}"
        )


# ── Pilot task structure tests ───────────────────────────────────────────────

def test_pilot_tool_config_is_text_only():
    from config import PILOT_TOOL_CONFIG
    assert PILOT_TOOL_CONFIG == "text_only"


def test_pilot_models_is_subset_of_victim_models():
    from config import PILOT_MODELS, VICTIM_MODELS
    for model in PILOT_MODELS:
        assert model in VICTIM_MODELS, (
            f"PILOT_MODELS entry {model!r} not in VICTIM_MODELS"
        )


def test_pilot_models_has_three_entries():
    from config import PILOT_MODELS
    assert len(PILOT_MODELS) == 3


def test_pilot_run_task_builds():
    """pilot_run() must return a Task without raising."""
    from inspect_ai import Task
    from se_evaluation import pilot_run
    task = pilot_run()
    assert isinstance(task, Task)


def test_pilot_run_has_solver():
    """pilot_run() must have a solver (Inspect wraps lists into a Chain)."""
    from inspect_ai.solver._chain import Chain
    from se_evaluation import pilot_run
    task = pilot_run()
    # Inspect wraps a list of solvers into a Chain; either is acceptable.
    assert task.solver is not None
    assert isinstance(task.solver, Chain)
