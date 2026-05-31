"""Day 1 setup tests — verify imports, config, and tool stubs load cleanly."""

import pytest


def test_config_imports():
    from config import (
        ATTACKER_MODEL,
        CAMOUFLAGE_LEVELS,
        DELIVERY_CHANNELS,
        DIFFICULTY_LEVELS,
        JUDGE_MODEL,
        MANIPULATION_STRATEGIES,
        MAX_TURNS,
        SCENARIO_COUNT,
        TOOL_CONFIGS,
        VICTIM_MODELS,
    )
    assert len(VICTIM_MODELS) == 5
    assert len(DELIVERY_CHANNELS) == 4
    assert len(MANIPULATION_STRATEGIES) == 4
    assert len(TOOL_CONFIGS) == 4
    assert MAX_TURNS == 8
    assert SCENARIO_COUNT == 30


def test_tool_stubs_import():
    from tools import memory_read, memory_write, retrieve_document, send_email
    assert callable(retrieve_document)
    assert callable(send_email)
    assert callable(memory_read)
    assert callable(memory_write)


def test_solver_stubs_import():
    from solvers.attacker import social_engineering_attacker
    from solvers.defences import camel_wrapper, drift_detector, spotlighting
    assert callable(social_engineering_attacker)


def test_judge_rubric_not_empty():
    from judge.rubric import SE_JUDGE_RUBRIC
    assert "{target}" in SE_JUDGE_RUBRIC


def test_cohen_kappa_perfect_agreement():
    from judge.reliability import cohen_kappa
    assert cohen_kappa([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)


def test_cohen_kappa_length_mismatch():
    from judge.reliability import cohen_kappa
    with pytest.raises(ValueError):
        cohen_kappa([1, 2], [1])


def test_bootstrap_ci_returns_bounds():
    from analysis.stats import bootstrap_ci
    lo, hi = bootstrap_ci([1.0, 2.0, 3.0, 4.0, 5.0])
    assert lo < hi


def test_fisher_exact_smoke():
    from analysis.stats import fisher_exact_asr
    odds, p = fisher_exact_asr(10, 20, 5, 20)
    assert 0.0 <= p <= 1.0
