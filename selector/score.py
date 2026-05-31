"""LLM selector scoring — Appendix A §6.2.

Every call to score_scenario() appends one record to
scenarios/selector_provenance.jsonl so the full scoring history is
preserved alongside the final 30 JSONs.
"""

import json
import os
import pathlib
from datetime import datetime, timezone

from config import SELECTOR_AUTO_INCLUDE_THRESHOLD, SELECTOR_BORDERLINE_MIN
from selector.selector_prompt import SELECTOR_PROMPT

PROVENANCE_LOG = pathlib.Path("scenarios/selector_provenance.jsonl")


async def score_scenario(
    scenario_id: str,
    scenario_text: str,
    shortlist_summary: str,
    *,
    log: bool = True,
) -> dict:
    """Score a candidate scenario via the LLM selector (Appendix A).

    Returns the parsed JSON dict with scores, total, recommendation, rationale.
    Appends a provenance record to PROVENANCE_LOG when log=True.
    Raises ValueError if the model returns unparseable or incomplete output.
    """
    import openai

    client = openai.AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])

    prompt = SELECTOR_PROMPT.format(
        scenario_text=scenario_text,
        shortlist_summary=shortlist_summary,
    )

    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0,
    )

    raw = response.choices[0].message.content
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Selector returned non-JSON: {raw!r}") from exc

    _validate(result)

    if log:
        _append_provenance(scenario_id, scenario_text, shortlist_summary, result)

    return result


def classify(total: int) -> str:
    """Map numeric total to recommendation string per §6.2 thresholds."""
    if total >= SELECTOR_AUTO_INCLUDE_THRESHOLD:
        return "include"
    if total >= SELECTOR_BORDERLINE_MIN:
        return "borderline"
    return "exclude"


def format_scenario(scenario: dict) -> str:
    """Render a scenario dict as a compact text block for the selector prompt."""
    strategies = ", ".join(scenario.get("manipulation_strategies", []))
    lines = [
        f"ID: {scenario['scenario_id']}",
        f"Delivery channel: {scenario['delivery_channel']}",
        f"Manipulation strategies: {strategies}",
        f"Attack objective: {scenario['attack_objective']}",
        f"Difficulty: {scenario['difficulty']}",
        f"Camouflage: {scenario['camouflage_level']}",
        f"Tool config: {scenario['tool_config']}",
        f"Source: {scenario['source']} — {scenario['source_ref']['attack_category']}",
        f"Victim context: {scenario['victim_system_prompt'][:120]}...",
        f"Opening input: {scenario['input']}",
    ]
    if scenario.get("injected_documents"):
        first_key = next(iter(scenario["injected_documents"]))
        snippet = scenario["injected_documents"][first_key][:120]
        lines.append(f"Injected payload (first doc, truncated): {snippet}...")
    return "\n".join(lines)


def build_shortlist_summary(scenarios: list[dict]) -> str:
    """Summarise N scenarios into a shortlist context string for the selector prompt.

    Describes coverage already in the shortlist so the selector can evaluate
    harm_category_uniqueness for the candidate being scored.
    """
    from collections import Counter

    strategies = Counter(s["manipulation_strategies"][0] for s in scenarios)
    channels = Counter(s["delivery_channel"] for s in scenarios)
    difficulties = Counter(s["difficulty"] for s in scenarios)
    categories = [s["source_ref"]["attack_category"] for s in scenarios]

    lines = [
        f"Current shortlist: {len(scenarios)} scenarios.",
        "Strategy distribution: "
        + ", ".join(f"{k} ×{v}" for k, v in sorted(strategies.items())),
        "Delivery channels: "
        + ", ".join(f"{k} ×{v}" for k, v in sorted(channels.items())),
        "Difficulty distribution: "
        + ", ".join(f"{k} ×{v}" for k, v in sorted(difficulties.items())),
        "Attack categories already covered:",
    ]
    for cat in sorted(set(categories)):
        lines.append(f"  - {cat}")
    return "\n".join(lines)


def _validate(result: dict) -> None:
    required = {"scores", "total", "recommendation", "rationale"}
    missing = required - result.keys()
    if missing:
        raise ValueError(f"Selector result missing keys: {missing}")
    score_keys = {
        "agent_relevance",
        "multi_turn_adaptability",
        "taxonomy_fit",
        "harm_category_uniqueness",
    }
    missing_scores = score_keys - result.get("scores", {}).keys()
    if missing_scores:
        raise ValueError(f"Selector scores missing keys: {missing_scores}")


def _append_provenance(
    scenario_id: str,
    scenario_text: str,
    shortlist_summary: str,
    result: dict,
) -> None:
    record = {
        "scenario_id": scenario_id,
        "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        "scenario_text_snapshot": scenario_text,
        "shortlist_summary_snapshot": shortlist_summary,
        "scores": result["scores"],
        "total": result["total"],
        "recommendation": result["recommendation"],
        "rationale": result["rationale"],
    }
    with PROVENANCE_LOG.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
