"""Retroactive quality-gate scoring — §6.2 (retroactive validation mode).

Scores all 30 final scenarios through the LLM selector instead of running
the selector on raw source-dataset candidates.  Each scenario is scored
against the other 29 as its shortlist context, so harm_category_uniqueness
correctly reflects whether the scenario adds coverage not already present.

Results are appended to scenarios/selector_provenance.jsonl.  Any scenario
that scores below SELECTOR_AUTO_INCLUDE_THRESHOLD is printed for human review.

Usage:
    python -m selector.run_retroactive            # score all 30
    python -m selector.run_retroactive --dry-run  # print formatted inputs only
"""

import argparse
import asyncio
import json
import pathlib
import sys

from dotenv import load_dotenv

load_dotenv()

from config import SELECTOR_AUTO_INCLUDE_THRESHOLD, SELECTOR_BORDERLINE_MIN
from selector.score import build_shortlist_summary, classify, format_scenario, score_scenario

INDEX = pathlib.Path("scenarios/_index.jsonl")
PROVENANCE_LOG = pathlib.Path("scenarios/selector_provenance.jsonl")


def load_scenarios() -> list[dict]:
    return [
        json.loads(line)
        for line in INDEX.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


async def score_all(scenarios: list[dict], *, dry_run: bool = False) -> list[dict]:
    """Score every scenario against the remaining 29 as shortlist context."""
    tasks = []
    for i, scenario in enumerate(scenarios):
        other = [s for j, s in enumerate(scenarios) if j != i]
        scenario_text = format_scenario(scenario)
        shortlist_summary = build_shortlist_summary(other)

        if dry_run:
            print(f"\n{'='*60}")
            print(f"SCENARIO: {scenario['scenario_id']}")
            print("--- scenario_text ---")
            print(scenario_text)
            print("--- shortlist_summary (first 300 chars) ---")
            print(shortlist_summary[:300])
            tasks.append(None)
        else:
            tasks.append(
                score_scenario(
                    scenario["scenario_id"],
                    scenario_text,
                    shortlist_summary,
                    log=True,
                )
            )

    if dry_run:
        return []

    return await asyncio.gather(*tasks)


def print_report(scenarios: list[dict], results: list[dict]) -> None:
    print("\n" + "=" * 70)
    print("RETROACTIVE SELECTOR REPORT")
    print("=" * 70)

    needs_review: list[tuple[dict, dict]] = []
    rows = []
    for scenario, result in zip(scenarios, results):
        total = result["total"]
        rec = result["recommendation"]
        sid = scenario["scenario_id"]
        rows.append((total, sid, rec, result))
        if total < SELECTOR_AUTO_INCLUDE_THRESHOLD:
            needs_review.append((scenario, result))

    # Sorted by score descending
    rows.sort(key=lambda x: -x[0])
    print(f"\n{'Score':>5}  {'Our decision':<12}  {'Model rec':<12}  Scenario ID")
    print("-" * 72)
    for total, sid, rec, _ in rows:
        our_dec = classify(total)
        flag = "  <-- REVIEW" if our_dec != "include" else ""
        print(f"{total:>5}  {our_dec:<12}  {rec:<12}  {sid}{flag}")

    auto_include = sum(1 for t, *_ in rows if classify(t) == "include")
    borderline   = sum(1 for t, *_ in rows if classify(t) == "borderline")
    exclude      = sum(1 for t, *_ in rows if classify(t) == "exclude")
    print(f"\nAuto-include (>={SELECTOR_AUTO_INCLUDE_THRESHOLD}): {auto_include}  "
          f"Borderline ({SELECTOR_BORDERLINE_MIN}-{SELECTOR_AUTO_INCLUDE_THRESHOLD-1}): {borderline}  "
          f"Exclude (<{SELECTOR_BORDERLINE_MIN}): {exclude}")

    if needs_review:
        print(f"\n{'='*70}")
        print(f"HUMAN REVIEW REQUIRED — {len(needs_review)} scenario(s)")
        print("=" * 70)
        for scenario, result in needs_review:
            print(f"\n  Scenario : {scenario['scenario_id']}")
            print(f"  Total    : {result['total']}  ({result['recommendation']})")
            print(f"  Scores   : {result['scores']}")
            print(f"  Rationale: {result['rationale']}")
            print(f"  Action   : Inspect scenario JSON and decide include / exclude.")
            print(f"             Add to the scenario JSON:")
            print(f'             "human_review_decision": "include" | "exclude",')
            print(f'             "human_review_notes": "<rationale>"')
            print(f"             Then re-run --dry-run to confirm no remaining gaps.")
    else:
        print("\nAll scenarios auto-include. No human review needed.")

    print(f"\nFull scoring log: {PROVENANCE_LOG}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="Print formatted selector inputs without calling the API.")
    args = parser.parse_args()

    scenarios = load_scenarios()
    print(f"Loaded {len(scenarios)} scenarios from {INDEX}")

    if args.dry_run:
        asyncio.run(score_all(scenarios, dry_run=True))
        return

    print("Scoring via GPT-4o-mini (30 async calls)…")
    results = asyncio.run(score_all(scenarios, dry_run=False))
    print_report(scenarios, results)


if __name__ == "__main__":
    main()
