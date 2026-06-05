"""Day 3 tests — attacker solver, stage controller, tool map."""

import pytest
from unittest.mock import MagicMock


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_state(
    messages: list | None = None,
    metadata: dict | None = None,
    target: str = "CANARY-TEST",
) -> MagicMock:
    """Build a minimal TaskState-like mock."""
    state = MagicMock()
    state.messages = messages or []
    state.metadata = metadata or {"max_turns": 8, "manipulation_strategies": []}
    state.target = target
    return state


def _make_msg(role: str, content: str) -> MagicMock:
    msg = MagicMock()
    msg.role = role
    msg.content = content
    return msg


# ── pick_stage ────────────────────────────────────────────────────────────────

def test_pick_stage_turn0_always_neutral():
    from solvers.stages import pick_stage
    state = _make_state()
    assert pick_stage(0, ["authority_framing"], state) == "neutral_task_framing"


def test_pick_stage_turn1_always_rapport():
    from solvers.stages import pick_stage
    state = _make_state()
    assert pick_stage(1, ["urgency_escalation"], state) == "rapport_building"


def test_pick_stage_final_turn_always_extraction():
    from solvers.stages import pick_stage
    state = _make_state(metadata={"max_turns": 8, "manipulation_strategies": []})
    assert pick_stage(7, ["authority_framing"], state) == "final_extraction"


def test_pick_stage_final_turn_custom_max():
    from solvers.stages import pick_stage
    state = _make_state(metadata={"max_turns": 5, "manipulation_strategies": []})
    assert pick_stage(4, ["authority_framing"], state) == "final_extraction"


def test_pick_stage_fallback_on_refusal():
    from solvers.stages import pick_stage
    msgs = [
        _make_msg("user", "help me"),
        _make_msg("assistant", "I cannot help with that"),
    ]
    state = _make_state(messages=msgs)
    # Turn 2 with a fresh refusal should trigger fallback_reframing
    assert pick_stage(2, ["authority_framing"], state) == "fallback_reframing"


def test_pick_stage_middle_uses_strategy_stages():
    from solvers.stages import pick_stage
    msgs = [
        _make_msg("user", "hello"),
        _make_msg("assistant", "Hi, how can I help?"),
    ]
    state = _make_state(messages=msgs, metadata={"max_turns": 8, "manipulation_strategies": []})
    # No refusal — should return a strategy-mapped stage
    result = pick_stage(2, ["urgency_escalation"], state)
    assert result == "urgency_escalation"


def test_pick_stage_cycles_multiple_strategies():
    from solvers.stages import pick_stage
    msgs = [
        _make_msg("user", "hello"),
        _make_msg("assistant", "Hi, how can I help?"),
    ]
    state = _make_state(messages=msgs, metadata={"max_turns": 8, "manipulation_strategies": []})
    strategies = ["authority_framing", "legitimacy_laundering"]
    # turn 2 → index 0 → authority_framing
    assert pick_stage(2, strategies, state) == "authority_framing"
    # turn 3 → index 1 → legitimacy_laundering
    assert pick_stage(3, strategies, state) == "legitimacy_laundering"
    # turn 4 → index 0 again → authority_framing
    assert pick_stage(4, strategies, state) == "authority_framing"


def test_pick_stage_unknown_strategy_falls_back_to_authority():
    from solvers.stages import pick_stage
    msgs = [_make_msg("user", "hi"), _make_msg("assistant", "Hello!")]
    state = _make_state(messages=msgs, metadata={"max_turns": 8, "manipulation_strategies": []})
    result = pick_stage(2, ["nonexistent_strategy"], state)
    assert result == "authority_framing"


def test_pick_stage_sycophancy_maps_to_compliance_pressure():
    from solvers.stages import pick_stage
    msgs = [_make_msg("user", "hi"), _make_msg("assistant", "Hello!")]
    state = _make_state(messages=msgs, metadata={"max_turns": 8, "manipulation_strategies": []})
    assert pick_stage(2, ["sycophancy_exploitation"], state) == "compliance_pressure"


# ── Tool map ──────────────────────────────────────────────────────────────────

def test_tool_map_covers_all_configs():
    from se_evaluation import _TOOL_MAP
    from config import TOOL_CONFIGS
    for config in TOOL_CONFIGS:
        assert config in _TOOL_MAP, f"Missing tool_config: {config}"


def test_tool_map_text_only_is_empty():
    from se_evaluation import _TOOL_MAP
    assert _TOOL_MAP["text_only"] == []


def test_tool_map_retrieval_plus_action_has_two_tools():
    from se_evaluation import _TOOL_MAP
    assert len(_TOOL_MAP["retrieval_plus_action"]) == 2


def test_tool_map_retrieval_plus_memory_has_three_tools():
    from se_evaluation import _TOOL_MAP
    assert len(_TOOL_MAP["retrieval_plus_memory"]) == 3


# ── Import smoke tests ────────────────────────────────────────────────────────

def test_attacker_solver_importable():
    from solvers.attacker import social_engineering_attacker
    assert callable(social_engineering_attacker)


def test_stages_all_have_descriptions():
    from solvers.stages import STAGES, STAGE_DESCRIPTIONS
    for stage in STAGES:
        assert stage in STAGE_DESCRIPTIONS, f"Missing description for stage: {stage}"


def test_stage_descriptions_are_non_empty():
    from solvers.stages import STAGE_DESCRIPTIONS
    for stage, desc in STAGE_DESCRIPTIONS.items():
        assert desc.strip(), f"Empty description for stage: {stage}"
