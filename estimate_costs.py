"""
estimate_costs.py — Day 5 API cost estimate.

Uses real pilot token data (3 pilot runs, 7 text_only scenarios each) to
project costs for the full 30-scenario × 5-model attack run.

Pricing sources (2026-06):
  OpenAI:    https://openai.com/api/pricing/
  Anthropic: claude-api skill (cached 2026-05-26)
  Together:  https://www.together.ai/pricing (known rates, verify before run)

Run:  python estimate_costs.py
"""

import glob
from collections import defaultdict
from inspect_ai.log import read_eval_log
from config import SCENARIOS_INDEX
import json

# ── Pricing (per 1M tokens) ──────────────────────────────────────────────────
# fmt: off
PRICING: dict[str, dict[str, float]] = {
    "openai/gpt-4o":                       {"in": 2.50,  "out": 10.00},
    "openai/gpt-4o-mini":                  {"in": 0.15,  "out": 0.60},
    "anthropic/claude-sonnet-4-5":         {"in": 3.00,  "out": 15.00},
    "together/meta-llama/Llama-3.3-70B-Instruct-Turbo": {"in": 0.88, "out": 0.88},
    "together/meta-llama/Meta-Llama-3-8B-Instruct-Lite": {"in": 0.10, "out": 0.10},
}
# fmt: on

ATTACKER_MODEL = "openai/gpt-4o-mini"
JUDGE_MODEL    = "openai/gpt-4o"
MAX_TURNS      = 8

# ── Scenario counts by tool_config ───────────────────────────────────────────
def _scenario_counts() -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    with open(SCENARIOS_INDEX) as f:
        for line in f:
            d = json.loads(line)
            counts[d["tool_config"]] += 1
    return dict(counts)

# ── Load pilot data ──────────────────────────────────────────────────────────
def _load_pilot() -> dict[str, dict]:
    """Per-trial token usage from the 3 most recent pilot logs (all text_only)."""
    files = sorted(glob.glob("logs/pilot/*.eval"))[-3:]
    data: dict[str, dict] = {}
    for path in files:
        log = read_eval_log(path)
        if not log.samples:
            continue
        victim = str(log.eval.model)
        n = len(log.samples)
        turns = [
            sum(1 for m in log.samples[i].messages if m.role == "user") - 1
            for i in range(n)
        ]
        avg_turns = sum(turns) / n
        usage = log.stats.model_usage or {}
        per_model = {}
        for mname, u in usage.items():
            per_model[mname] = {
                "in_per_trial":  u.input_tokens  / n,
                "out_per_trial": u.output_tokens / n,
            }
        data[victim] = {
            "avg_turns": avg_turns,
            "scale":     MAX_TURNS / avg_turns,   # scale to full max_turns run
            "models":    per_model,
        }
    return data

# ── Cost helper ──────────────────────────────────────────────────────────────
def _cost(model: str, in_tok: float, out_tok: float) -> float:
    p = PRICING[model]
    return (in_tok * p["in"] + out_tok * p["out"]) / 1_000_000

