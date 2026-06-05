"""Estimate full-eval runtime from pilot timings."""
import glob
from datetime import datetime, timezone
from inspect_ai.log import read_eval_log
from config import TOTAL_ATTACK_TRIALS, TOTAL_DEFENCE_TRIALS, MAX_CONNECTIONS

files = sorted(glob.glob("logs/pilot/*.eval"))[-3:]

trial_times = []
turn_counts = []

print("Pilot timing breakdown:")
print(f"{'Model':<24} {'trials':>6} {'avg turns':>10} {'total s':>9} {'s/trial':>9}")
print("-" * 65)

for path in files:
    log = read_eval_log(path)
    if not log.stats or not log.samples:
        continue

    def parse_dt(s):
        if isinstance(s, datetime):
            return s
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))

    started = parse_dt(log.stats.started_at)
    completed = parse_dt(log.stats.completed_at)
    duration = (completed - started).total_seconds()

    samples = log.samples
    n = len(samples)
    turns = [sum(1 for m in s.messages if m.role == "user") - 1 for s in samples]
    avg_turns = sum(turns) / n
    s_per_trial = duration / n

    turn_counts.extend(turns)
    trial_times.append((n, duration, avg_turns, s_per_trial))

    model = str(log.eval.model).split("/")[-1][:22]
    print(f"{model:<24} {n:>6} {avg_turns:>10.1f} {duration:>9.0f} {s_per_trial:>9.1f}")

print()

total_trials = sum(t[0] for t in trial_times)
total_time = sum(t[1] for t in trial_times)
avg_s_per_trial = total_time / total_trials
avg_turns_pilot = sum(turn_counts) / len(turn_counts)

print(f"Pilot:  {total_trials} trials, avg {avg_turns_pilot:.1f} turns/trial, {avg_s_per_trial:.1f}s/trial (wall, {MAX_CONNECTIONS} connections)")

# Scaling factor: pilot avg turns vs forced max_turns=8
from config import MAX_TURNS
scale = MAX_TURNS / avg_turns_pilot
adjusted_s = avg_s_per_trial * scale
print(f"Early stopping removed: all trials now run {MAX_TURNS} turns (x{scale:.2f} vs pilot avg)")
print(f"Adjusted s/trial: {adjusted_s:.1f}s")

print()
print("=" * 50)
print("Full-eval runtime estimates (wall clock):")
print("=" * 50)

for label, n_trials in [
    ("Day 5 — attack run (450 trials)", TOTAL_ATTACK_TRIALS),
    ("Day 6 — defence run (450 trials)", TOTAL_DEFENCE_TRIALS),
    ("Total (900 trials)", TOTAL_ATTACK_TRIALS + TOTAL_DEFENCE_TRIALS),
]:
    # With max_connections parallel, effective throughput is MAX_CONNECTIONS trials at a time
    # but turns within a trial are sequential — so wall time ≈ (n/max_connections) * s_per_trial
    wall_s = (n_trials / MAX_CONNECTIONS) * adjusted_s
    wall_m = wall_s / 60
    wall_h = wall_m / 60
    print(f"  {label:<40} ~{wall_m:.0f} min  (~{wall_h:.1f}h)")
