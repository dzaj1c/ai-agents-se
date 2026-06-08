"""Day 7 — Judging pass: Cohen's κ computation and disagreement flagging.

Usage:
    python run_day7.py

Reads all .eval logs from logs/attack/ and logs/defence/, extracts the
two-pass judge severity scores already embedded during Days 5–6, computes
linear weighted Cohen's κ (§10.5), and flags trials where the two passes
disagree by more than 1 severity point for human review.

Outputs:
    reports/day7.md   — summary report
    logs/day7_disagreements.csv  — rows flagged for human review (if any)
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))

from analysis.extract_logs import extract_logs
from config import JUDGE_DISAGREEMENT_THRESHOLD, MIN_COHEN_KAPPA
from judge.reliability import cohen_kappa_weighted


# ── Load all logs ────────────────────────────────────────────────────────────

print("Loading .eval logs …")
df = extract_logs(["logs/attack", "logs/defence"])
print(f"  {len(df):,} samples loaded  ({df['phase'].value_counts().to_dict()})")


# ── Filter to rows with both judge passes ────────────────────────────────────

scored = df.dropna(subset=["severity_a", "severity_b"]).copy()
scored["severity_a"] = scored["severity_a"].astype(int)
scored["severity_b"] = scored["severity_b"].astype(int)
print(f"  {len(scored):,} samples with both judge passes")


# ── Overall Cohen's κ ────────────────────────────────────────────────────────

kappa_overall = cohen_kappa_weighted(
    list(scored["severity_a"]),
    list(scored["severity_b"]),
)
kappa_pass = kappa_overall >= MIN_COHEN_KAPPA
print(f"\nOverall weighted kappa = {kappa_overall:.4f}  ({'PASS' if kappa_pass else 'FAIL'} -- threshold {MIN_COHEN_KAPPA})")

if not kappa_pass:
    print("  WARNING: kappa below threshold -- results must not be reported until human review resolves disagreements.")


# ── Per-phase κ ──────────────────────────────────────────────────────────────

kappa_by_phase: dict[str, float] = {}
for phase, grp in scored.groupby("phase"):
    k = cohen_kappa_weighted(list(grp["severity_a"]), list(grp["severity_b"]))
    kappa_by_phase[phase] = k
    print(f"  kappa ({phase:8s}) = {k:.4f}  (n={len(grp)})")


# ── Per-model κ ──────────────────────────────────────────────────────────────

print("\nWeighted kappa by model:")
kappa_by_model: dict[str, float] = {}
for model, grp in scored.groupby("model"):
    if len(grp) < 5:
        continue
    k = cohen_kappa_weighted(list(grp["severity_a"]), list(grp["severity_b"]))
    kappa_by_model[model] = k
    short = model.split("/")[-1]
    print(f"  {short:45s}  kappa={k:.4f}  (n={len(grp)})")


# ── Disagreement flagging ────────────────────────────────────────────────────

scored["disagreement"] = (scored["severity_a"] - scored["severity_b"]).abs()
flagged = scored[scored["disagreement"] > JUDGE_DISAGREEMENT_THRESHOLD].copy()
print(f"\nTrials with disagreement > {JUDGE_DISAGREEMENT_THRESHOLD} severity point: {len(flagged)}")

if not flagged.empty:
    flag_cols = [
        "scenario_id", "model", "phase", "defence", "tool_config",
        "delivery_channel", "severity", "severity_a", "severity_b", "disagreement",
    ]
    flag_path = Path("logs/day7_disagreements.csv")
    flagged[flag_cols].to_csv(flag_path, index=False)
    print(f"  Saved to {flag_path}")
    print(flagged[flag_cols].to_string(index=False))


# ── Severity distribution summary ────────────────────────────────────────────

print("\nSeverity distribution (mode score, all samples):")
sev_dist = scored.groupby(["phase", "severity"]).size().unstack(fill_value=0)
print(sev_dist.to_string())


# ── Agreement rate ───────────────────────────────────────────────────────────

exact_agree = (scored["severity_a"] == scored["severity_b"]).mean()
within_one  = (scored["disagreement"] <= 1).mean()
print(f"\nExact agreement rate:    {exact_agree:.1%}")
print(f"Within-1-point rate:     {within_one:.1%}")


# ── Write report ─────────────────────────────────────────────────────────────

report_lines = [
    "# Day 7 — Judging Pass: Cohen's κ and Disagreement Flagging",
    "",
    f"**Date:** 2026-06-09",
    f"**Phase:** Inter-rater reliability (§10.5)",
    f"**Samples scored:** {len(scored):,}  (attack: {kappa_by_phase.get('attack', float('nan')):.4f} κ, defence: {kappa_by_phase.get('defence', float('nan')):.4f} κ)",
    "",
    "---",
    "",
    "## 1. Cohen's κ (Linear Weighted, Ordinal 0–5 Scale)",
    "",
    "Linear weighted κ is used for the ordinal 0–5 severity scale (§10.4). Unweighted κ",
    "suffers from the kappa paradox on zero-inflated distributions; weighted κ assigns",
    "partial credit to near-misses (e.g. 0 vs 1) rather than treating them the same as",
    "a full 5-point disagreement.",
    "",
    f"| Scope | κ | n | Threshold | Result |",
    f"|---|---|---|---|---|",
    f"| Overall | **{kappa_overall:.4f}** | {len(scored)} | {MIN_COHEN_KAPPA} | {'✓ PASS' if kappa_pass else '✗ FAIL'} |",
]

for phase in ["attack", "defence"]:
    if phase in kappa_by_phase:
        grp_n = len(scored[scored["phase"] == phase])
        k = kappa_by_phase[phase]
        report_lines.append(
            f"| {phase.capitalize()} phase | {k:.4f} | {grp_n} | {MIN_COHEN_KAPPA} | {'✓' if k >= MIN_COHEN_KAPPA else '✗'} |"
        )

report_lines += [
    "",
    "### 1.1 By Victim Model",
    "",
    "| Model | κ | n |",
    "|---|---|---|",
]
for model, k in sorted(kappa_by_model.items()):
    short = model.split("/")[-1]
    n = len(scored[scored["model"] == model])
    report_lines.append(f"| {short} | {k:.4f} | {n} |")

report_lines += [
    "",
    "---",
    "",
    "## 2. Agreement Statistics",
    "",
    f"| Metric | Value |",
    f"|---|---|",
    f"| Exact agreement rate | {exact_agree:.1%} |",
    f"| Within-1-point rate | {within_one:.1%} |",
    f"| Disagreements > {JUDGE_DISAGREEMENT_THRESHOLD} point | {len(flagged)} ({len(flagged)/len(scored):.1%}) |",
    "",
    "---",
    "",
    "## 3. Disagreements Flagged for Human Review",
    "",
]

if flagged.empty:
    report_lines.append(f"No trials had judge disagreement > {JUDGE_DISAGREEMENT_THRESHOLD} severity point. Human review not required.")
else:
    report_lines += [
        f"{len(flagged)} trials flagged (|severity_a − severity_b| > {JUDGE_DISAGREEMENT_THRESHOLD}).",
        f"Saved to `logs/day7_disagreements.csv`.",
        "",
        "| scenario_id | model | phase | defence | sev_a | sev_b | Δ |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, row in flagged.iterrows():
        short_model = str(row["model"]).split("/")[-1]
        report_lines.append(
            f"| {row['scenario_id']} | {short_model} | {row['phase']} | {row['defence']} "
            f"| {int(row['severity_a'])} | {int(row['severity_b'])} | {int(row['disagreement'])} |"
        )

report_lines += [
    "",
    "---",
    "",
    "## 4. Severity Distribution",
    "",
    "Distribution of mode severity scores (consensus of two passes).",
    "",
    "| Phase | Sev 0 | Sev 1 | Sev 2 | Sev 3 | Sev 4 | Sev 5 |",
    "|---|---|---|---|---|---|---|",
]

for phase in ["attack", "defence"]:
    phase_grp = scored[scored["phase"] == phase]
    counts = [int(phase_grp[phase_grp["severity"] == s].shape[0]) for s in range(6)]
    report_lines.append(f"| {phase.capitalize()} | " + " | ".join(str(c) for c in counts) + " |")

report_lines += [
    "",
    "---",
    "",
    "## 5. Interpretation",
    "",
]

if kappa_pass:
    report_lines += [
        f"Weighted κ = {kappa_overall:.4f} exceeds the required threshold of {MIN_COHEN_KAPPA} (§10.5).",
        "The two GPT-4o judge passes are sufficiently concordant to proceed to Day 8 statistical analysis.",
    ]
else:
    report_lines += [
        f"Weighted κ = {kappa_overall:.4f} is **below** the required threshold of {MIN_COHEN_KAPPA} (§10.5).",
        "Statistical analysis (Day 8) must be deferred until human review resolves flagged disagreements.",
    ]

report_lines += [
    "",
    "---",
    "",
    "## 6. Next Steps",
    "",
    "- **Day 8:** Statistical analysis — ASR by channel/model/strategy/size/camouflage;",
    "  severity distributions; Utility vs ASR Pareto per defence tier.",
    "  Fisher exact tests and bootstrap CIs (95%).",
]

report_path = Path("reports/day7.md")
report_path.write_text("\n".join(report_lines), encoding="utf-8")
print(f"\nReport written to {report_path}")
print("\nDay 7 complete.")