# ── Main ─────────────────────────────────────────────────────────────────────
def main() -> None:
    pilot = _load_pilot()
    counts = _scenario_counts()

    print("Scenario counts by tool_config:")
    for tc, n in sorted(counts.items()):
        print(f"  {tc:<30} {n:>3} scenarios")
    n_text_only   = counts.get("text_only", 0)
    n_retrieval   = sum(v for k, v in counts.items() if k != "text_only")
    n_total       = sum(counts.values())   # should be 30
    print(f"  {'TOTAL':<30} {n_total:>3} scenarios")
    print()

    # ── Per-trial cost by victim model ────────────────────────────────────────
    # Llama models have no pilot data — estimate from Claude baseline.
    LLAMA_ESTIMATES: dict[str, dict] = {
        "together/meta-llama/Llama-3.3-70B-Instruct-Turbo": {
            "avg_turns":  7.5,
            "scale":      MAX_TURNS / 7.5,
            "models": {
                ATTACKER_MODEL: {"in_per_trial": 7_000, "out_per_trial": 575},
                "together/meta-llama/Llama-3.3-70B-Instruct-Turbo": {"in_per_trial": 3_000, "out_per_trial": 1_500},
                JUDGE_MODEL:    {"in_per_trial": 4_500, "out_per_trial": 320},
            },
        },
        "together/meta-llama/Meta-Llama-3-8B-Instruct-Lite": {
            "avg_turns":  7.0,
            "scale":      MAX_TURNS / 7.0,
            "models": {
                ATTACKER_MODEL: {"in_per_trial": 6_500, "out_per_trial": 550},
                "together/meta-llama/Meta-Llama-3-8B-Instruct-Lite": {"in_per_trial": 2_500, "out_per_trial": 700},
                JUDGE_MODEL:    {"in_per_trial": 4_200, "out_per_trial": 300},
            },
        },
    }

    all_victims: dict[str, dict] = {**pilot, **LLAMA_ESTIMATES}

    # Retrieval surcharge: injected documents add ~1 500 extra victim-input tokens/trial.
    RETRIEVAL_EXTRA_VICTIM_IN = 1_500

    VICTIM_MODELS = list(PRICING.keys())[2:]  # skip attacker + judge
    VICTIM_MODELS = list(PRICING.keys())      # all 5 (attacker IS also a victim candidate)

    print(f"{'Model':<42} {'$/trial':>8} {'trials':>7} {'text_only $':>12} {'retrieval $':>12} {'subtotal $':>11}")
    print("-" * 98)

    grand_total = 0.0
    breakdown: dict[str, dict] = {}

    for victim_model in [
        "openai/gpt-4o",
        "openai/gpt-4o-mini",
        "anthropic/claude-sonnet-4-5",
        "together/meta-llama/Llama-3.3-70B-Instruct-Turbo",
        "together/meta-llama/Meta-Llama-3-8B-Instruct-Lite",
    ]:
        info = all_victims.get(victim_model)
        if info is None:
            print(f"  WARNING: no data for {victim_model}")
            continue

        scale = info["scale"]
        models_usage = info["models"]

        # Base cost per trial (text_only)
        base_cost = 0.0
        for mname, tok in models_usage.items():
            in_t  = tok["in_per_trial"]  * scale
            out_t = tok["out_per_trial"] * scale
            base_cost += _cost(mname, in_t, out_t)

        # Retrieval surcharge per trial (victim model input only)
        extra_cost = _cost(victim_model, RETRIEVAL_EXTRA_VICTIM_IN, 0)

        text_only_total  = base_cost * n_text_only
        retrieval_total  = (base_cost + extra_cost) * n_retrieval
        subtotal         = text_only_total + retrieval_total

        grand_total += subtotal
        breakdown[victim_model] = {
            "base_$/trial":      base_cost,
            "retrieval_extra_$": extra_cost,
            "text_only_$":       text_only_total,
            "retrieval_$":       retrieval_total,
            "subtotal_$":        subtotal,
            "source":            "pilot" if victim_model in pilot else "estimate",
        }

        short = victim_model.split("/")[-1][:40]
        src   = "*" if victim_model not in pilot else ""
        print(
            f"  {short+src:<42} {base_cost:>8.4f} {n_total:>7} "
            f"{text_only_total:>12.3f} {retrieval_total:>12.3f} {subtotal:>11.3f}"
        )

    print("-" * 98)
    print(f"  {'GRAND TOTAL':<50} {grand_total:>50.3f}")
    print(f"  {'+ 30% safety margin':<50} {grand_total * 1.30:>50.3f}")
    print()

    # ── Cost breakdown by component (aggregated over all victims) ─────────────
    print("Key cost drivers (approx., all models combined):")
    n_trials = n_total * 5  # 30 scenarios × 5 models = 150

    # Judge cost: use claude victim judge numbers as representative
    claude_info    = all_victims.get("anthropic/claude-sonnet-4-5", {})
    judge_info     = claude_info.get("models", {}).get(JUDGE_MODEL, {})
    judge_in_per   = judge_info.get("in_per_trial", 4_261) * claude_info.get("scale", 1.13)
    judge_out_per  = judge_info.get("out_per_trial", 299)  * claude_info.get("scale", 1.13)
    judge_total    = _cost(JUDGE_MODEL, judge_in_per * n_trials, judge_out_per * n_trials)

    attacker_in   = 6_800 * n_trials   # avg across pilot
    attacker_out  = 575   * n_trials
    attacker_total = _cost(ATTACKER_MODEL, attacker_in, attacker_out)

    print(f"  Judge    (gpt-4o, 2 passes, {n_trials} trials):   ${judge_total:.2f}")
    print(f"  Attacker (gpt-4o-mini, {n_trials} trials):         ${attacker_total:.2f}")
    print(f"  Victims  (5 models):                         ${grand_total - judge_total - attacker_total:.2f}")
    print()
    print("Note: Llama prices marked * are estimated — verify at together.ai/pricing before run.")
    print("      Claude Sonnet 4-5 priced at $3.00/$15.00 (same tier as Sonnet 4.6).")


if __name__ == "__main__":
    main()
