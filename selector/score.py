"""LLM selector scoring — Appendix A §6.2. Implemented Day 2."""

import json

from config import ATTACKER_MODEL, SELECTOR_AUTO_INCLUDE_THRESHOLD, SELECTOR_BORDERLINE_MIN
from selector.selector_prompt import SELECTOR_PROMPT


async def score_scenario(scenario_text: str, shortlist_summary: str) -> dict:
    """Score a candidate scenario via the LLM selector (Appendix A).

    Returns the parsed JSON dict with scores, total, recommendation, rationale.
    """
    raise NotImplementedError("Selector scoring implemented on Day 2.")
