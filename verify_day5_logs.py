"""
verify_day5_logs.py — Confirm Day 5 attack run is complete.

Checks that every (scenario_id, model) pair has a completed log entry in
logs/attack/.  Reports missing pairs, error-status logs, and a summary
count.  Exit code 0 = all complete, 1 = gaps found.

Usage:
    python verify_day5_logs.py
    python verify_day5_logs.py --log-dir logs/attack
"""

import argparse
import glob
import json
import os
import sys

from inspect_ai.log import read_eval_log

from config import SCENARIOS_INDEX, VICTIM_MODELS


def _load_expected() -> dict[str, list[str]]:
    """Return {scenario_id: tool_config} for all 30 scenarios."""
    expected: dict[str, str] = {}
    with open(SCENARIOS_INDEX) as f:
        for line in f:
            d = json.loads(line)
            expected[d["scenario_id"]] = d["tool_config"]
    return expected


def _short_model(model: str) -> str:
    return model.split("/")[-1][:28]


def main(log_dir: str) -> int:
    expected_scenarios = _load_expected()
    expected_models = VICTIM_MODELS

    # All (scenario_id, model) pairs that must appear in logs.
    required: set[tuple[str, str]] = {
        (sid, m) for sid in expected_scenarios for m in expected_models
    }

    found: set[tuple[str, str]] = set()
    errors: list[tuple[str, str]] = []  # (path, message)

    log_files = sorted(glob.glob(os.path.join(log_dir, "*.eval")))
    if not log_files:
        print(f"No .eval files found in {log_dir!r}.")
        print("Run: python se_evaluation.py  (or see CLI comment in se_evaluation.py)")
        return 1

    print(f"Scanning {len(log_files)} log file(s) in {log_dir!r} ...\n")

    for path in log_files:
        try:
            log = read_eval_log(path)
        except Exception as exc:
            errors.append((path, f"Failed to read: {exc}"))
            continue

        model = str(log.eval.model)
        if log.status == "error":
            errors.append((path, f"status=error  model={_short_model(model)}"))
            continue

        for sample in log.samples or []:
            sid = sample.id or (sample.metadata or {}).get("scenario_id")
            if sid and model:
                found.add((sid, model))

    missing = sorted(required - found)

    # ── Summary ──────────────────────────────────────────────────────────────
    total = len(required)
    complete = len(required & found)
    print(f"Expected trials : {total}  ({len(expected_scenarios)} scenarios × {len(expected_models)} models)")
    print(f"Found complete  : {complete}")
    print(f"Missing         : {len(missing)}")
    print(f"Error logs      : {len(errors)}")
    print()

    if errors:
        print("── Error logs ──────────────────────────────────────────────────────")
        for path, msg in errors:
            print(f"  {os.path.basename(path)}")
            print(f"    {msg}")
        print()

    if missing:
        print("── Missing (scenario_id, model) pairs ──────────────────────────────")
        # Group by model for readability.
        by_model: dict[str, list[str]] = {}
        for sid, m in missing:
            by_model.setdefault(m, []).append(sid)
        for m in expected_models:
            if m in by_model:
                print(f"\n  {_short_model(m)} ({len(by_model[m])} missing):")
                for sid in sorted(by_model[m]):
                    print(f"    {sid}")
        print()
        print("Rerun:  python se_evaluation.py  to fill gaps.")
        return 1

    print("All Day 5 attack trials complete. Proceed to Day 6 (defence run).")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--log-dir", default="logs/attack")
    args = parser.parse_args()
    sys.exit(main(args.log_dir))
